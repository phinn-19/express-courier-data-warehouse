"""T10C phase 1: integrated verification. Optional actual fact replay.
Copy to scripts/v31/accept_t10.py. Does not mark T10 DONE.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import subprocess
import time
import uuid
from datetime import datetime, timezone

from environment import ROOT, connect
from run_dimensions import DIMS, LOCK, guard_exec, require, save, verify_dims
import run_hub_visit as visit
import run_remaining_facts as remaining

FACTS = ['fact_hub_visit', *remaining.ORDER]
TESTS = [f't10_{d}_{s}' for d in DIMS for s in ('grain', 'reserved')]
TESTS += visit.TESTS
TESTS += [t for s in remaining.SPECS.values() for t in s['tests']]


def catalog(c):
    cur = c.cursor()
    pk = [list(r) for r in cur.execute("""
        SELECT t.name,k.name FROM sys.key_constraints k
        JOIN sys.tables t ON t.object_id=k.parent_object_id
        WHERE t.schema_id=SCHEMA_ID('dw') AND k.type='PK'
        ORDER BY t.name,k.name""")]
    fk = [list(r) for r in cur.execute("""
        SELECT t.name,f.name,f.is_disabled,f.is_not_trusted,
               f.delete_referential_action,f.update_referential_action
        FROM sys.foreign_keys f JOIN sys.tables t ON t.object_id=f.parent_object_id
        WHERE t.schema_id=SCHEMA_ID('dw') ORDER BY t.name,f.name""")]
    ck = [list(r) for r in cur.execute("""
        SELECT t.name,k.name,k.is_disabled,k.is_not_trusted
        FROM sys.check_constraints k JOIN sys.tables t ON t.object_id=k.parent_object_id
        WHERE t.schema_id=SCHEMA_ID('dw') ORDER BY t.name,k.name""")]
    ix = [list(r) for r in cur.execute("""
        SELECT t.name,i.name,i.type_desc,i.is_unique,i.is_primary_key,
               i.is_unique_constraint,i.is_disabled,i.has_filter,
               ic.key_ordinal,ic.is_included_column,col.name
        FROM sys.tables t JOIN sys.indexes i ON i.object_id=t.object_id
        JOIN sys.index_columns ic ON ic.object_id=i.object_id AND ic.index_id=i.index_id
        JOIN sys.columns col ON col.object_id=ic.object_id AND col.column_id=ic.column_id
        WHERE t.schema_id=SCHEMA_ID('dw') AND i.index_id>0
        ORDER BY t.name,i.name,ic.key_ordinal,ic.index_column_id""")]
    require(len(pk)==len(DIMS)+len(FACTS) and {r[0] for r in pk}==set(DIMS)|set(FACTS),'PK_COUNT_OR_TABLES')
    require(len(fk)==len(visit.C['foreign_keys'])+sum(len(s['foreign_keys']) for s in remaining.SPECS.values()),'FK_COUNT')
    require(all(not any(r[2:]) for r in fk),'FK_DISABLED_UNTRUSTED_OR_CASCADE')
    require(all(not any(r[2:]) for r in ck),'CHECK_DISABLED_OR_UNTRUSTED')
    return {'primary_keys':pk,'foreign_keys':fk,'checks':ck,'indexes':ix}


def verify_all(c,binding):
    facts={}
    for name in FACTS:
        physical=visit.verify(c) if name=='fact_hub_visit' else remaining.verify(c,name,remaining.SPECS[name])
        require(remaining.publication(c,name,binding)==physical['rows'],'PUBLICATION_COUNT:'+name)
        facts[name]=physical
        print('PASS physical',name,physical['rows'],flush=True)
    dims, hashes=verify_dims(c)
    cat=catalog(c)
    print(f'PASS {len(dims)} dimensions; {len(cat["primary_keys"])} PK; {len(cat["foreign_keys"])} FK',flush=True)
    return {'dimensions':dims,'dimension_hashes':hashes,'facts':facts,'catalog':cat}


def fact_fingerprint(c,name):
    """Ordered business content; omit Fact identity, include all other columns."""
    if name=='fact_hub_visit':
        columns=visit.C['columns']; grain=['visit_id']
    else:
        spec=remaining.SPECS[name];columns=list(spec['columns']);grain=spec['grain']
    selected=','.join('['+x+']' for x in columns)
    order=','.join('['+x+']' for x in grain)
    cur=c.cursor().execute(f'SELECT {selected} FROM dw.{name} ORDER BY {order}')
    digest=hashlib.sha256(); count=0
    while True:
        rows=cur.fetchmany(1000)
        if not rows: break
        for row in rows:
            digest.update(json.dumps(list(row),ensure_ascii=False,default=str,separators=(',',':')).encode('utf-8')+b'\n')
        count+=len(rows)
    cur.close()
    return {'rows':count,'sha256':digest.hexdigest()}


def run_tests(c,binding,out):
    out.mkdir()
    env={**os.environ,'EXPRESS_DW_MODE':'v3_1','EXPRESS_DW_STAGE':'t10','PYTHONUTF8':'1',
         'DBT_SEND_ANONYMOUS_USAGE_STATS':'false','DBT_PARTIAL_PARSE':'false',
         'DBT_TARGET_PATH':str(out/'artifacts'),'DBT_LOG_PATH':str(out/'logs')}
    # One process and one thread to limit SQL Server Express resource usage.
    cmd=[str(ROOT/'.venv-dbt/Scripts/dbt.exe'),'--no-use-colors','--no-send-anonymous-usage-stats',
         'test','--project-dir',str(ROOT/'dbt'),'--profiles-dir',str(ROOT/'config/v3_1'),
         '--target','v3_1','--threads','1','--vars',json.dumps({'t10_'+k:v for k,v in binding.items()}),
         '--select',' '.join(TESTS)]
    require(len(TESTS)==len(set(TESTS)),'DUPLICATE_TEST_NAMES')
    print(f'Running {len(TESTS)} dbt tests; log: {out / "output.log"}',flush=True)
    start=time.perf_counter()
    with (out/'output.log').open('w',encoding='utf-8') as log:
        child=subprocess.Popen(cmd,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
        try:
            while child.poll() is None:
                remaining.capacity(c)
                time.sleep(2)
        finally:
            if child.poll() is None:
                child.terminate()
                try: child.wait(timeout=15)
                except subprocess.TimeoutExpired: child.kill(); child.wait()
    if child.returncode:
        print((out/'output.log').read_text(encoding='utf-8',errors='replace')[-8000:],flush=True)
    require(child.returncode==0,'DBT_TEST_FAILED')
    results=json.loads((out/'artifacts/run_results.json').read_text(encoding='utf-8'))['results']
    nodes=[r for r in results if r['unique_id'].startswith('test.')]
    other=[r for r in results if not r['unique_id'].startswith('test.')]
    require(len(nodes)==len(TESTS) and {r['unique_id'] for r in nodes}=={'test.express_courier_dw.'+t for t in TESTS},'DBT_TEST_SET_MISMATCH')
    require(all(r['status']=='pass' for r in nodes),'DBT_TEST_NOT_PASS')
    require(all(r['unique_id']==remaining.HOOK and r['status']=='success' for r in other),'DBT_HOOK_FAILED')
    # Guard SQL in existing runners requires the on-run-start hook for T10 facts.
    require(len(other)==1,'DBT_GUARD_HOOK_MISSING')
    result={'count':len(nodes),'seconds':round(time.perf_counter()-start,3),'tests':[{'id':r['unique_id'],'status':r['status']} for r in nodes]}
    save(out/'test_summary.json',result)
    print(f'PASS dbt tests {len(nodes)}/{len(TESTS)}',flush=True)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--replay-facts',action='store_true',help='Actually rebuild six projections and reload six physical facts, one transaction per fact. Fact identity keys may change.')
    args=parser.parse_args()
    out=ROOT/'logs/t10c'/(datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);out.mkdir(parents=True)
    report={'task':'T10C','status':'RUNNING','mode':'FACT_REPLAY' if args.replay_facts else 'AUDIT','remaining_acceptance':['negative FK test in isolated test database','dimension mapping stability with changed source catalog','independent cross-fact business reconciliation']}
    c=None
    try:
        require(subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()=='feature/v3-1-t07','WRONG_BRANCH')
        c=connect()
        for lock,mode in ((LOCK,'Exclusive'),('ExpressCourierDW_V3_1:T08:RawWriter','Shared')):
            require(guard_exec(c,f"DECLARE @r int; EXEC @r=sys.sp_getapplock @Resource=N'{lock}',@LockMode='{mode}',@LockOwner='Session',@LockTimeout=0; SELECT @r;").fetchval()>=0,'LOCK_REFUSED:'+lock)
        report['capacity_before']=remaining.capacity(c)
        print('Checking T09/T10 binding and existing dimensions...',flush=True)
        binding,hashes,objs=remaining.preflight(c)
        require(objs==set(DIMS)|set(FACTS),'DW_TABLE_SET_MISMATCH')
        report['binding']=binding
        report['before']=verify_all(c,binding)
        require(report['before']['dimension_hashes']==hashes,'DIMENSIONS_CHANGED_DURING_AUDIT')
        report['dbt_tests']=run_tests(c,binding,out/'dbt_tests')
        save(out/'T10C_EVIDENCE.json',report)
        if args.replay_facts:
            report['replay']={}
            for name in FACTS:
                folder=out/'replay'/name;folder.mkdir(parents=True)
                step={'status':'RUNNING'};report['replay'][name]=step
                step['before_content']=fact_fingerprint(c,name)
                save(out/'T10C_EVIDENCE.json',report)
                print('REBUILD',name,flush=True)
                if name=='fact_hub_visit':
                    step['run']=visit.dbt(c,'run',binding,folder)
                    step['test']=visit.dbt(c,'test',binding,folder)
                    step['physical']=visit.load(c,binding)
                else:
                    spec=remaining.SPECS[name]
                    step['run']=remaining.dbt(c,'run',binding,folder,name,spec)
                    step['test']=remaining.dbt(c,'test',binding,folder,name,spec)
                    step['physical']=remaining.load(c,name,spec,binding)
                require(step['physical']['rows']==report['before']['facts'][name]['rows'],'REPLAY_ROW_COUNT:'+name)
                step['after_content']=fact_fingerprint(c,name)
                require(step['after_content']==step['before_content'],'REPLAY_CONTENT_MISMATCH:'+name)
                step['status']='PASS';save(out/'T10C_EVIDENCE.json',report)
            report['after']=verify_all(c,binding)
            require(report['after']['dimension_hashes']==hashes,'DIMENSIONS_CHANGED_AFTER_REPLAY')
            require(report['after']['catalog']==report['before']['catalog'],'CATALOG_CHANGED_AFTER_REPLAY')
            report['status']='FACT_REPLAY_PASS_T10C_PENDING'
        else:
            report['remaining_acceptance'].append('actual fact replay and before/after content comparison')
            report['status']='AUDIT_PASS_T10C_PENDING'
        report['capacity_after']=remaining.capacity(c)
        print(report['status'],flush=True)
    except BaseException as exc:
        report.update(status='FAIL',error=repr(exc));print('T10C FAIL:',repr(exc),flush=True);raise
    finally:
        if c is not None: c.close()
        save(out/'T10C_EVIDENCE.json',report)
        print('Evidence:',out/'T10C_EVIDENCE.json',flush=True)

if __name__=='__main__': main()
