"""T10C supplemental tests + optional full replay. Place beside accept_t10.py.
No changes to production dimensions/facts except explicit --replay-facts.
Scratch schema DDL and tests are rolled back in one transaction.
"""
from __future__ import annotations
import argparse, json, subprocess, sys, uuid
import pyodbc
# Disable connection pooling before the first SQL Server connection.
pyodbc.pooling = False
from datetime import datetime, timezone
from environment import ROOT, connect
from run_dimensions import DIMS, LOCK, guard_exec, require, save, verify_dims
import run_remaining_facts as rem
import accept_t10 as audit

CHECKS = {
 'trip_parcel_counts': '''WITH a AS (SELECT scope_trip_id,COUNT_BIG(*) n,COUNT(DISTINCT shipment_id) parcels FROM dw.fact_task WHERE scope_trip_id IS NOT NULL GROUP BY scope_trip_id)
 SELECT COUNT_BIG(*) FROM dw.fact_courier_trip t LEFT JOIN a ON a.scope_trip_id=t.trip_id WHERE t.parcel_link_valid_count=1 AND (a.n IS NULL OR a.n<>a.parcels OR (t.trip_type='TRANSFER' AND (t.loaded_parcel_count IS NULL OR t.loaded_parcel_count<>a.parcels)) OR (t.trip_type IN ('PICKUP','DELIVERY') AND (t.served_parcel_count IS NULL OR t.served_parcel_count<>a.parcels)))''',
 'shift_completed_tasks': '''WITH a AS (SELECT scope_shift_id,SUM(completed_task_count) n FROM dw.fact_task WHERE scope_shift_id IS NOT NULL GROUP BY scope_shift_id)
 SELECT COUNT_BIG(*) FROM dw.fact_employee_shift s LEFT JOIN a ON a.scope_shift_id=s.shift_id WHERE COALESCE(s.completed_task_count_in_shift,0)+COALESCE(s.excluded_completed_task_count,0)<>COALESCE(a.n,0)''',
 'delivered_shipments': '''WITH a AS (SELECT shipment_id,SUM(success_attempt_count) n FROM dw.fact_task WHERE task_type='DELIVERY' GROUP BY shipment_id)
 SELECT COUNT_BIG(*) FROM dw.fact_shipment_lifecycle s LEFT JOIN a ON a.shipment_id=s.shipment_id WHERE s.delivered_count=1 AND COALESCE(a.n,0)<>1''',
 'shipment_valid_dwell': '''WITH a AS (SELECT shipment_id,SUM(dwell_minutes) m,COUNT_BIG(*) n,SUM(valid_dwell_visit_count) valid FROM dw.fact_hub_visit GROUP BY shipment_id)
 SELECT COUNT_BIG(*) FROM dw.fact_shipment_lifecycle s LEFT JOIN a ON a.shipment_id=s.shipment_id WHERE s.total_dwell_valid_shipment_count=1 AND (a.n IS NULL OR a.n<>a.valid OR a.m IS NULL OR s.total_dwell_minutes IS NULL OR ABS(a.m-s.total_dwell_minutes)>0.0001)''',
 'hub_outbound_by_day': '''WITH a AS (SELECT v.hub_key,d.date_key,COUNT_BIG(*) n FROM dw.fact_hub_visit v JOIN dw.dim_date d ON d.full_date=CONVERT(date,v.out_at) AND d.is_observed_day=1 WHERE v.state_at_cutoff='CLOSED' AND v.hub_key>0 GROUP BY v.hub_key,d.date_key)
 SELECT COUNT_BIG(*) FROM dw.fact_hub_daily h FULL JOIN a ON a.hub_key=h.hub_key AND a.date_key=h.date_key WHERE h.hub_key IS NULL OR h.outbound_count IS NULL OR h.outbound_count<>COALESCE(a.n,0)''',
 'hub_sort_by_day': '''WITH a AS (SELECT t.operational_hub_key hub_key,d.date_key,COUNT_BIG(*) n FROM dw.fact_task t JOIN dw.dim_date d ON d.full_date=CONVERT(date,t.completed_at) AND d.is_observed_day=1 WHERE t.task_type='SORT' AND t.completion_time_valid_count=1 AND t.operational_hub_key>0 GROUP BY t.operational_hub_key,d.date_key)
 SELECT COUNT_BIG(*) FROM dw.fact_hub_daily h FULL JOIN a ON a.hub_key=h.hub_key AND a.date_key=h.date_key WHERE h.hub_key IS NULL OR h.sorted_count IS NULL OR h.sorted_count<>COALESCE(a.n,0)''',
 'delivery_attempt_balance': '''SELECT COUNT_BIG(*) FROM dw.fact_task WHERE delivery_attempt_count=1 AND success_attempt_count IS NOT NULL AND failed_attempt_count IS NOT NULL AND success_attempt_count+failed_attempt_count<>1''',
 'sla_balance': '''SELECT COUNT_BIG(*) FROM dw.fact_shipment_lifecycle WHERE sla_eligible_count=1 AND (on_time_count IS NULL OR late_delivery_count IS NULL OR on_time_count+late_delivery_count<>1)''',
}

def q(n): return '['+n.replace(']',']]')+']'

def scratch(c):
    schema='t10c_probe_'+uuid.uuid4().hex[:10]
    s=q(schema); sqlroot=ROOT/'sql/v3_1'; result={'schema':schema,'foreign_keys':[],'scd_type1':[]}
    require(c.autocommit,'EXPECTED_AUTOCOMMIT')
    c.autocommit=False
    try:
        guard_exec(c, 'SET XACT_ABORT OFF; SET NOCOUNT ON;')
        guard_exec(c, f'EXEC(N\'CREATE SCHEMA {s} AUTHORIZATION dbo\');')
        ddl=(sqlroot/'T10A_Dimensions.sql').read_text(encoding='utf-8-sig').replace('dw.',s+'.')
        guard_exec(c,ddl)
        for name,d in DIMS.items():
            table=s+'.'+q(name); cols=','.join(q(k) for k in [d['pk']]+[a[0] for a in d['attrs']]); identity=name!='dim_date'
            if identity: guard_exec(c,f'SET IDENTITY_INSERT {table} ON;')
            guard_exec(c,f'INSERT {table} ({cols}) SELECT {cols} FROM dw.{q(name)};')
            if identity: guard_exec(c,f'SET IDENTITY_INSERT {table} OFF;')
        for name in audit.FACTS:
            fn='T10B1_HubVisit.sql' if name=='fact_hub_visit' else name+'.sql'
            guard_exec(c,(sqlroot/fn).read_text(encoding='utf-8-sig').replace('dw.',s+'.'))
            cols=audit.visit.C['columns'] if name=='fact_hub_visit' else rem.SPECS[name]['columns']
            cols=','.join(q(k) for k in cols)
            # One genuine row per fact, including its original valid FK values.
            # Select CLOSED for hub_visit to avoid its OPEN state CHECK masking an FK test.
            where=" WHERE state_at_cutoff='CLOSED'" if name=='fact_hub_visit' else ''
            guard_exec(c,f'INSERT {s}.{q(name)} ({cols}) SELECT TOP (1) {cols} FROM dw.{q(name)}{where};')
            require(c.cursor().execute(f'SELECT COUNT_BIG(*) FROM {s}.{q(name)}').fetchval()==1,'SCRATCH_FACT_COPY:'+name)
        fk=list(c.cursor().execute('''SELECT t.name,f.name,p.name,r.name,rc.name FROM sys.foreign_keys f JOIN sys.tables t ON t.object_id=f.parent_object_id JOIN sys.tables r ON r.object_id=f.referenced_object_id JOIN sys.foreign_key_columns fc ON fc.constraint_object_id=f.object_id JOIN sys.columns p ON p.object_id=t.object_id AND p.column_id=fc.parent_column_id JOIN sys.columns rc ON rc.object_id=r.object_id AND rc.column_id=fc.referenced_column_id WHERE t.schema_id=SCHEMA_ID(?) ORDER BY t.name,f.name''',schema))
        require(len(fk)==48,'SCRATCH_FK_COUNT')
        for table,constraint,col,ref,refcol in fk:
            bad=2147483647
            require(c.cursor().execute(f'SELECT COUNT_BIG(*) FROM {s}.{q(ref)} WHERE {q(refcol)}=?',bad).fetchval()==0,'NEGATIVE_KEY_EXISTS')
            try: guard_exec(c,f'UPDATE {s}.{q(table)} SET {q(col)}=?;',bad)
            except Exception as exc:
                require('547' in str(exc) and constraint.lower() in str(exc).lower(),'UNEXPECTED_NEGATIVE_TEST_ERROR:'+str(exc))
                require(c.cursor().execute('SELECT XACT_STATE()').fetchval()==1,'SCRATCH_TRANSACTION_UNCOMMITTABLE')
                result['foreign_keys'].append({'constraint':constraint,'error':547,'status':'PASS'})
            else: raise RuntimeError('FK_ACCEPTED_ORPHAN:'+constraint)
        print('PASS 48/48 negative FK tests in rollback-only schema',flush=True)
        # Exercise the exact Type 1 UPDATE/INSERT statements on copies of four mutable catalogs.
        load=(sqlroot/'T10A_LoadDimensions.sql').read_text(encoding='utf-8-sig').splitlines()
        for name,attr in [('dim_hub','hub_name'),('dim_area','area_name'),('dim_service','service_name'),('dim_employee','contract_type')]:
            d=DIMS[name]; pk=d['pk']; bk=d['keys'][0]; attrs=[a[0] for a in d['attrs']]; cols=','.join(map(q,attrs)); table=s+'.'+q(name); src=s+'.'+q('src_'+name)
            guard_exec(c,f'SELECT {cols} INTO {src} FROM {table} WHERE {q(pk)}>0;')
            before=dict((r[0],r[1]) for r in c.cursor().execute(f'SELECT {q(bk)},{q(pk)} FROM {table}'))
            chosen=next(k for k,v in before.items() if v>0); marker='T10C_TEST'; new_id='T10C_NEW_'+uuid.uuid4().hex[:8]
            guard_exec(c,f'UPDATE {src} SET {q(attr)}=? WHERE {q(bk)}=?;',marker,chosen)
            select=','.join('?' if a==bk else q(a) for a in attrs)
            guard_exec(c,f'INSERT {src} ({cols}) SELECT {select} FROM {src} WHERE {q(bk)}=?;',new_id,chosen)
            statements=[line for line in load if line.startswith(('UPDATE d SET','INSERT dw.')) and ('transform.p_'+name+' ') in line and ('dw.'+name+' ' in line)]
            require(len(statements)==2,'SCD_SQL_NOT_FOUND:'+name)
            for _ in range(2):
                for st in statements: guard_exec(c,st.replace('dw.',s+'.').replace('transform.p_'+name,src))
                after=dict((r[0],r[1]) for r in c.cursor().execute(f'SELECT {q(bk)},{q(pk)} FROM {table}'))
                require(len(after)==len(before)+1 and all(after.get(k)==v for k,v in before.items()) and after.get(new_id,0)>0,'SCD_KEY_MAPPING:'+name)
                require(c.cursor().execute(f'SELECT {q(attr)} FROM {table} WHERE {q(bk)}=?',chosen).fetchval()==marker,'SCD_ATTRIBUTE_NOT_UPDATED:'+name)
                if _==0: first=after.copy()
                else: require(after==first,'SCD_REPLAY_MAPPING:'+name)
            result['scd_type1'].append({'dimension':name,'old_key':before[chosen],'updated_key':after[chosen],'new_key':after[new_id],'repeat_stable':True,'status':'PASS'})
        print('PASS Type 1 changed catalog + new business key + repeat, 4 dimensions',flush=True)
    finally:
        c.rollback(); c.autocommit=True
    require(c.cursor().execute('SELECT SCHEMA_ID(?)',schema).fetchval() is None,'SCRATCH_SCHEMA_NOT_ROLLED_BACK')
    result['rolled_back']=True
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--replay-facts',action='store_true');args=p.parse_args()
    out=ROOT/'logs/t10c_complete'/(datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);out.mkdir(parents=True)
    report={'status':'RUNNING','task':'T10C','mode':'SUPPLEMENTAL_WITH_REPLAY' if args.replay_facts else 'SUPPLEMENTAL_ONLY'};c=None
    try:
        require(subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()=='feature/v3-1-t07','WRONG_BRANCH')
        c=connect()
        for lock,mode in ((LOCK,'Exclusive'),('ExpressCourierDW_V3_1:T08:RawWriter','Shared')):
            require(guard_exec(c,f"DECLARE @r int; EXEC @r=sys.sp_getapplock @Resource=N'{lock}',@LockMode='{mode}',@LockOwner='Session',@LockTimeout=0; SELECT @r;").fetchval()>=0,'LOCK_REFUSED:'+lock)
        binding,hashes,objs=rem.preflight(c);report['binding']=binding;report['capacity_before']=rem.capacity(c)
        report['cross_fact']={}
        for label,sql in CHECKS.items():
            n=c.cursor().execute(sql).fetchval();report['cross_fact'][label]={'violations':n,'status':'PASS' if n==0 else 'FAIL'}
            print(label,n,flush=True);save(out/'T10C_COMPLETE_EVIDENCE.json',report);require(n==0,'CROSS_FACT:'+label)
        report['scratch']=scratch(c)
        require(verify_dims(c)[1]==hashes,'LIVE_DIMENSIONS_CHANGED')
        report['capacity_after']=rem.capacity(c);save(out/'T10C_COMPLETE_EVIDENCE.json',report)
        # Release session-owned application locks explicitly before starting child.
        for lock in ('ExpressCourierDW_V3_1:T08:RawWriter', LOCK):
            rc=guard_exec(c,f"DECLARE @r int; EXEC @r=sys.sp_releaseapplock @Resource=N'{lock}',@LockOwner='Session'; SELECT @r;").fetchval()
            require(rc>=0,'LOCK_RELEASE_FAILED:'+lock)
        c.close();c=None
        print('PASS application locks released',flush=True)
        if args.replay_facts:
            existing=set((ROOT/'logs/t10c').glob('*/T10C_EVIDENCE.json'))
            subprocess.run([sys.executable,'-B',str(ROOT/'scripts/v31/accept_t10.py'),'--replay-facts'],cwd=ROOT,check=True)
            new=set((ROOT/'logs/t10c').glob('*/T10C_EVIDENCE.json'))-existing
            require(len(new)==1,'REPLAY_EVIDENCE_COUNT');path=new.pop();r=json.loads(path.read_text(encoding='utf-8-sig'))
            require(r['status']=='FACT_REPLAY_PASS_T10C_PENDING' and r['binding']==binding and r['dbt_tests']['count']==43 and len(r['replay'])==6 and all(x['status']=='PASS' for x in r['replay'].values()),'REPLAY_EVIDENCE_FAILED')
            report['replay_evidence']=str(path);report['replay_status']=r['status'];report['status']='PASS_T10C_LOCAL_SCOPE'
        else: report['status']='SUPPLEMENTAL_PASS_REPLAY_PENDING'
        print(report['status'],flush=True)
    except BaseException as exc:
        report.update(status='FAIL',error=repr(exc));raise
    finally:
        if c is not None: c.close()
        save(out/'T10C_COMPLETE_EVIDENCE.json',report);print('Evidence:',out/'T10C_COMPLETE_EVIDENCE.json',flush=True)
if __name__=='__main__':main()
