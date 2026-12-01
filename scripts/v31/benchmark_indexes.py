"""ExpressCourierDW v3.1: controlled index trial, no Fact or Mart data changes.
Place in scripts/v31. Default: rollback trial. --keep: commit candidate indexes only
if query results are identical. No cache flushing or server-level configuration.
"""
import argparse, hashlib, json, re, statistics, time, uuid
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET
import pyodbc
pyodbc.pooling = False
from run_marts import ROOT, DB, connect, scalar, ident

# Derived from T11 view definitions, not arbitrary indexes on every FK.
INDEXES = [
 ('fact_shipment_lifecycle','IX_v31_ship_order_area_service', 'order_date_key,sender_area_key,receiver_area_key,service_key', 'shipment_count,delivered_count,returned_count,closed_shipment_count,sla_eligible_count,on_time_count,late_delivery_count,sla_unknown_count,attempted_shipment_count,retried_shipment_count,delivery_lead_time_minutes,delivery_lead_time_valid_count,total_dwell_minutes,total_dwell_valid_shipment_count', ''),
 ('fact_task','IX_v31_delivery_order_state', 'order_date_key,sender_area_key,receiver_area_key,service_key,task_state_key', 'delivery_request_count,delivery_attempt_count,success_attempt_count,failed_attempt_count', "task_type=N'DELIVERY'"),
 ('fact_hub_visit','IX_v31_visit_out_hub_type', 'out_date_key,hub_key,visit_type_key', 'closed_visit_count,dwell_minutes,valid_dwell_visit_count,sort_wait_minutes,valid_sort_wait_count,sorting_minutes,valid_sorting_count,outbound_wait_minutes,valid_outbound_wait_count,no_sort_wait_minutes,valid_no_sort_wait_count,full_sort_visit_count', "state_at_cutoff='CLOSED'"),
 ('fact_courier_trip','IX_v31_transfer_start_route', 'trip_start_date_key,base_hub_key,destination_hub_key', 'transfer_trip_count,trip_duration_minutes,valid_trip_duration_count,loaded_parcel_count,parcel_capacity_count,valid_load_trip_count', "trip_type=N'TRANSFER'"),
 ('fact_task','IX_v31_workload_ready', 'ready_date_key,operational_hub_key,role_key', '', 'ready_valid_count=1'),
 ('fact_task','IX_v31_workload_done', 'completed_date_key,operational_hub_key,role_key', '', 'completed_task_count=1 AND completion_time_valid_count=1 AND ready_valid_count=1'),
]
QUERIES = {
 'Q1_july_yoy': '''SELECT order_date_key/10000 yr,receiver_city_name,SUM(shipment_count) shipments,SUM(on_time_count) on_time,SUM(sla_eligible_count) eligible FROM mart_delivery.v_shipment_cohort_daily WHERE order_date_key BETWEEN 20240701 AND 20240731 OR order_date_key BETWEEN 20250701 AND 20250731 GROUP BY order_date_key/10000,receiver_city_name''',
 'Q2_delivery_attempts': '''SELECT receiver_area_name,delivery_outcome,failure_reason,SUM(delivery_attempt_count) attempts,SUM(success_attempt_count) successes,SUM(failed_attempt_count) failures FROM mart_delivery.v_delivery_attempt_cohort_daily WHERE order_date_key BETWEEN 20250701 AND 20250731 GROUP BY receiver_area_name,delivery_outcome,failure_reason''',
 'Q3_hub_stages': '''SELECT hub_name,SUM(full_sort_visit_count) visits,SUM(full_sort_wait_minutes) wait_minutes,SUM(full_sorting_minutes) sort_minutes,SUM(full_sort_outbound_wait_minutes) outbound_minutes FROM mart_hub.v_hub_visit_daily WHERE out_date_key BETWEEN 20250701 AND 20250731 GROUP BY hub_name''',
 'Q4_transfer_load': '''SELECT from_hub_name,to_hub_name,SUM(transfer_trip_count) trips,SUM(valid_loaded_parcel_count) loaded,SUM(valid_parcel_capacity_count) capacity FROM mart_transfer.v_transfer_trip_daily WHERE trip_start_date_key BETWEEN 20250701 AND 20250731 GROUP BY from_hub_name,to_hub_name''',
 'Q5_peak_week': '''SELECT iso_year,iso_week,hub_name,role_code,SUM(new_ready_task_count) new_tasks,SUM(completed_task_count) completed FROM mart_staff.v_workload_daily WHERE date_key BETWEEN 20250701 AND 20250731 GROUP BY iso_year,iso_week,hub_name,role_code''',
 'Q6_staff_capacity': '''WITH w AS (SELECT hub_key,role_key,MAX(CASE WHEN date_key=20250701 THEN opening_backlog_count END)+SUM(new_ready_task_count) demand FROM mart_staff.v_workload_daily WHERE date_key BETWEEN 20250701 AND 20250731 GROUP BY hub_key,role_key HAVING MIN(workload_balance_valid_flag)=1 AND COUNT_BIG(*)=31), c AS (SELECT hub_key,role_key,SUM(available_work_minutes)/60.0 hours,CASE WHEN MIN(capacity_coverage_valid_flag)=1 AND COUNT_BIG(*)=31 AND COUNT(standard_tasks_per_hour)=31 AND MIN(standard_tasks_per_hour)=MAX(standard_tasks_per_hour) THEN MIN(standard_tasks_per_hour) END rate,SUM(feasible_sort_capacity_count) feasible FROM mart_staff.v_staff_capacity_daily WHERE work_date_key BETWEEN 20250701 AND 20250731 GROUP BY hub_key,role_key) SELECT w.hub_key,w.role_key,w.demand,c.hours,c.rate,c.feasible,CASE WHEN c.rate>0 AND c.hours IS NOT NULL THEN CASE WHEN w.demand/NULLIF(c.rate,0)>c.hours THEN CEILING((w.demand/NULLIF(c.rate,0)-c.hours)/8.0) ELSE 0 END END additional_shifts_8h FROM w JOIN c ON w.hub_key=c.hub_key AND w.role_key=c.role_key''',
}

def ddl(spec):
    table,name,keys,includes,predicate=spec
    cols=lambda s: ','.join(ident(x) for x in s.split(','))
    return ('CREATE NONCLUSTERED INDEX '+ident(name)+' ON dw.'+ident(table)+' ('+cols(keys)+')'+(' INCLUDE ('+cols(includes)+')' if includes else '')+(' WHERE '+predicate if predicate else ''))

def digest(rows):
    lines=sorted(json.dumps(list(r),ensure_ascii=False,default=str,separators=(',',':')) for r in rows)
    return hashlib.sha256('\n'.join(lines).encode('utf-8')).hexdigest()

def query(c,sql,diagnostic=False):
    cur=c.cursor(); messages=[]; result=None; plans=[]
    def capture():
        for msg in getattr(cur,'messages',[]) or []:
            s=str(msg[1] if isinstance(msg,tuple) else msg)
            if s not in messages: messages.append(s)
    try:
        start=time.perf_counter()
        cur.execute(sql); capture()
        while True:
            if cur.description:
                rs=cur.fetchall(); capture()
                if cur.description and len(cur.description)==1 and rs and '<ShowPlanXML' in str(rs[0][0]):
                    plans.extend(str(r[0]) for r in rs)
                elif result is None: result=rs
            more=cur.nextset(); capture()
            if not more: break
        elapsed=(time.perf_counter()-start)*1000
        if result is None: raise RuntimeError('Query returned no result set')
        return result,elapsed,messages,plans
    finally: cur.close()

NS={'p':'http://schemas.microsoft.com/sqlserver/2004/07/showplan'}
def diagnose(c,sql,base,expected):
    c.cursor().execute('SET STATISTICS IO ON; SET STATISTICS TIME ON; SET STATISTICS XML ON;').close()
    try: rows,_,msgs,plans=query(c,sql,True)
    finally: c.cursor().execute('SET STATISTICS XML OFF; SET STATISTICS TIME OFF; SET STATISTICS IO OFF;').close()
    if digest(rows)!=expected: raise RuntimeError('DIAGNOSTIC_RESULT_CHANGED')
    base.with_suffix('.txt').write_text('\n'.join(msgs),encoding='utf-8')
    tables=[]
    for msg in msgs:
        for match in re.finditer(r"Table '([^']+)'.*?logical reads (\d+)",msg,re.I):
            tables.append({'table':match.group(1),'logical_reads':int(match.group(2))})
    plan_times=[]; accesses=[]
    for i,p in enumerate(plans):
        path=base.with_suffix('.sqlplan') if i==0 else base.with_name(base.name+f'_{i}').with_suffix('.sqlplan')
        path.write_text(p,encoding='utf-8')
        root=ET.fromstring(p)
        for node in root.findall('.//p:QueryTimeStats',NS): plan_times.append(dict(node.attrib))
        for op in root.findall('.//p:RelOp',NS):
            for obj in op.findall('./p:IndexScan/p:Object',NS)+op.findall('./p:TableScan/p:Object',NS):
                accesses.append({'physical_op':op.get('PhysicalOp'),'table':obj.get('Table'),'index':obj.get('Index')})
    cpu=[int(x['CpuTime']) for x in plan_times if 'CpuTime' in x]
    elapsed=[int(x['ElapsedTime']) for x in plan_times if 'ElapsedTime' in x]
    return {'logical_reads':sum(x['logical_reads'] for x in tables) if tables else None,'io_tables':tables,'plan_cpu_ms':sum(cpu) if cpu else None,'plan_elapsed_ms':sum(elapsed) if elapsed else None,'plan_files':len(plans),'access_operators':accesses,'raw_messages':msgs}

def measure(c,out,phase,repeats):
    results={}
    for name,sql in QUERIES.items():
        warm,_,_,_=query(c,sql); expected=digest(warm); times=[]
        for _ in range(repeats):
            data,ms,_,_=query(c,sql)
            if digest(data)!=expected: raise RuntimeError('UNSTABLE_RESULT:'+name)
            times.append(round(ms,3))
        result={'rows':len(warm),'sha256':expected,'elapsed_client_ms':times,'median_client_ms':statistics.median(times)}
        result.update(diagnose(c,sql,out/(phase+'_'+name),expected))
        results[name]=result
        print(f"{phase} {name}: median={result['median_client_ms']:.2f} ms, reads={result['logical_reads']}, cpu={result['plan_cpu_ms']} ms, rows={len(warm)}",flush=True)
    return results

def disk(c):
    q="SELECT SUM(CONVERT(bigint,size))*8.0/1024, SUM(CONVERT(bigint,FILEPROPERTY(name,'SpaceUsed')))*8.0/1024 FROM sys.database_files WHERE type=0"
    a,u=c.cursor().execute(q).fetchone();return {'allocated_data_mib':float(a),'used_data_mib':float(u)}

def index_sizes(c):
    names=[i[1] for i in INDEXES]; ph=','.join('?' for _ in names)
    # schema filtering via sys.tables / schema_id (portable SQL Server catalog).
    sql=f"SELECT t.name,i.name,SUM(CONVERT(bigint,p.reserved_page_count))*8.0/1024 FROM sys.indexes i JOIN sys.tables t ON t.object_id=i.object_id JOIN sys.dm_db_partition_stats p ON p.object_id=i.object_id AND p.index_id=i.index_id WHERE t.schema_id=SCHEMA_ID('dw') AND i.name IN ({ph}) GROUP BY t.name,i.name"
    return [{'table':a,'name':b,'reserved_mib':float(v)} for a,b,v in c.cursor().execute(sql,*names).fetchall()]

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--repeats',type=int,default=3,choices=range(3,11));ap.add_argument('--keep',action='store_true',help='commit all candidate indexes if result consistency checks pass (not an automatic speed recommendation)');a=ap.parse_args()
    out=ROOT/'logs/index_benchmark'/(datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);out.mkdir(parents=True)
    e={'task':'INDEX_BENCHMARK','status':'RUNNING','repeats':a.repeats,'queries':QUERIES,'candidate_ddl':[ddl(i) for i in INDEXES],'method':'Warm cache; one warm-up per query and phase, repeated client elapsed timing, separate actual execution plan and STATISTICS IO/TIME diagnostic. No server cache flushing.','limitations':['SQL logical reads only if driver returns STATISTICS IO messages; NULL means not captured.','Actual-plan CPU and elapsed are single diagnostic executions, not medians.','Benchmarks are SQL Mart queries, not end-to-end web/Render.','Trial tests all candidates together; per-index causal attribution requires isolated trials.','Results are affected by concurrent activity and memory/cache.']};c=None
    def save(): (out/'INDEX_EVIDENCE.json').write_text(json.dumps(e,indent=2,ensure_ascii=False,default=str),encoding='utf-8')
    try:
        c=connect();c.autocommit=True
        if scalar(c,'SELECT DB_NAME()')!=DB: raise RuntimeError('WRONG_DATABASE')
        c.cursor().execute('SET LANGUAGE us_english; SET NOCOUNT ON; SET LOCK_TIMEOUT 15000; SET XACT_ABORT ON; SET ANSI_NULLS ON; SET ANSI_PADDING ON; SET ANSI_WARNINGS ON; SET ARITHABORT ON; SET CONCAT_NULL_YIELDS_NULL ON; SET QUOTED_IDENTIFIER ON; SET NUMERIC_ROUNDABORT OFF;').close()
        for lock,mode in ((DB+':T09:Transform','Exclusive'),(DB+':T08:RawWriter','Shared')):
            if scalar(c,"DECLARE @r int; EXEC @r=sys.sp_getapplock @Resource=?,@LockMode=?,@LockOwner='Session',@LockTimeout=5000; SELECT @r;",lock,mode)<0: raise RuntimeError('LOCK_REFUSED:'+lock)
        e['server']=str(scalar(c,"SELECT CAST(SERVERPROPERTY('ProductVersion') AS nvarchar(100))"));e['edition']=str(scalar(c,"SELECT CAST(SERVERPROPERTY('Edition') AS nvarchar(100))"))
        for table,name,*_ in INDEXES:
            if scalar(c,'SELECT COUNT(*) FROM sys.indexes WHERE object_id=OBJECT_ID(?) AND name=?','dw.'+table,name): raise RuntimeError('CANDIDATE_ALREADY_EXISTS:'+name)
        e['space_before']=disk(c)
        if e['space_before']['allocated_data_mib']>=8192 or e['space_before']['used_data_mib']>=7168: raise RuntimeError('SPACE_GUARD: inspect SQL Express capacity before trial')
        # Baseline includes existing PK/UQ and any preexisting indexes; never remove them.
        e['existing_indexes']=[list(r) for r in c.cursor().execute("SELECT t.name,i.name,i.type_desc FROM sys.indexes i JOIN sys.tables t ON t.object_id=i.object_id WHERE t.schema_id=SCHEMA_ID('dw') AND i.index_id>0 ORDER BY t.name,i.index_id").fetchall()]
        print('BASELINE (existing indexes)',flush=True);e['before']=measure(c,out,'before',a.repeats);save()
        c.autocommit=False
        for spec in INDEXES:
            print('CREATE',spec[1],flush=True);c.cursor().execute(ddl(spec)).close()
            if disk(c)['allocated_data_mib']>=9216: raise RuntimeError('SPACE_GUARD_AFTER_INDEX')
        e['candidate_sizes']=index_sizes(c);e['space_trial']=disk(c)
        print('AFTER (candidate indexes)',flush=True);e['after']=measure(c,out,'after',a.repeats)
        e['comparison']={}
        for n,b in e['before'].items():
            z=e['after'][n];same=b['sha256']==z['sha256'];reads=b['logical_reads'];reads2=z['logical_reads'];ms=b['median_client_ms'];ms2=z['median_client_ms']
            e['comparison'][n]={'same_result':same,'client_before_ms':ms,'client_after_ms':ms2,'client_improvement_pct':round((ms-ms2)*100/ms,2) if ms else None,'reads_before':reads,'reads_after':reads2,'reads_improvement_pct':round((reads-reads2)*100/reads,2) if reads and reads2 is not None else None}
            if not same: raise RuntimeError('RESULT_MISMATCH:'+n)
            print('COMPARE',n,e['comparison'][n],flush=True)
        if a.keep:
            c.commit();e['status']='PASS_INDEX_BENCHMARK_KEPT'
        else:
            c.rollback();e['status']='PASS_INDEX_BENCHMARK_ROLLED_BACK'
        c.autocommit=True;e['space_final']=disk(c);e['retained_indexes']=index_sizes(c)
    except BaseException as ex:
        e.update(status='FAIL_INDEX_BENCHMARK',error=repr(ex))
        if c is not None and not c.autocommit: c.rollback()
        raise
    finally:
        if c is not None:c.close()
        save();print('Evidence:',out/'INDEX_EVIDENCE.json',flush=True)
    print(e['status'],flush=True)
if __name__=='__main__':main()
