"""T11: publish nine SQL views atomically, verify web contract and source totals."""
from pathlib import Path
from datetime import datetime, timezone
import json, uuid, sys
import pyodbc
pyodbc.pooling=False
from environment import ROOT, connect
DB='ExpressCourierDW_V3_1'
DIR=ROOT/'sql/v3_1/t11'
CONTRACT=json.loads(Path(__file__).with_name('t11_contract.json').read_text(encoding='utf-8'))
FACTS={'fact_task','fact_hub_visit','fact_hub_daily','fact_employee_shift','fact_courier_trip','fact_shipment_lifecycle'}
def require(ok,msg):
    if not ok: raise RuntimeError(msg)
def scalar(c,sql,*args):return c.cursor().execute(sql,*args).fetchval()
def ident(n):return '['+n.replace(']',']]')+']'
def qualified(n):return '.'.join(map(ident,n.split('.')))
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
# Compare the observed population independently with each mart's totals.
RECON=[
('shipment_count','mart_delivery.v_shipment_cohort_daily','shipment_count','fact_shipment_lifecycle','order_date_key','1=1','shipment_count'),
('sla_eligible','mart_delivery.v_shipment_cohort_daily','sla_eligible_count','fact_shipment_lifecycle','order_date_key','1=1','sla_eligible_count'),
('delivery_attempts','mart_delivery.v_delivery_attempt_cohort_daily','delivery_attempt_count','fact_task','order_date_key',"f.task_type='DELIVERY'",'delivery_attempt_count'),
('closed_visits','mart_hub.v_hub_visit_daily','closed_visit_count','fact_hub_visit','out_date_key',"f.state_at_cutoff='CLOSED'",'closed_visit_count'),
('hub_inbound','mart_hub.v_hub_daily','inbound_count','fact_hub_daily','date_key','1=1','inbound_count'),
('hub_outbound','mart_hub.v_hub_daily','outbound_count','fact_hub_daily','date_key','1=1','outbound_count'),
('transfer_arrivals','mart_transfer.v_transfer_flow_daily','transfer_count','fact_task','completed_date_key',"f.task_type='TRANSFER' AND f.transfer_count=1",'transfer_count'),
('transfer_departures','mart_transfer.v_transfer_wait_daily','departed_transfer_count','fact_task','departed_date_key',"f.task_type='TRANSFER' AND f.departed_at IS NOT NULL",'1'),
('transfer_trips','mart_transfer.v_transfer_trip_daily','transfer_trip_count','fact_courier_trip','trip_start_date_key',"f.trip_type='TRANSFER'",'transfer_trip_count'),
('ready_tasks','mart_staff.v_workload_daily','new_ready_task_count','fact_task','ready_date_key','f.ready_valid_count=1 AND f.operational_hub_key>0 AND f.role_key>0','1'),
('completed_tasks','mart_staff.v_workload_daily','completed_task_count','fact_task','completed_date_key','f.completed_task_count=1 AND f.completion_time_valid_count=1 AND f.ready_valid_count=1 AND f.operational_hub_key>0 AND f.role_key>0','1'),
('shifts','mart_staff.v_staff_capacity_daily','shift_count','fact_employee_shift','work_date_key','f.hub_key>0 AND f.role_key>0','shift_count'),
]
def main():
    out=ROOT/'logs/t11'/(datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);out.mkdir(parents=True)
    ev={'task':'T11','status':'RUNNING','views':{},'reconciliation':{},'coverage':{},'remaining':['T12 comprehensive KPI/API and boundary tests','index benchmark','Render sync']};c=None
    try:
        c=connect();require(scalar(c,'SELECT DB_NAME()')==DB,'WRONG_DATABASE')
        for lock,mode in ((DB+':T09:Transform','Exclusive'),(DB+':T08:RawWriter','Shared')):
            x=scalar(c,"DECLARE @r int; EXEC @r=sys.sp_getapplock @Resource=?,@LockMode=?,@LockOwner='Session',@LockTimeout=5000; SELECT @r;",lock,mode);require(x>=0,'LOCK_REFUSED:'+lock)
        pub=c.cursor().execute('SELECT fact_name,CONVERT(varchar(36),t09_run_id),CONVERT(varchar(36),snapshot_id),dataset_version,processing_version FROM audit.FactPublication').fetchall()
        bs={tuple(str(v).strip().lower() for v in p[1:]) for p in pub};require({p[0] for p in pub}==FACTS and len(bs)==1,'FACT_BINDING_INVALID')
        b=next(iter(bs));cur=c.cursor().execute("SELECT CONVERT(varchar(36),run_id),CONVERT(varchar(36),snapshot_id),processing_version FROM audit.TransformPublication WHERE channel='T09'").fetchone();require(cur is not None and tuple(str(v).strip().lower() for v in cur)==(b[0],b[1],b[3]),'STALE_FACT_BINDING');ev['binding']=dict(zip(['t09_run_id','snapshot_id','dataset_version','processing_version'],b))
        require(scalar(c,"SELECT COUNT(*) FROM sys.foreign_keys WHERE schema_id=SCHEMA_ID('dw') AND is_disabled=0 AND is_not_trusted=0")==48,'FK_NOT_TRUSTED_OR_MISSING')
        files=sorted(DIR.glob('*.sql'));require(len(files)==9,'EXPECTED_9_SQL_FILES')
        c.autocommit=False;c.cursor().execute('SET XACT_ABORT ON; SET NOCOUNT ON;')
        for schema in sorted({n.split('.')[0] for n in CONTRACT}):
            if scalar(c,'SELECT SCHEMA_ID(?)',schema) is None:c.cursor().execute('CREATE SCHEMA '+ident(schema)+' AUTHORIZATION dbo')
        for path,(name,spec) in zip(files,CONTRACT.items()):
            sql=path.read_text(encoding='utf-8-sig');require(sql.startswith('CREATE OR ALTER VIEW '+name+' AS'),'FILE_ORDER_MISMATCH:'+str(path));c.cursor().execute(sql)
            q=qualified(name);cursor=c.cursor().execute('SELECT TOP (0) * FROM '+q);cols=[x[0] for x in cursor.description];missing=set(spec['required'])-set(cols);require(not missing,f'{name}: MISSING {missing}')
            grain=','.join(map(ident,spec['grain']));null=' OR '.join(ident(k)+' IS NULL' for k in spec['grain']);date=ident(spec['date_key']);n=scalar(c,'SELECT COUNT_BIG(*) FROM '+q);require(n>0,'EMPTY_VIEW:'+name)
            require(scalar(c,f'SELECT COUNT_BIG(*) FROM (SELECT {grain} FROM {q} GROUP BY {grain} HAVING COUNT_BIG(*)>1) t')==0,'DUP_GRAIN:'+name)
            require(scalar(c,f'SELECT COUNT_BIG(*) FROM {q} WHERE {null} OR {date}<20240101 OR {date}>=20260101')==0,'INVALID_GRAIN_OR_DATE:'+name)
            ev['views'][name]={'rows':n,'columns':cols,'grain':spec['grain'],'status':'PASS'};print(f'PASS {name}: {n} rows, contract and grain',flush=True)
        for label,view,measure,fact,date,where,expr in RECON:
            x=scalar(c,f'SELECT SUM(CONVERT(bigint,{ident(measure)})) FROM {qualified(view)}');y=scalar(c,f'SELECT SUM(CONVERT(bigint,{expr})) FROM dw.{fact} f JOIN dw.dim_date d ON d.date_key=f.{date} AND d.is_observed_day=1 WHERE {where}');require(x==y,f'RECON {label}: {x} != {y}');ev['reconciliation'][label]={'mart':x,'fact':y,'status':'PASS'};print('PASS reconciliation',label,x,flush=True)
        # Explicitly record records outside the observed date axis (not silently assigned to a fake date).
        ev['outside_axis']={}
        for label,view,measure,fact,date,where,expr in RECON:
            n=scalar(c,f'SELECT COUNT_BIG(*) FROM dw.{fact} f LEFT JOIN dw.dim_date d ON d.date_key=f.{date} WHERE ({where}) AND ISNULL(d.is_observed_day,0)<>1')
            ev['outside_axis'][label]=n
        days=scalar(c,'SELECT COUNT(*) FROM dw.dim_date WHERE is_observed_day=1');hubs=scalar(c,'SELECT COUNT(*) FROM dw.dim_hub WHERE hub_key>0');roles=scalar(c,'SELECT COUNT(*) FROM dw.dim_role WHERE role_key>0')
        require(ev['views']['mart_hub.v_hub_daily']['rows']==days*hubs,'HUB_GRID_INCOMPLETE')
        for n in ('mart_staff.v_workload_daily','mart_staff.v_staff_capacity_daily'):require(ev['views'][n]['rows']==days*hubs*roles,'STAFF_GRID_INCOMPLETE:'+n)
        checks={'sla_balance':'SELECT COUNT_BIG(*) FROM mart_delivery.v_shipment_cohort_daily WHERE sla_eligible_count<>COALESCE(on_time_count,0)+COALESCE(late_delivery_count,0)', 'stage_balance':'SELECT COUNT_BIG(*) FROM mart_hub.v_hub_visit_daily WHERE full_sort_visit_count>0 AND (full_sort_dwell_minutes IS NULL OR ABS(full_sort_dwell_minutes-full_sort_wait_minutes-full_sorting_minutes-full_sort_outbound_wait_minutes)>full_sort_visit_count*0.0002)', 'capacity_hard_limit':'SELECT COUNT_BIG(*) FROM mart_hub.v_hub_daily WHERE valid_capacity_day_count=1 AND sorted_count>sort_capacity_count','workload_balance':'SELECT COUNT_BIG(*) FROM mart_staff.v_workload_daily WHERE workload_balance_valid_flag=1 AND (opening_backlog_count IS NULL OR closing_backlog_count IS NULL OR opening_backlog_count+new_ready_task_count-completed_task_count<>closing_backlog_count OR closing_backlog_count<0)', 'transfer_capacity':'SELECT COUNT_BIG(*) FROM mart_transfer.v_transfer_trip_daily WHERE valid_loaded_parcel_count>valid_parcel_capacity_count','sort_only':'SELECT COUNT_BIG(*) FROM mart_staff.v_staff_capacity_daily WHERE role_code<>\'SORT\' AND (sort_capacity_count IS NOT NULL OR feasible_sort_capacity_count IS NOT NULL)'}
        ev['checks']={}
        for k,s in checks.items():
            n=scalar(c,s);require(n==0,'BUSINESS_CHECK:'+k+':'+str(n));ev['checks'][k]=n;print('PASS check',k,flush=True)
        for name,flag in [('mart_staff.v_workload_daily','workload_balance_valid_flag'),('mart_staff.v_staff_capacity_daily','capacity_coverage_valid_flag'),('mart_hub.v_hub_daily','inventory_valid_day_count')]:
            n=scalar(c,f'SELECT COUNT_BIG(*) FROM {name} WHERE ISNULL({flag},0)<>1');ev['coverage'][name]={'invalid_or_not_applicable_rows':n,'flag':flag};print('COVERAGE',name,n,flush=True)
        c.commit();ev['status']='PASS_T11_LOCAL_SCOPE';print(ev['status'],flush=True)
    except BaseException as e:
        if c is not None and not c.autocommit:c.rollback()
        ev.update(status='FAIL',error=repr(e));print('T11 FAIL:',repr(e),flush=True);raise
    finally:
        if c is not None:c.close()
        save(out/'T11_EVIDENCE.json',ev);print('Evidence:',out/'T11_EVIDENCE.json',flush=True)
if __name__=='__main__':main()
