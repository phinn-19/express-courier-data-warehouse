"""Guarded T09-only dbt run/test runner; immutable snapshot UUID for all connections."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
import uuid
import yaml
from environment import ROOT, connect, assert_connection, validate_destination, write_guard_sql
from raw_loader import capacity_state
from t09_snapshot import verified_snapshot
from t09_support import dump, rows, EVIDENCE

def processing_version():
    paths=sorted((ROOT/'dbt/v3_1').rglob('*.sql'))+sorted((ROOT/'dbt/v3_1').rglob('*.yml'))
    paths += [ROOT/'scripts/v31/staging_contract.py']
    digest=hashlib.sha256()
    for p in paths:
        digest.update(str(p.relative_to(ROOT)).replace('\\','/').encode());digest.update(p.read_bytes())
    return digest.hexdigest()

def run_dbt(action, run_id, sid, version, process_version, output):
    env={**os.environ,'EXPRESS_DW_MODE':'v3_1','PYTHONUTF8':'1',
         'DBT_SEND_ANONYMOUS_USAGE_STATS':'false','DBT_PARTIAL_PARSE':'false',
         'DBT_TARGET_PATH':str(output/'artifacts'),'DBT_LOG_PATH':str(output/'logs')}
    variables={'t09_run_id':run_id,'t09_snapshot_id':sid,'t09_dataset_version':version,'t09_processing_version':process_version}
    cmd=[str(ROOT/'.venv-dbt/Scripts/dbt.exe'),'--no-use-colors','--no-send-anonymous-usage-stats',action,
         '--project-dir',str(ROOT/'dbt'),'--profiles-dir',str(ROOT/'config/v3_1'),'--target','v3_1',
         '--vars',json.dumps(variables)]
    output.mkdir(parents=True,exist_ok=True)
    start=time.perf_counter();samples=[]
    with (output/'output.log').open('w',encoding='utf-8') as log:
        child=subprocess.Popen(cmd,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
        with connect() as c:
            while child.poll() is None:
                samples.append(capacity_state(c))
                if samples[-1]['data_used_mib']>=9216 or samples[-1]['log_used_mib']>=3686:
                    child.terminate();raise RuntimeError('T09_DATA_CAPACITY_STOP')
                time.sleep(2)
    result={'action':action,'exit_code':child.returncode,'elapsed_seconds':round(time.perf_counter()-start,3),
            'command':cmd,'capacity_samples':samples}
    artifact=output/'artifacts/run_results.json'
    if artifact.exists():
        actual=json.loads(artifact.read_text(encoding='utf-8'))
        result['results']=[{k:r.get(k) for k in ('unique_id','status','execution_time','message','failures')} for r in actual['results']]
    dump(output/'result.json',result)
    print(action,child.returncode,result['elapsed_seconds'],'seconds',flush=True)
    if child.returncode:print((output/'output.log').read_text(encoding='utf-8')[-10000:],flush=True)
    return result

def run(actions):
    profile=yaml.safe_load((ROOT/'config/v3_1/profiles.yml').read_text(encoding='utf-8-sig'))['express_courier_dw']
    if profile['target']!='v3_1': raise RuntimeError('T09_TARGET_REFUSED')
    p=profile['outputs']['v3_1'];validate_destination(p['server'],p['database'])
    if p['schema']!='transform' or not p.get('windows_login') or not p.get('encrypt'):
        raise RuntimeError('T09_PROFILE_REFUSED')
    run_id=str(uuid.uuid4());stamp=datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
    out=EVIDENCE/(stamp+'_'+run_id[:8]);out.mkdir(parents=True)
    with connect() as c:
        assert_connection(c)
        lock=c.cursor().execute("DECLARE @r INT; EXEC @r=sys.sp_getapplock @Resource=N'ExpressCourierDW_V3_1:T09:Transform',@LockMode='Exclusive',@LockOwner='Session',@LockTimeout=0; SELECT @r;").fetchval()
        if lock<0:raise RuntimeError('T09_TRANSFORM_ALREADY_RUNNING')
        sid,version=verified_snapshot(c);pv=processing_version()
        c.cursor().execute(write_guard_sql()+(ROOT/'sql/v3_1/T09_Audit.sql').read_text(encoding='utf-8'))
        c.cursor().execute(write_guard_sql()+'''INSERT audit.TransformRun(run_id,snapshot_id,dataset_version,processing_version,status,evidence_path) VALUES(?,?,?,?,'RUNNING',?)''',run_id,sid,version,pv,str(out))
        evidence={'run_id':run_id,'snapshot_id':sid,'dataset_version':version,'processing_version':pv,'status':'RUNNING','dbt':[]}
        start=time.perf_counter()
        try:
            for action in actions:
                result=run_dbt(action,run_id,sid,version,pv,out/action);evidence['dbt'].append(result)
                dump(out/'run.json',evidence)
                if result['exit_code']:raise RuntimeError('DBT_'+action.upper()+'_FAILED')
            if processing_version()!=pv:
                raise RuntimeError('T09_PROCESSING_CODE_CHANGED_DURING_RUN')
            if 'run' in actions and 'test' in actions:
                # Current dbt tables are replaceable; ledger keys are stable per processing version.
                c.cursor().execute(write_guard_sql()+'''INSERT audit.DQIssueHistory
SELECT i._snapshot_id,i.processing_version,i.source_table,i._raw_row_id,i.error_code,i.field_name,
i._source_file_id,i._source_record_number,i.source_value,i.action,i.rule_description,i.final_disposition,i.run_id,i.checked_at_utc
FROM audit.dq_issue i WHERE NOT EXISTS(SELECT 1 FROM audit.DQIssueHistory h
WHERE h.snapshot_id=i._snapshot_id AND h.processing_version=i.processing_version AND h.source_table=i.source_table
AND h.raw_row_id=i._raw_row_id AND h.error_code=i.error_code AND h.field_name=i.field_name);''')
            evidence['status']='SUCCESS'
        except Exception as e:
            evidence.update(status='FAILED',error=str(e));raise
        finally:
            elapsed=time.perf_counter()-start;evidence['elapsed_seconds']=round(elapsed,3)
            c.cursor().execute(write_guard_sql()+'''UPDATE audit.TransformRun SET status=?,finished_at_utc=SYSUTCDATETIME(),elapsed_seconds=?,error_message=? WHERE run_id=?''',evidence['status'],elapsed,evidence.get('error'),run_id)
            if evidence['status']=='SUCCESS' and 'run' in actions and 'test' in actions:
                c.cursor().execute(write_guard_sql()+'''MERGE audit.TransformPublication AS p USING (SELECT 'T09' channel) s ON s.channel=p.channel
WHEN MATCHED THEN UPDATE SET run_id=?,snapshot_id=?,processing_version=?,published_at_utc=SYSUTCDATETIME()
WHEN NOT MATCHED THEN INSERT(channel,run_id,snapshot_id,processing_version) VALUES('T09',?,?,?);''',run_id,sid,pv,run_id,sid,pv)
            dump(out/'run.json',evidence);dump(EVIDENCE/'latest.json',{'path':str(out)})
            print('Evidence:',out,flush=True)
    return evidence

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--parse-only',action='store_true');a=parser.parse_args()
    run(['parse'] if a.parse_only else ['run','test'])
