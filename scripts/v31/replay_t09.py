"""Replay the full T09 pipeline and compare stable Staging/audit/ledger content."""
from __future__ import annotations
import json
from pathlib import Path
from environment import connect
from t09_support import EVIDENCE,dump,raw_state
from accept_t09 import content_state
from run_staging import run,processing_version

def replay():
    previous=Path(json.loads((EVIDENCE/'latest.json').read_text(encoding='utf-8'))['path'])
    first=json.loads((previous/'run.json').read_text(encoding='utf-8'))
    if first['status']!='SUCCESS' or first['processing_version']!=processing_version():
        raise RuntimeError('CURRENT_SUCCESSFUL_PROCESSING_VERSION_REQUIRED')
    with connect() as c:
        before=content_state(c);raw_before=raw_state(c)
    prior=EVIDENCE/('replay_before_'+first['run_id']+'.json')
    dump(prior,{'build':str(previous),'binding':{k:first[k] for k in ('run_id','snapshot_id','dataset_version','processing_version')},'content':before,'raw':raw_before})
    second=run(['run','test'])
    with connect() as c:
        after=content_state(c);raw_after=raw_state(c)
    checks=[
      {'name':'same_snapshot_and_dataset_version','status':'PASS' if all(first[k]==second[k] for k in ('snapshot_id','dataset_version')) else 'FAIL'},
      {'name':'same_processing_version','status':'PASS' if first['processing_version']==second['processing_version'] else 'FAIL'},
      {'name':'all_16_staging_counts_and_quality_content_checksums_identical','status':'PASS' if all(before[t]==after[t] for t in before if t not in ('audit','impact','quarantine','ledger')) else 'FAIL'},
      {'name':'audit_issue_count_and_content_checksum_identical','status':'PASS' if before['audit']==after['audit'] else 'FAIL'},
      {'name':'impact_scope_count_and_content_checksum_identical','status':'PASS' if before['impact']==after['impact'] else 'FAIL'},
      {'name':'quarantine_count_and_content_checksum_identical','status':'PASS' if before['quarantine']==after['quarantine'] else 'FAIL'},
      {'name':'history_ledger_keys_not_duplicated','status':'PASS' if before['ledger']==after['ledger'] else 'FAIL'},
      {'name':'Raw_content_and_metadata_unchanged_by_replay','status':'PASS' if raw_before==raw_after else 'FAIL'},
    ]
    report={'status':'PASS' if all(x['status']=='PASS' for x in checks) else 'FAIL','checks':checks,
            'first_run_id':first['run_id'],'second_run_id':second['run_id'],
            'snapshot_id':second['snapshot_id'],'processing_version':second['processing_version'],
            'before_evidence':str(prior),'before':before,'after':after,
            'comparison_scope':'Counts and SQL BINARY_CHECKSUM aggregates of all business columns, lineage and quality metadata; excludes run_id and audit timestamps. Unique constraints/tests also checked. Not a cryptographic proof of Staging byte equality.'}
    dump(EVIDENCE/'replay.json',report)
    print(report['status'],'full replay,',len(checks),'checks')
    return report

if __name__=='__main__':
    result=replay()
    raise SystemExit(0 if result['status']=='PASS' else 1)
