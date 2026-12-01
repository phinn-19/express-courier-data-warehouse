"""T10b1: one visit per row, dbt projection -> guarded physical fact. No T09 rerun."""
from __future__ import annotations
import json,os,subprocess,time,uuid
from datetime import datetime,timezone
from environment import ROOT,connect,assert_connection
from run_dimensions import require,guard_exec,save,verify_dims,sha,LOCK,DIMS,CONTRACT
from raw_loader import capacity_state

C=json.loads((ROOT/'scripts/v31/t10b1_contract.json').read_text(encoding='utf-8'))
COLS=C['columns']; FACT='dw.fact_hub_visit'; PROJ='transform.p_fact_hub_visit'
TESTS=['t10_hub_visit_grain','t10_hub_visit_coverage','t10_hub_visit_measures']
HOOK='operation.express_courier_dw.express_courier_dw-on-run-start-0'

def preflight(c):
    assert_connection(c)
    require(sha(ROOT/'dbt/dbt_project.yml')==CONTRACT['dbt_project_t10_sha256'],'T10_PROJECT_CHANGED')
    for n in ('guard.sql','generate_schema_name.sql'):
        require(sha(ROOT/'dbt/v3_1/macros'/n)==sha(ROOT/'dbt/v3_1_t10/macros'/n),'T10_GUARD_MISMATCH')
    e=json.loads((ROOT/'docs/v3_1/T09_EVIDENCE_SUMMARY.json').read_text(encoding='utf-8-sig'))
    require(e['status']=='DONE','T09_NOT_DONE')
    require(not c.cursor().execute("SELECT COUNT_BIG(*) FROM audit.TransformRun WHERE status='RUNNING'").fetchval(),'T09_RUNNING')
    row=c.cursor().execute('''SELECT CONVERT(varchar(36),p.run_id),CONVERT(varchar(36),p.snapshot_id),r.dataset_version,p.processing_version
FROM audit.TransformPublication p JOIN audit.TransformRun r ON r.run_id=p.run_id AND r.status='SUCCESS'
JOIN audit.RawSnapshot s ON s.snapshot_id=p.snapshot_id AND s.status='READY' AND s.verified_files=16
JOIN audit.RawActiveSnapshot a ON a.snapshot_id=s.snapshot_id AND a.dataset_key=s.dataset_key
WHERE p.channel='T09' AND s.dataset_key=N'ExpressCourierDW_v3_1_dirty_source'
AND r.snapshot_id=p.snapshot_id AND r.processing_version=p.processing_version AND r.dataset_version=s.dataset_version''').fetchone()
    require(row is not None,'T09_PUBLICATION_MISSING')
    binding=dict(zip(['run_id','snapshot_id','dataset_version','processing_version'],(str(x).lower().strip() for x in row)))
    require(binding==e['binding'],'T09_BINDING_MISMATCH')
    d=c.cursor().execute("SELECT CONVERT(varchar(36),t09_run_id),CONVERT(varchar(36),snapshot_id),dataset_version,processing_version FROM audit.DimensionPublication WHERE channel='T10A'").fetchone()
    require(d is not None and [str(x).lower().strip() for x in d]==list(binding.values()),'T10A_BINDING_MISMATCH')
    # Check dependency tables only, not 55 T09 models.
    for t in ('hub_events','sort_tasks','delivery_tasks','return_tasks','transfer_tasks'):
        n,bad=c.cursor().execute(f'''SELECT COUNT_BIG(*),COUNT_BIG(CASE WHEN _run_id IS NULL OR _run_id<>? OR _snapshot_id IS NULL OR _snapshot_id<>? OR _dataset_version IS NULL OR _dataset_version<>? OR _processing_version IS NULL OR _processing_version<>? THEN 1 END) FROM stg.stg_{t}''',*binding.values()).fetchone()
        require(n==e['row_counts'][t]['retained'] and bad==0,'T09_STAGING_MISMATCH:'+t)
    objs={r[0] for r in c.cursor().execute("SELECT name FROM sys.tables WHERE schema_id=SCHEMA_ID('dw')")}
    require(set(DIMS)<=objs<=set(DIMS)|{'fact_hub_visit'},'T10B1_UNEXPECTED_DW_OBJECTS')
    require(not c.cursor().execute("SELECT COUNT_BIG(*) FROM sys.views WHERE schema_id IN (SCHEMA_ID('mart_delivery'),SCHEMA_ID('mart_hub'),SCHEMA_ID('mart_transfer'),SCHEMA_ID('mart_staff'))").fetchval(),'T10B1_MART_EXISTS')
    # Check dimension catalog and contents with the already successful T10A verifier.
    dims,_=verify_dims(c)
    if 'fact_hub_visit' in objs:
        require(c.cursor().execute("SELECT OBJECT_ID(N'audit.FactPublication',N'U')").fetchval() is not None,'UNMANAGED_FACT')
        require(c.cursor().execute("SELECT COUNT_BIG(*) FROM audit.FactPublication WHERE fact_name='fact_hub_visit'").fetchval()==1,'UNPUBLISHED_FACT')
    return binding,dims

def dbt(c,action,binding,out):
    folder=out/action;folder.mkdir()
    env={**os.environ,'EXPRESS_DW_MODE':'v3_1','EXPRESS_DW_STAGE':'t10','PYTHONUTF8':'1','DBT_SEND_ANONYMOUS_USAGE_STATS':'false','DBT_PARTIAL_PARSE':'false','DBT_TARGET_PATH':str(folder/'artifacts'),'DBT_LOG_PATH':str(folder/'logs')}
    expected=['p_fact_hub_visit'] if action=='run' else TESTS
    cmd=[str(ROOT/'.venv-dbt/Scripts/dbt.exe'),'--no-use-colors','--no-send-anonymous-usage-stats',action,'--project-dir',str(ROOT/'dbt'),'--profiles-dir',str(ROOT/'config/v3_1'),'--target','v3_1','--vars',json.dumps({'t10_'+k:v for k,v in binding.items()}),'--select',' '.join(expected)]
    start=time.perf_counter();samples=[]
    with (folder/'output.log').open('w',encoding='utf-8') as log:
        child=subprocess.Popen(cmd,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
        try:
            while child.poll() is None:
                s=capacity_state(c);samples.append(s)
                require(s['data_used_mib']<9216 and s['log_used_mib']<3686 and s['d_free_gib']>=10,'T10_CAPACITY_STOP');time.sleep(2)
        finally:
            if child.poll() is None:
                child.terminate()
                try: child.wait(timeout=15)
                except subprocess.TimeoutExpired: child.kill();child.wait()
    elapsed=round(time.perf_counter()-start,3)
    save(folder/'process.json',{'exit_code':child.returncode,'elapsed_seconds':elapsed,'samples':samples,'command':cmd})
    if child.returncode: print((folder/'output.log').read_text(encoding='utf-8',errors='replace')[-8000:])
    require(child.returncode==0,'DBT_FAILED:'+action)
    r=json.loads((folder/'artifacts/run_results.json').read_text(encoding='utf-8'))['results']
    hooks=[x for x in r if x['unique_id']==HOOK];nodes=[x for x in r if x['unique_id']!=HOOK]
    require(len(hooks)==1 and hooks[0]['status']=='success','GUARD_HOOK_FAILED')
    prefix=('model' if action=='run' else 'test')+'.express_courier_dw.'
    require({x['unique_id'] for x in nodes}=={prefix+n for n in expected} and len(nodes)==len(expected),'WRONG_DBT_NODES')
    require(all(x['status']==('success' if action=='run' else 'pass') for x in nodes),'DBT_NODE_STATUS')
    print(f'dbt {action}: {len(nodes)}/{len(expected)} PASS ({elapsed} s)',flush=True)
    return {'count':len(nodes),'seconds':elapsed}

def verify(c):
    cur=c.cursor()
    expected=cur.execute('SELECT COUNT_BIG(DISTINCT visit_id) FROM stg.stg_hub_events').fetchval()
    n=cur.execute(f'SELECT COUNT_BIG(*) FROM {FACT}').fetchval()
    require(n==expected and n>0,'FACT_GRAIN_COUNT_MISMATCH')
    # Cast/collate only string columns, never numeric columns.
    selected=','.join('['+x+']'+(' COLLATE Latin1_General_100_BIN2 AS ['+x+']' if x in C['strings'] else '') for x in COLS)
    for l,r in ((FACT,PROJ),(PROJ,FACT)):
        require(not cur.execute(f'SELECT COUNT_BIG(*) FROM (SELECT {selected} FROM {l} EXCEPT SELECT {selected} FROM {r}) q').fetchval(),'FACT_PROJECTION_MISMATCH')
    fks=cur.execute('''SELECT pc.name,OBJECT_SCHEMA_NAME(f.referenced_object_id),OBJECT_NAME(f.referenced_object_id),rc.name,f.is_disabled,f.is_not_trusted,f.delete_referential_action,f.update_referential_action
FROM sys.foreign_keys f JOIN sys.foreign_key_columns fc ON f.object_id=fc.constraint_object_id
JOIN sys.columns pc ON pc.object_id=fc.parent_object_id AND pc.column_id=fc.parent_column_id
JOIN sys.columns rc ON rc.object_id=fc.referenced_object_id AND rc.column_id=fc.referenced_column_id WHERE f.parent_object_id=OBJECT_ID(?)''',FACT).fetchall()
    require(len(fks)==len(C['foreign_keys']) and {r[0]:r[2] for r in fks}==C['foreign_keys'] and all(r[1]=='dw' and r[3]==('date_key' if r[2]=='dim_date' else r[0]) and not any(r[4:]) for r in fks),'PHYSICAL_FK_MISMATCH')
    ix=cur.execute('''SELECT i.is_primary_key,i.is_unique_constraint,i.is_disabled,c.name FROM sys.indexes i JOIN sys.index_columns ic ON i.object_id=ic.object_id AND i.index_id=ic.index_id AND ic.key_ordinal>0 JOIN sys.columns c ON c.object_id=ic.object_id AND c.column_id=ic.column_id WHERE i.object_id=OBJECT_ID(?) AND (i.is_primary_key=1 OR i.is_unique_constraint=1)''',FACT).fetchall()
    require({tuple(r) for r in ix}=={(True,False,False,'hub_visit_key'),(False,True,False,'visit_id')},'FACT_PK_UQ_MISMATCH')
    require(not cur.execute("SELECT COUNT_BIG(*) FROM sys.columns WHERE object_id=OBJECT_ID(?) AND is_nullable=1 AND name IN ('hub_key','visit_type_key','in_date_key','sort_start_date_key','sort_end_date_key','out_date_key')",FACT).fetchval(),'NULLABLE_FACT_FK')
    state={r[0]:r[1] for r in cur.execute(f'SELECT state_at_cutoff,COUNT_BIG(*) FROM {FACT} GROUP BY state_at_cutoff')}
    measures=cur.execute(f'SELECT SUM(CONVERT(bigint,valid_dwell_visit_count)),SUM(CONVERT(bigint,full_sort_visit_count)),SUM(CONVERT(bigint,valid_no_sort_wait_count)) FROM {FACT}').fetchone()
    require(state.get('UNKNOWN',0)>0,'EXPECTED_UNKNOWN_VISITS_NOT_REPORTED')
    return {'rows':n,'states':state,'valid_dwell':measures[0],'full_sort':measures[1],'valid_no_sort':measures[2],'foreign_keys':[list(r) for r in fks],'pk_unique':[list(r) for r in ix]}

def load(c,binding):
    c.autocommit=False
    try:
        guard_exec(c,'SET XACT_ABORT ON; SET NOCOUNT ON;')
        guard_exec(c,(ROOT/'sql/v3_1/T10B1_HubVisit.sql').read_text(encoding='utf-8'))
        cols=','.join('['+x+']' for x in COLS)
        guard_exec(c,f'DELETE FROM {FACT}; INSERT {FACT} ({cols}) SELECT {cols} FROM {PROJ};')
        result=verify(c)
        guard_exec(c,'''IF OBJECT_ID(N'audit.FactPublication',N'U') IS NULL
CREATE TABLE audit.FactPublication(fact_name varchar(64) NOT NULL CONSTRAINT PK_FactPublication PRIMARY KEY,t09_run_id uniqueidentifier NOT NULL REFERENCES audit.TransformRun(run_id),snapshot_id uniqueidentifier NOT NULL,dataset_version char(64) NOT NULL,processing_version char(64) NOT NULL,row_count bigint NOT NULL,published_at_utc datetime2(3) NOT NULL);''')
        args=[*binding.values(),result['rows']]
        guard_exec(c,"""UPDATE audit.FactPublication SET t09_run_id=?,snapshot_id=?,dataset_version=?,processing_version=?,row_count=?,published_at_utc=SYSUTCDATETIME() WHERE fact_name='fact_hub_visit'; IF @@ROWCOUNT=0 INSERT audit.FactPublication(fact_name,t09_run_id,snapshot_id,dataset_version,processing_version,row_count,published_at_utc) VALUES('fact_hub_visit',?,?,?,?,?,SYSUTCDATETIME());""",*(args*2))
        s=capacity_state(c);require(s['data_used_mib']<9216 and s['log_used_mib']<3686 and s['d_free_gib']>=10,'CAPACITY_STOP_BEFORE_COMMIT')
        c.commit();return result
    except BaseException: c.rollback();raise
    finally:c.autocommit=True

def main():
    out=ROOT/'logs/t10b1'/(datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);out.mkdir(parents=True)
    report={'task':'T10B1','status':'RUNNING'};c=None
    try:
        require(subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()=='feature/v3-1-t07','WRONG_BRANCH')
        c=connect()
        for lock,mode in ((LOCK,'Exclusive'),('ExpressCourierDW_V3_1:T08:RawWriter','Shared')):
            require(guard_exec(c,f"DECLARE @r int; EXEC @r=sys.sp_getapplock @Resource=N'{lock}',@LockMode='{mode}',@LockOwner='Session',@LockTimeout=0; SELECT @r;").fetchval()>=0,'LOCK_REFUSED:'+lock)
        binding,dims=preflight(c);report.update(binding=binding,dimension_count=len(dims),capacity_before=capacity_state(c));print('T09/T10A binding verified, 12 dimensions',flush=True)
        report['dbt_run']=dbt(c,'run',binding,out);report['dbt_test']=dbt(c,'test',binding,out)
        require(preflight(c)[0]==binding,'BINDING_CHANGED')
        report['fact']=load(c,binding);report['physical_commit']=True;report['capacity_after']=capacity_state(c);report['status']='PASS'
        print('T10B1 PASS — fact_hub_visit:',report['fact']['rows'],'rows',flush=True)
        print('States:',report['fact']['states'],flush=True);print('Valid dwell:',report['fact']['valid_dwell'],'Full sort:',report['fact']['full_sort'],flush=True)
        print('T10 remains IN PROGRESS.',flush=True)
    except BaseException as e:
        report.update(status='FAIL',error=repr(e));print('T10B1 FAIL:',repr(e),flush=True);raise
    finally:
        if c is not None:c.close()
        save(out/'T10B1_EVIDENCE.json',report);print('Evidence:',out/'T10B1_EVIDENCE.json',flush=True)

if __name__=='__main__':main()
