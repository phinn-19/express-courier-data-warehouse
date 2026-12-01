"""Build remaining five facts, one atomic publication at a time. Resume verified checkpoints."""
from __future__ import annotations
import hashlib,json,os,subprocess,time,uuid
from datetime import datetime,timezone
from pathlib import Path
from environment import ROOT,connect,assert_connection
from run_dimensions import require,guard_exec,save,verify_dims,sha,LOCK,DIMS,CONTRACT
from raw_loader import capacity_state
from run_hub_visit import verify as verify_visit
SPECS=json.loads((ROOT/'scripts/v31/t10_remaining_contract.json').read_text(encoding='utf-8'))
ORDER=list(SPECS)
HOOK='operation.express_courier_dw.express_courier_dw-on-run-start-0'
B='Latin1_General_100_BIN2'

def capacity(c):
    s=capacity_state(c); require(s['data_used_mib']<9216 and s['log_used_mib']<3686 and s['d_free_gib']>=10,'T10_CAPACITY_STOP'); return s

def preflight(c):
    assert_connection(c)
    require(sha(ROOT/'dbt/dbt_project.yml')==CONTRACT['dbt_project_t10_sha256'],'T10_PROJECT_CHANGED')
    for n in ('guard.sql','generate_schema_name.sql'):
        require(sha(ROOT/'dbt/v3_1/macros'/n)==sha(ROOT/'dbt/v3_1_t10/macros'/n),'T10_GUARD_MISMATCH')
    e=json.loads((ROOT/'docs/v3_1/T09_EVIDENCE_SUMMARY.json').read_text(encoding='utf-8-sig')); require(e['status']=='DONE','T09_NOT_DONE')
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
    for t,counts in e['row_counts'].items():
        require(t.replace('_','').isalnum(),'BAD_TABLE_NAME')
        n,bad=c.cursor().execute(f'''SELECT COUNT_BIG(*),COUNT_BIG(CASE WHEN _run_id IS NULL OR _run_id<>? OR _snapshot_id IS NULL OR _snapshot_id<>? OR _dataset_version IS NULL OR _dataset_version<>? OR _processing_version IS NULL OR _processing_version<>? THEN 1 END) FROM stg.stg_{t}''',*binding.values()).fetchone()
        require(n==counts['retained'] and bad==0,'T09_STAGING_MISMATCH:'+t)
    objs={r[0] for r in c.cursor().execute("SELECT name FROM sys.tables WHERE schema_id=SCHEMA_ID('dw')")}
    require(set(DIMS)|{'fact_hub_visit'}<=objs<=set(DIMS)|{'fact_hub_visit'}|set(ORDER),'T10_UNEXPECTED_DW_OBJECTS')
    require(not c.cursor().execute("SELECT COUNT_BIG(*) FROM sys.views WHERE schema_id IN (SCHEMA_ID('mart_delivery'),SCHEMA_ID('mart_hub'),SCHEMA_ID('mart_transfer'),SCHEMA_ID('mart_staff'))").fetchval(),'T10_MART_EXISTS')
    dims,contents=verify_dims(c)
    p=publication(c,'fact_hub_visit',binding)
    require(p is not None,'HUB_VISIT_NOT_PUBLISHED'); v=verify_visit(c);require(v['rows']==p,'HUB_VISIT_PUBLICATION_COUNT')
    return binding,contents,objs

def publication(c,name,binding):
    r=c.cursor().execute('''SELECT CONVERT(varchar(36),t09_run_id),CONVERT(varchar(36),snapshot_id),dataset_version,processing_version,row_count FROM audit.FactPublication WHERE fact_name=?''',name).fetchone()
    if r is None:return None
    require([str(x).lower().strip() for x in r[:4]]==list(binding.values()),'FACT_STALE_PUBLICATION:'+name)
    return r[4]

def dbt(c,action,binding,out,name,spec):
    folder=out/action;folder.mkdir()
    env={**os.environ,'EXPRESS_DW_MODE':'v3_1','EXPRESS_DW_STAGE':'t10','PYTHONUTF8':'1','DBT_SEND_ANONYMOUS_USAGE_STATS':'false','DBT_PARTIAL_PARSE':'false','DBT_TARGET_PATH':str(folder/'artifacts'),'DBT_LOG_PATH':str(folder/'logs')}
    expected=['p_'+name] if action=='run' else spec['tests']
    cmd=[str(ROOT/'.venv-dbt/Scripts/dbt.exe'),'--no-use-colors','--no-send-anonymous-usage-stats',action,'--project-dir',str(ROOT/'dbt'),'--profiles-dir',str(ROOT/'config/v3_1'),'--target','v3_1','--vars',json.dumps({'t10_'+k:v for k,v in binding.items()}),'--select',*expected]
    start=time.perf_counter();samples=[]
    with (folder/'output.log').open('w',encoding='utf-8') as log:
        child=subprocess.Popen(cmd,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
        try:
            while child.poll() is None:
                samples.append(capacity(c));time.sleep(2)
        finally:
            if child.poll() is None:
                child.terminate()
                try:child.wait(timeout=15)
                except subprocess.TimeoutExpired:child.kill();child.wait()
    elapsed=round(time.perf_counter()-start,3)
    save(folder/'process.json',{'exit_code':child.returncode,'elapsed_seconds':elapsed,'samples':samples,'command':cmd})
    if child.returncode:print((folder/'output.log').read_text(encoding='utf-8',errors='replace')[-10000:])
    require(child.returncode==0,'DBT_FAILED:'+action+':'+name)
    r=json.loads((folder/'artifacts/run_results.json').read_text(encoding='utf-8'))['results']
    hooks=[x for x in r if x['unique_id']==HOOK];nodes=[x for x in r if x['unique_id']!=HOOK]
    require(len(hooks)==1 and hooks[0]['status']=='success','GUARD_HOOK_FAILED')
    prefix=('model' if action=='run' else 'test')+'.express_courier_dw.'
    require({x['unique_id'] for x in nodes}=={prefix+n for n in expected} and len(nodes)==len(expected),'WRONG_DBT_NODES:'+str([x['unique_id'] for x in nodes]))
    require(all(x['status']==('success' if action=='run' else 'pass') for x in nodes),'DBT_NODE_STATUS')
    print(f'{name} dbt {action}: {len(nodes)}/{len(expected)} PASS ({elapsed}s)',flush=True)
    return {'count':len(nodes),'seconds':elapsed}

def verify(c,name,spec):
    cur=c.cursor(); fact='dw.'+name;proj='transform.p_'+name
    n=cur.execute(f'SELECT COUNT_BIG(*) FROM {fact}').fetchval();expected=cur.execute(spec['count_sql']).fetchval()
    require(n==expected and n>0,'FACT_GRAIN_COUNT:'+name+f':{n}!={expected}')
    selected=','.join(f'[{x}]'+(f' COLLATE {B} AS [{x}]' if 'CHAR' in t else '') for x,t in spec['columns'].items())
    for l,r in ((fact,proj),(proj,fact)):
        require(not cur.execute(f'SELECT COUNT_BIG(*) FROM (SELECT {selected} FROM {l} EXCEPT SELECT {selected} FROM {r}) q').fetchval(),'FACT_PROJECTION_MISMATCH:'+name)
    fk=cur.execute('''SELECT pc.name,OBJECT_SCHEMA_NAME(f.referenced_object_id),OBJECT_NAME(f.referenced_object_id),rc.name,f.is_disabled,f.is_not_trusted,f.delete_referential_action,f.update_referential_action,pc.is_nullable
FROM sys.foreign_keys f JOIN sys.foreign_key_columns fc ON f.object_id=fc.constraint_object_id
JOIN sys.columns pc ON pc.object_id=fc.parent_object_id AND pc.column_id=fc.parent_column_id
JOIN sys.columns rc ON rc.object_id=fc.referenced_object_id AND rc.column_id=fc.referenced_column_id WHERE f.parent_object_id=OBJECT_ID(?)''',fact).fetchall()
    require(len(fk)==len(spec['foreign_keys']) and {r[0]:r[2] for r in fk}=={k:'dim_'+v for k,v in spec['foreign_keys'].items()} and all(r[1]=='dw' and r[3]==r[2][4:]+'_key' and not any(r[4:]) for r in fk),'FACT_FK_MISMATCH:'+name)
    ix=cur.execute('''SELECT i.name,i.is_primary_key,i.is_unique_constraint,i.is_disabled,c.name,ic.key_ordinal FROM sys.indexes i JOIN sys.index_columns ic ON i.object_id=ic.object_id AND i.index_id=ic.index_id AND ic.key_ordinal>0 JOIN sys.columns c ON c.object_id=ic.object_id AND c.column_id=ic.column_id WHERE i.object_id=OBJECT_ID(?) AND (i.is_primary_key=1 OR i.is_unique_constraint=1) ORDER BY i.name,ic.key_ordinal''',fact).fetchall()
    require(len(ix)==1+len(spec['grain']) and all(not r[3] for r in ix) and [r[4] for r in ix if r[1]]==[spec['pk']] and [r[4] for r in ix if r[2]]==spec['grain'],'FACT_PK_UQ:'+name)
    measures={}
    for k,t in spec['columns'].items():
        if k.endswith('_count') or k.endswith('_flag'):
            if name=='fact_hub_daily' and ('inventory' in k or 'stock' in k or 'opening' in k or 'eod' in k or 'waiting' in k or 'presence' in k):continue # non-additive stocks
            measures[k]=None
    if measures:
        result=cur.execute('SELECT '+','.join(f'SUM(CONVERT(bigint,[{k}]))' for k in measures)+' FROM '+fact).fetchone();measures=dict(zip(measures,result))
    return {'rows':n,'foreign_keys':[list(r) for r in fk],'pk_unique':[list(r) for r in ix],'diagnostic_sums_not_kpis':measures}

def load(c,name,spec,binding):
    c.autocommit=False
    try:
        guard_exec(c,'SET XACT_ABORT ON; SET NOCOUNT ON;')
        guard_exec(c,(ROOT/'sql/v3_1'/f'{name}.sql').read_text(encoding='utf-8'))
        cols=','.join('['+x+']' for x in spec['columns'])
        guard_exec(c,f'DELETE FROM dw.{name}; INSERT dw.{name} ({cols}) SELECT {cols} FROM transform.p_{name};')
        result=verify(c,name,spec)
        args=[*binding.values(),result['rows']]
        guard_exec(c,f'''UPDATE audit.FactPublication SET t09_run_id=?,snapshot_id=?,dataset_version=?,processing_version=?,row_count=?,published_at_utc=SYSUTCDATETIME() WHERE fact_name='{name}';
IF @@ROWCOUNT=0 INSERT audit.FactPublication(fact_name,t09_run_id,snapshot_id,dataset_version,processing_version,row_count,published_at_utc) VALUES('{name}',?,?,?,?,?,SYSUTCDATETIME());''',*(args*2))
        capacity(c);c.commit();return result
    except BaseException:c.rollback();raise
    finally:c.autocommit=True

def code_hash(name,spec):
    paths=[ROOT/'sql/v3_1'/f'{name}.sql',ROOT/'dbt/v3_1_t10/models/facts'/f'p_{name}.sql',ROOT/'scripts/v31/run_remaining_facts.py',ROOT/'scripts/v31/t10_remaining_contract.json']+[ROOT/'dbt/v3_1_t10/tests'/f'{t}.sql' for t in spec['tests']]
    return hashlib.sha256(''.join(sha(p) for p in paths).encode()).hexdigest()

def checkpoint(name,binding,hash_):
    for p in sorted((ROOT/'logs/t10_remaining').glob(f'*/{name}/evidence.json'),reverse=True):
        e=json.loads(p.read_text(encoding='utf-8'))
        if e.get('status')=='PASS' and e.get('binding')==binding and e.get('code_sha256')==hash_:return p
    return None

def main():
    out=ROOT/'logs/t10_remaining'/(datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);out.mkdir(parents=True)
    report={'task':'T10B2-B6','status':'RUNNING','facts':{}};c=None
    try:
        require(subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()=='feature/v3-1-t07','WRONG_BRANCH')
        c=connect()
        for lock,mode in ((LOCK,'Exclusive'),('ExpressCourierDW_V3_1:T08:RawWriter','Shared')):
            require(guard_exec(c,f"DECLARE @r int; EXEC @r=sys.sp_getapplock @Resource=N'{lock}',@LockMode='{mode}',@LockOwner='Session',@LockTimeout=0; SELECT @r;").fetchval()>=0,'LOCK_REFUSED:'+lock)
        binding,dimensions,objs=preflight(c);report.update(binding=binding,capacity_before=capacity(c));print('T09/T10A/T10B1 verified',flush=True)
        rebuild_downstream=False
        for name,spec in SPECS.items():
            folder=out/name;folder.mkdir();h=code_hash(name,spec);e={'fact_name':name,'status':'RUNNING','binding':binding,'code_sha256':h}
            report['facts'][name]=e
            try:
                pub=publication(c,name,binding)
                require((name in objs)==(pub is not None),'UNMANAGED_OR_MISSING_FACT:'+name)
                cp=checkpoint(name,binding,h) if pub is not None else None
                if cp and not rebuild_downstream:
                    e['physical']=verify(c,name,spec);require(e['physical']['rows']==pub,'PUBLICATION_COUNT:'+name);e['reused_checkpoint']=str(cp);print('REUSED',name,pub,flush=True)
                else:
                    rebuild_downstream=True
                    e['dbt_run']=dbt(c,'run',binding,folder,name,spec);e['dbt_test']=dbt(c,'test',binding,folder,name,spec)
                    e['physical']=load(c,name,spec,binding);print('PASS',name,e['physical']['rows'],flush=True)
                e['capacity_after']=capacity(c);e['status']='PASS'
            except BaseException as exc:e.update(status='FAIL',error=repr(exc));raise
            finally:save(folder/'evidence.json',e)
        _,end=verify_dims(c);require(end==dimensions,'DIMENSIONS_CHANGED');report['status']='PASS';report['capacity_after']=capacity(c)
        print('T10B2-B6 PASS — 5 remaining physical facts. T10c still pending.',flush=True)
    except BaseException as exc:report.update(status='FAIL',error=repr(exc));print('T10 REMAINING FAIL:',repr(exc),flush=True);raise
    finally:
        if c is not None:c.close()
        save(out/'T10_REMAINING_EVIDENCE.json',report);print('Evidence:',out/'T10_REMAINING_EVIDENCE.json',flush=True)

if __name__=='__main__':main()
