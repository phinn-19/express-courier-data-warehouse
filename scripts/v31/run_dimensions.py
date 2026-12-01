"""T10a only: build 12 dbt projections, then load physical dimensions atomically."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
import uuid
from datetime import datetime, timezone
from environment import ROOT, connect, assert_connection, write_guard_sql
from raw_loader import capacity_state

CONTRACT = json.loads((ROOT/'config/v3_1/t10a_contract.json').read_text(encoding='utf-8'))
DIMS = CONTRACT['dimensions']
LOCK = 'ExpressCourierDW_V3_1:T09:Transform'  # same lock as T09

def save(p, data):
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str)+'\n', encoding='utf-8')

def require(ok, msg):
    if not ok:
        raise RuntimeError(msg)

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def q(s): return '['+s+']'

def guard_exec(c, sql, *args):
    return c.cursor().execute(write_guard_sql()+sql, *args)

def prepare_project(out):
    project=ROOT/'dbt/dbt_project.yml'
    template=ROOT/'config/v3_1/dbt_project_t10.template'
    require(sha(template)==CONTRACT['dbt_project_t10_sha256'], 'T10_PROJECT_TEMPLATE_HASH_MISMATCH')
    for n in ['guard.sql','generate_schema_name.sql']:
        require(sha(ROOT/'dbt/v3_1/macros'/n)==sha(ROOT/'dbt/v3_1_t10/macros'/n), 'T10_GUARD_MACRO_MISMATCH:'+n)
    if sha(project)==CONTRACT['dbt_project_t10_sha256']: return 'already prepared'
    require(sha(project)==CONTRACT['dbt_project_original_sha256'], 'T10_PROJECT_CHANGED: stop; do not overwrite')
    (out/'dbt_project.before.yml').write_bytes(project.read_bytes())
    tmp=project.with_name('dbt_project.t10.tmp')
    require(not tmp.exists(), 'T10_TEMP_EXISTS')
    tmp.write_bytes(template.read_bytes()); os.replace(tmp,project)
    return 'prepared with backup'

def preflight(c):
    assert_connection(c)
    e=json.loads((ROOT/'docs/v3_1/T09_EVIDENCE_SUMMARY.json').read_text(encoding='utf-8-sig'))
    require(e['status']=='DONE', 'T09_NOT_DONE')
    require(not c.cursor().execute("SELECT COUNT_BIG(*) FROM audit.TransformRun WHERE status='RUNNING'").fetchval(), 'T09_IN_PROGRESS')
    row=c.cursor().execute('''SELECT CONVERT(varchar(36),p.run_id),CONVERT(varchar(36),p.snapshot_id),r.dataset_version,p.processing_version
FROM audit.TransformPublication p JOIN audit.TransformRun r ON r.run_id=p.run_id AND r.status='SUCCESS'
JOIN audit.RawSnapshot s ON s.snapshot_id=p.snapshot_id AND s.status='READY' AND s.verified_files=16
JOIN audit.RawActiveSnapshot a ON a.snapshot_id=s.snapshot_id AND a.dataset_key=s.dataset_key
WHERE p.channel='T09' AND s.dataset_key=N'ExpressCourierDW_v3_1_dirty_source'
AND r.snapshot_id=p.snapshot_id AND r.processing_version=p.processing_version AND r.dataset_version=s.dataset_version''').fetchone()
    require(row is not None,'T10_T09_CURRENT_PUBLICATION_REQUIRED')
    binding=dict(zip(['run_id','snapshot_id','dataset_version','processing_version'],(str(x).lower().strip() for x in row)))
    require(binding==e['binding'],'T10_T09_EVIDENCE_BINDING_MISMATCH')
    counts={}
    for t,v in e['row_counts'].items():
        require(t.isidentifier(),'INVALID_SOURCE_NAME')
        count,bad=c.cursor().execute(f'''SELECT COUNT_BIG(*),COUNT_BIG(CASE WHEN _run_id IS NULL OR _run_id<>? OR _snapshot_id IS NULL OR _snapshot_id<>? OR _processing_version IS NULL OR _processing_version<>? OR _dataset_version IS NULL OR _dataset_version<>? THEN 1 END) FROM stg.stg_{t}''', binding['run_id'],binding['snapshot_id'],binding['processing_version'],binding['dataset_version']).fetchone()
        require(count==v['retained'] and bad==0,'T10_STAGING_BINDING_OR_COUNT_MISMATCH:'+t)
        counts[t]=count
    require(len(counts)==16,'T10_REQUIRES_16_STAGING')
    for table in ['audit.dq_issue','audit.dq_impact','quarantine.rejected_rows']:
        require(not c.cursor().execute(f'SELECT COUNT_BIG(*) FROM {table} WHERE run_id IS NULL OR run_id<>?',binding['run_id']).fetchval(),'T10_STALE_AUDIT:'+table)
    objects=[r[0] for r in c.cursor().execute("SELECT name FROM sys.tables WHERE schema_id=SCHEMA_ID('dw')")]
    require(set(objects)<=set(DIMS),'T10A_REFUSES_EXISTING_FACT_OR_OTHER_DW_TABLE')
    require(not c.cursor().execute("SELECT COUNT_BIG(*) FROM sys.views WHERE schema_id IN (SCHEMA_ID('mart_delivery'),SCHEMA_ID('mart_hub'),SCHEMA_ID('mart_transfer'),SCHEMA_ID('mart_staff'))").fetchval(),'T10A_REFUSES_EXISTING_MART')
    # Existing dimensions allowed only after a successful run of this loader.
    if objects:
        require(set(objects)==set(DIMS),'T10A_PARTIAL_DIM_SCHEMA')
        require(c.cursor().execute("SELECT OBJECT_ID(N'audit.DimensionPublication',N'U')").fetchval() is not None,'T10A_UNKNOWN_EXISTING_DIMENSIONS')
        require(c.cursor().execute("SELECT COUNT_BIG(*) FROM audit.DimensionPublication WHERE channel='T10A'").fetchval()==1,'T10A_EXISTING_DIMENSIONS_NOT_PUBLISHED')
    return binding,counts

def run_dbt(c,action,binding,out):
    path=out/action; path.mkdir()
    env={**os.environ,'EXPRESS_DW_MODE':'v3_1','EXPRESS_DW_STAGE':'t10','PYTHONUTF8':'1',
         'DBT_SEND_ANONYMOUS_USAGE_STATS':'false','DBT_PARTIAL_PARSE':'false',
         'DBT_TARGET_PATH':str(path/'artifacts'),'DBT_LOG_PATH':str(path/'logs')}
    variables={'t10_'+k:v for k,v in binding.items()}
    cmd=[str(ROOT/'.venv-dbt/Scripts/dbt.exe'),'--no-use-colors','--no-send-anonymous-usage-stats',action,
         '--project-dir',str(ROOT/'dbt'),'--profiles-dir',str(ROOT/'config/v3_1'),'--target','v3_1','--vars',json.dumps(variables),
         '--select',' '.join('p_'+d for d in DIMS) if action=='run' else ' '.join('t10_'+d+'_'+s for d in DIMS for s in ['grain','reserved'])]
    # dbt's selector supports whitespace-separated unions; use one selector string.
    samples=[]; start=time.perf_counter()
    with (path/'output.log').open('w',encoding='utf-8') as log:
        child=subprocess.Popen(cmd,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
        try:
            while child.poll() is None:
                state=capacity_state(c);samples.append(state)
                require(state['data_used_mib']<9216 and state['log_used_mib']<3686 and state['d_free_gib']>=10,'T10_CAPACITY_STOP')
                time.sleep(2)
        finally:
            if child.poll() is None:
                child.terminate()
                try: child.wait(timeout=15)
                except subprocess.TimeoutExpired: child.kill();child.wait()
    result={'exit_code':child.returncode,'elapsed_seconds':round(time.perf_counter()-start,3),'samples':samples,'command':cmd}
    artifact=path/'artifacts/run_results.json'
    if artifact.exists(): result['results']=json.loads(artifact.read_text(encoding='utf-8'))['results']
    save(path/'result.json',result)
    if child.returncode: print((path/'output.log').read_text(encoding='utf-8',errors='replace')[-6000:],flush=True)
    require(child.returncode==0,'T10_DBT_'+action.upper()+'_FAILED')
    expected={'p_'+n for n in DIMS} if action=='run' else {'t10_'+n+'_'+s for n in DIMS for s in ['grain','reserved']}
    hook_id = 'operation.express_courier_dw.express_courier_dw-on-run-start-0'
    results = result.get('results', [])
    hooks = [r for r in results if r['unique_id'] == hook_id]
    nodes = [r for r in results if r['unique_id'] != hook_id]

    require(len(hooks) == 1 and hooks[0]['status'] == 'success',
            'T10_DBT_GUARD_HOOK_FAILED')

    node_type = 'model' if action == 'run' else 'test'
    expected_ids = {node_type + '.express_courier_dw.' + n for n in expected}
    actual_ids = {r['unique_id'] for r in nodes}

    require(actual_ids == expected_ids and len(nodes) == len(expected),
            'T10_DBT_WRONG_NODE_SET:' + str(actual_ids))
    require(all(r['status'] == ('success' if action == 'run' else 'pass') for r in nodes),
            'T10_DBT_STATUS_FAILED')
    print(f'dbt {action}: {len(expected)}/{len(expected)} PASS ({result["elapsed_seconds"]} s)',flush=True)
    return {'count':len(expected),'elapsed_seconds':result['elapsed_seconds']}

def constraints(c,n,d):
    table='dw.'+n; pk=d['pk']; keys=d['keys']
    indexes=c.cursor().execute('''SELECT i.name,i.is_primary_key,i.is_unique_constraint,i.is_unique,i.is_disabled,i.has_filter,i.filter_definition,ic.key_ordinal,col.name
FROM sys.indexes i JOIN sys.index_columns ic ON ic.object_id=i.object_id AND ic.index_id=i.index_id AND ic.key_ordinal>0
JOIN sys.columns col ON col.object_id=ic.object_id AND col.column_id=ic.column_id
WHERE i.object_id=OBJECT_ID(?) ORDER BY i.name,ic.key_ordinal''',table).fetchall()
    grouped={}
    for r in indexes:
        name=r[0]; a=grouped.setdefault(name,{'pk':bool(r[1]),'uq':bool(r[2]),'unique':bool(r[3]),'disabled':bool(r[4]),'filtered':bool(r[5]),'filter':r[6],'columns':[]});a['columns'].append(r[8])
    require(any(x['pk'] and not x['disabled'] and x['columns']==[pk] for x in grouped.values()),'T10_PK_MISSING:'+n)
    if n=='dim_date':
        require(any(x['unique'] and x['filtered'] and not x['disabled'] and x['columns']==['full_date'] and 'IS NOT NULL' in (x['filter'] or '').upper() for x in grouped.values()),'T10_DATE_UNIQUE_MISSING')
    else:
        require(any(x['uq'] and not x['disabled'] and x['columns']==keys for x in grouped.values()),'T10_UQ_MISSING:'+n)
    cols=c.cursor().execute('SELECT name,is_nullable,is_identity FROM sys.columns WHERE object_id=OBJECT_ID(?)',table).fetchall()
    expected_cols={pk}|{a[0] for a in d['attrs']}
    require({r[0] for r in cols}==expected_cols,'T10_DIM_COLUMNS_MISMATCH:'+n)
    by_col={r[0]:r for r in cols}
    require(not by_col[pk][1] and bool(by_col[pk][2])==(n!='dim_date'),'T10_DIM_KEY_TYPE_MISMATCH:'+n)
    require(all(not by_col[k][1] for k in keys),'T10_NULLABLE_BUSINESS_KEY:'+n)
    checks=c.cursor().execute('SELECT name,is_disabled,is_not_trusted FROM sys.check_constraints WHERE parent_object_id=OBJECT_ID(?)',table).fetchall()
    required={'CK_'+n+'_key'}|({'CK_dim_date_calendar'} if n=='dim_date' else {'CK_dim_visit_type_sort'} if n=='dim_visit_type' else set())
    require(required<={r[0] for r in checks if not r[1] and not r[2]},'T10_CHECK_MISSING_OR_UNTRUSTED:'+n)
    return grouped

def verify_dims(c):
    results={}; contents={}
    for n,d in DIMS.items():
        pk=d['pk']; cols=[pk]+[a[0] for a in d['attrs']]; table='dw.'+n; projection='transform.p_'+n
        n_real=c.cursor().execute(f'SELECT COUNT_BIG(*) FROM {projection}').fetchval()
        require(n_real>0 and (d['expected_real'] is None or n_real==d['expected_real']),'T10_PROJECTION_COUNT:'+n)
        physical=c.cursor().execute(f'SELECT COUNT_BIG(*) FROM {table}').fetchval()
        require(physical==n_real+2,'T10_DIM_COUNT:'+n)
        string_cols={a[0] for a in d['attrs'] if a[1].upper().startswith('NVARCHAR')}
        selected=','.join(
            q(col)+' COLLATE Latin1_General_100_BIN2 AS '+q(col)
            if col in string_cols else q(col)
            for col in (cols if n=='dim_date' else cols[1:])
        )
        # Both sides use the real projection, not reference_clean.
        for left,right in [(f'SELECT {selected} FROM {table} WHERE {q(pk)}>0',f'SELECT {selected} FROM {projection}'),(f'SELECT {selected} FROM {projection}',f'SELECT {selected} FROM {table} WHERE {q(pk)}>0')]:
            require(not c.cursor().execute(f'SELECT COUNT_BIG(*) FROM ({left} EXCEPT {right}) d').fetchval(),'T10_DIM_PROJECTION_MISMATCH:'+n)
        sentinels=[tuple(r) for r in c.cursor().execute(f'SELECT {",".join(map(q,cols))} FROM {table} WHERE {q(pk)} IN (-1,-2) ORDER BY {q(pk)}')]
        expected=[]
        for key,code in [(-2,'N/A'),(-1,'UNKNOWN')]:
            expected.append(tuple([key]+[code if a[0] in d['keys'] else 0 if a[0] in ['is_observed_day','is_full_observed_week'] else None for a in d['attrs']]))
        require(sentinels==expected,'T10_SENTINEL_MISMATCH:'+n)
        indices=constraints(c,n,d)
        rows=[tuple(r) for r in c.cursor().execute(f'SELECT {",".join(map(q,cols))} FROM {table} ORDER BY {q(pk)}')]
        contents[n]=hashlib.sha256(json.dumps(rows,ensure_ascii=False,default=str,separators=(',',':')).encode('utf-8')).hexdigest()
        results[n]={'real_rows':n_real,'sentinels':2,'total':physical,'pk':pk,'business_key':d['keys'],'indexes':indices,'content_sha256':contents[n]}
    for date,iy,iw,observed,full in [(20240101,2024,1,1,1),(20241230,2025,1,1,1),(20251229,2026,1,1,0),(20260101,2026,1,0,0),(20261231,2026,53,0,0)]:
        r=c.cursor().execute('SELECT iso_year,iso_week,is_observed_day,is_full_observed_week FROM dw.dim_date WHERE date_key=?',date).fetchone()
        require(r is not None and tuple(r)==(iy,iw,observed,full),'T10_ISO_DATE_CHECK:'+str(date))
    return results,contents

def load(c,binding):
    # The whole physical load, including its metadata, commits or rolls back together.
    assert_connection(c)
    c.autocommit=False
    try:
        guard_exec(c,'SET XACT_ABORT ON; SET NOCOUNT ON;')
        guard_exec(c,(ROOT/'sql/v3_1/T10A_Dimensions.sql').read_text(encoding='utf-8'))
        sql=(ROOT/'sql/v3_1/T10A_LoadDimensions.sql').read_text(encoding='utf-8')
        guard_exec(c,sql)
        results,first=verify_dims(c)
        guard_exec(c,sql)
        _,second=verify_dims(c)
        require(first==second,'T10_DIM_REPLAY_CHANGED')
        # Metadata gives the next Fact step the exact staging publication used.
        guard_exec(c,'''IF OBJECT_ID(N'audit.DimensionPublication',N'U') IS NULL
CREATE TABLE audit.DimensionPublication(channel varchar(16) NOT NULL CONSTRAINT PK_DimensionPublication PRIMARY KEY CHECK(channel='T10A'),
 t09_run_id uniqueidentifier NOT NULL REFERENCES audit.TransformRun(run_id), snapshot_id uniqueidentifier NOT NULL,
 dataset_version char(64) NOT NULL, processing_version char(64) NOT NULL, published_at_utc datetime2(3) NOT NULL);''')
        guard_exec(c,'''UPDATE audit.DimensionPublication SET t09_run_id=?,snapshot_id=?,dataset_version=?,processing_version=?,published_at_utc=SYSUTCDATETIME() WHERE channel='T10A';
IF @@ROWCOUNT=0 INSERT audit.DimensionPublication(channel,t09_run_id,snapshot_id,dataset_version,processing_version,published_at_utc) VALUES('T10A',?,?,?,?,SYSUTCDATETIME());''',*(list(binding.values())*2))
        capacity=capacity_state(c)
        require(capacity['data_used_mib']<9216 and capacity['log_used_mib']<3686 and capacity['d_free_gib']>=10,'T10_CAPACITY_STOP_BEFORE_COMMIT')
        c.commit()
        return results
    except BaseException:
        c.rollback();raise
    finally:
        c.autocommit=True

def main():
    out=ROOT/'logs/t10a'/(datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);out.mkdir(parents=True)
    report={'task':'T10A','status':'RUNNING','note':'T10 is not DONE; facts not implemented','evidence_dir':str(out)}
    c=None
    try:
        branch=subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()
        require(branch=='feature/v3-1-t07','T10A_BRANCH_REFUSED:'+branch)
        c=connect()
        lock=guard_exec(c,"DECLARE @r int; EXEC @r=sys.sp_getapplock @Resource=N'"+LOCK+"',@LockMode='Exclusive',@LockOwner='Session',@LockTimeout=0; SELECT @r;").fetchval()
        require(lock>=0,'T10A_T09_LOCK_REFUSED')
        raw_lock=guard_exec(c,"DECLARE @r int; EXEC @r=sys.sp_getapplock @Resource=N'ExpressCourierDW_V3_1:T08:RawWriter',@LockMode='Shared',@LockOwner='Session',@LockTimeout=0; SELECT @r;").fetchval()
        require(raw_lock>=0,'T10A_RAW_WRITER_RUNNING')
        binding,counts=preflight(c);report.update(binding=binding,staging_counts=counts,branch=branch,capacity_before=capacity_state(c))
        print('T09 publication verified, 16 staging tables:',sum(counts.values()),'rows',flush=True)
        report['project']=prepare_project(out)
        report['dbt_run']=run_dbt(c,'run',binding,out)
        report['dbt_test']=run_dbt(c,'test',binding,out)
        require(preflight(c)[0]==binding,'T10_T09_BINDING_CHANGED')
        report['dimensions']=load(c,binding)
        report['physical_commit']=True
        report['capacity_after']=capacity_state(c)
        report['status']='PASS';report['replay']='two upserts in the same transaction, contents/keys unchanged; cross-run replay remains T10 final'
        print('\nT10A PASS — 12 physical dimensions. T10 remains IN PROGRESS.',flush=True)
        for n,d in report['dimensions'].items(): print(f'{n:22s} {d["total"]:5d} rows (including 2 sentinels)',flush=True)
    except BaseException as e:
        report.update(status='FAIL',error=repr(e));print('T10A FAIL:',repr(e),flush=True);raise
    finally:
        if c is not None: c.close()
        save(out/'T10A_EVIDENCE.json',report)
        print('Evidence:',out/'T10A_EVIDENCE.json',flush=True)

if __name__=='__main__':main()
