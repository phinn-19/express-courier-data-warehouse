"""Independent SQL acceptance AFTER Transform. No writes to Staging/Raw/legacy."""
from __future__ import annotations
import json
import hashlib
import subprocess
from datetime import datetime,timezone
from environment import ROOT,connect
from raw_source import TABLES,RawSource,FileInfo,DEFAULT_ARCHIVE
from raw_loader import verify_file,capacity_state
from staging_contract import KEYS
from t09_support import rows,dump,EVIDENCE,raw_state,legacy_state,file_state

def content_state(c):
    """Stable content signatures exclude run/time metadata; includes flags and source lineage."""
    result={}
    for t in TABLES:
        cols=[c['name'] for c in rows(c,"SELECT name FROM sys.columns WHERE object_id=OBJECT_ID(?) ORDER BY column_id",'stg.stg_'+t)
              if c['name'] not in ('_run_id',)]
        names=','.join('['+c+']' for c in cols)
        result[t]=rows(c,f'SELECT COUNT_BIG(*) n,CHECKSUM_AGG(BINARY_CHECKSUM({names})) content_checksum FROM stg.stg_{t}')[0]
    result['audit']=rows(c,'''SELECT COUNT_BIG(*) n,CHECKSUM_AGG(BINARY_CHECKSUM(source_table,_snapshot_id,_raw_row_id,error_code,field_name,source_value,action,rule_description,final_disposition,processing_version)) content_checksum FROM audit.dq_issue''')[0]
    result['impact']=rows(c,'''SELECT COUNT_BIG(*) n,CHECKSUM_AGG(BINARY_CHECKSUM(source_table,_snapshot_id,_raw_row_id,error_code,field_name,affected_questions,scope_hub_id,shipment_id,visit_id,trip_id,shift_id,scope_from_local,scope_to_exclusive_local,business_state,impact_state,geographic_scope,processing_version)) content_checksum FROM audit.dq_impact''')[0]
    result['quarantine']=rows(c,'''SELECT COUNT_BIG(*) n,CHECKSUM_AGG(BINARY_CHECKSUM(source_table,_snapshot_id,_raw_row_id,_source_file_id,_source_record_number,final_disposition,source_payload,processing_version)) content_checksum FROM quarantine.rejected_rows''')[0]
    result['ledger']=rows(c,'SELECT processing_version,COUNT_BIG(*) n FROM audit.DQIssueHistory GROUP BY processing_version ORDER BY processing_version')
    return result

def accept(*,verify_raw=False):
    report={'task':'T09','checked_at_utc':datetime.now(timezone.utc).isoformat(),'checks':[],'status':'PASS'}
    def check(name,condition,detail=None):
        report['checks'].append({'name':name,'status':'PASS' if condition else 'FAIL','detail':detail})
        if not condition:report['status']='FAIL'
        dump(EVIDENCE/'acceptance.json',report)
    baseline=json.loads((EVIDENCE/'baseline.json').read_text(encoding='utf-8'))
    latest=Path(json.loads((EVIDENCE/'latest.json').read_text(encoding='utf-8'))['path'])
    build=json.loads((latest/'run.json').read_text(encoding='utf-8'))
    sid=build['snapshot_id'];report['build']=str(latest);report['binding']={k:build[k] for k in ('run_id','snapshot_id','dataset_version','processing_version')}
    check('dbt_run_and_test_executed',build['status']=='SUCCESS' and [a['action'] for a in build['dbt']]==['run','test'] and all(a['exit_code']==0 and a.get('results') for a in build['dbt']))
    manifest=json.loads((latest/'run/artifacts/manifest.json').read_text(encoding='utf-8'))
    check('16_official_sources_only',len(manifest['sources'])==16 and {x['name'] for x in manifest['sources'].values()}==set(TABLES))
    models=[n for n in manifest['nodes'].values() if n['resource_type']=='model']
    check('16_staging_models_only',sum(n['schema']=='stg' for n in models)==16 and all(n['schema'] in ('stg','transform','audit','quarantine') for n in models))
    report['models']=[{'name':n['name'],'schema':n['schema'],'path':n['original_file_path']} for n in models]
    check('no_oracle_transform_dependencies',all('reference_clean' not in n.get('raw_code','') and 'injected_errors' not in n.get('raw_code','') for n in models))
    report['branch']=subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()
    report['head']=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    check('requested_branch_preserved',report['branch']=='feature/v3-1-t07')
    digest=hashlib.sha256()
    with DEFAULT_ARCHIVE.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):digest.update(block)
    report['archive_sha256']=digest.hexdigest()
    prior=json.loads((ROOT/'docs/v3_1/T08_EVIDENCE_SUMMARY.json').read_text(encoding='utf-8'))
    check('entire_dataset_archive_unchanged_since_T08',report['archive_sha256']==prior['input_archive_sha256']['data'])
    check('models_never_resolve_active_independently',all('RawActiveSnapshot' not in n.get('compiled_code','') for n in models))
    for t in TABLES:
        node=next(n for n in models if n['name']=='nrm_'+t)
        code=node.get('compiled_code','')
        check('compiled_source_is_UUID_filtered_'+t,sid in code and 'WHERE r._snapshot_id =' in code and "s.status='READY'" in code)
    with connect() as c:
        check('no_transform_in_progress',int(c.cursor().execute("SELECT COUNT_BIG(*) FROM audit.TransformRun WHERE status='RUNNING'").fetchval())==0)
        binding=rows(c,'SELECT run_id,snapshot_id,dataset_version,processing_version,status FROM audit.TransformRun WHERE run_id=?',build['run_id'])
        check('pipeline_binding_recorded_and_successful',len(binding)==1 and binding[0]['status']=='SUCCESS' and str(binding[0]['snapshot_id']).lower()==sid and binding[0]['dataset_version']==build['dataset_version'])
        check('publication_is_validated_run',str(c.cursor().execute("SELECT run_id FROM audit.TransformPublication WHERE channel='T09'").fetchval()).lower()==build['run_id'])
        check('official_active_snapshot_unchanged',str(c.cursor().execute("SELECT snapshot_id FROM audit.RawActiveSnapshot WHERE dataset_key=N'ExpressCourierDW_v3_1_dirty_source'").fetchval()).lower()==sid)
        report['counts']={}
        for t in TABLES:
            raw=int(c.cursor().execute(f'SELECT COUNT_BIG(*) FROM raw.[{t}] WHERE _snapshot_id=?',sid).fetchval())
            dispositions={x['_base_disposition']:int(x['n']) for x in rows(c,f'SELECT _base_disposition,COUNT_BIG(*) n FROM transform.nrm_{t} GROUP BY _base_disposition')}
            kept=int(c.cursor().execute(f'SELECT COUNT_BIG(*) FROM stg.stg_{t}').fetchval())
            quality={x['_quality_status']:int(x['n']) for x in rows(c,f'SELECT _quality_status,COUNT_BIG(*) n FROM stg.stg_{t} GROUP BY _quality_status')}
            entry={'raw':raw,'retained':kept,'duplicates_removed':dispositions.get('DUPLICATE',0),'quarantined':dispositions.get('QUARANTINED',0),'quality':quality}
            report['counts'][t]=entry
            check('reconcile_'+t,raw==kept+entry['duplicates_removed']+entry['quarantined'] and kept==dispositions.get('KEEP',0),entry)
            keys=','.join('['+x+']' for x in KEYS[t])
            missing=' OR '.join('['+x+'] IS NULL' for x in KEYS[t])
            bad=int(c.cursor().execute(f'SELECT COUNT_BIG(*) FROM (SELECT {keys},COUNT_BIG(*) n FROM stg.stg_{t} GROUP BY {keys} HAVING COUNT_BIG(*)>1 OR {missing}) q').fetchval())
            check('unique_identity_'+t,bad==0)
        check('raw_official_2272919',sum(x['raw'] for x in report['counts'].values())==2272919)
        check('exact_2870_duplicates_removed',sum(x['duplicates_removed'] for x in report['counts'].values())==2870)
        report['issue_summary']=rows(c,'''SELECT source_table,error_code,action,COUNT_BIG(*) issue_count,COUNT(DISTINCT _raw_row_id) affected_records FROM audit.dq_issue GROUP BY source_table,error_code,action ORDER BY source_table,error_code''')
        report['record_summary']=rows(c,'''SELECT source_table,COUNT(DISTINCT _raw_row_id) records_with_any_issue,COUNT(DISTINCT CASE WHEN action IN ('NULL_FIELD','FLAG_ONLY','QUARANTINE') THEN _raw_row_id END) records_with_invalid_data FROM audit.dq_issue GROUP BY source_table ORDER BY source_table''')
        check('audit_unique_per_version',not rows(c,'''SELECT source_table,_raw_row_id,error_code,field_name FROM audit.dq_issue GROUP BY source_table,_raw_row_id,error_code,field_name HAVING COUNT_BIG(*)>1'''))
        check('one_final_disposition_per_record',not rows(c,'''SELECT source_table,_raw_row_id FROM audit.dq_issue GROUP BY source_table,_raw_row_id HAVING COUNT(DISTINCT final_disposition)>1'''))
        check('all_invalid_issues_have_impact_scope',int(c.cursor().execute("SELECT COUNT_BIG(*) FROM audit.dq_issue WHERE action IN ('NULL_FIELD','FLAG_ONLY','QUARANTINE')").fetchval())==int(c.cursor().execute('SELECT COUNT_BIG(*) FROM audit.dq_impact').fetchval()))
        check('invalid_fields_have_explicit_error_status',int(c.cursor().execute("SELECT COUNT_BIG(*) FROM stg.stg_shipments WHERE weight_kg IS NULL AND _q_weight_kg<>'ERROR'").fetchval())==0)
        check('all_negative_zero_weights_null_and_retained',int(c.cursor().execute("SELECT COUNT_BIG(*) FROM stg.stg_shipments s JOIN raw.shipments r ON r._raw_row_id=s._raw_row_id AND r._snapshot_id=s._snapshot_id WHERE TRY_CONVERT(DECIMAL(12,3),r.weight_kg)<=0 AND s.weight_kg IS NULL AND s._q_weight_kg='ERROR'").fetchval())==300)
        check('bad_created_at_not_repaired',int(c.cursor().execute("SELECT COUNT_BIG(*) FROM audit.dq_issue WHERE source_table='shipments' AND field_name='created_at' AND error_code='INVALID_TYPE'").fetchval())==40)
        badout=rows(c,"SELECT COUNT(DISTINCT _raw_row_id) n FROM audit.dq_issue WHERE source_table='hub_events' AND error_code='VISIT_CHRONOLOGY' AND field_name='event_at'")[0]['n']
        check('bad_OUT_chronology_detected',badout==100,badout)
        check('bad_OUT_not_open_inventory',int(c.cursor().execute("SELECT COUNT_BIG(*) FROM audit.dq_impact WHERE source_table='hub_events' AND error_code='VISIT_CHRONOLOGY' AND impact_state='UNKNOWN_PRESENCE'").fetchval())==100)
        ready={}
        for t in ('delivery_tasks','return_tasks','transfer_tasks'):
            ready[t]=int(c.cursor().execute(f"SELECT COUNT_BIG(*) FROM stg.stg_{t} WHERE ready_at>=CONVERT(DATETIME2(0),'2026-01-01',23)").fetchval())
        report['future_ready_2026']=ready
        check('47_future_ready_preserved',ready=={'delivery_tasks':33,'return_tasks':9,'transfer_tasks':5},ready)
        report['visit_types']=rows(c,'SELECT visit_type,COUNT(DISTINCT visit_id) visits FROM stg.stg_hub_events GROUP BY visit_type')
        check('all_five_visit_branches_preserved',{v['visit_type'] for v in report['visit_types']}=={'INITIAL','TRANSFER_IN','RETRY','RETURN_STAGING','RETURN_AT_ORIGIN'})
        report['shift_states']=rows(c,'SELECT shift_status,COUNT_BIG(*) shifts FROM stg.stg_employee_shifts GROUP BY shift_status')
        check('WORKED_OFF_ABSENT_preserved',{x['shift_status'] for x in report['shift_states']}=={'WORKED','OFF','ABSENT'})
        mixed=int(c.cursor().execute("SELECT COUNT_BIG(*) FROM (SELECT trip_id FROM stg.stg_transfer_tasks WHERE trip_id IS NOT NULL GROUP BY trip_id HAVING COUNT(DISTINCT direction)=2) q").fetchval())
        check('773_mixed_transfer_trips_preserved',mixed==773,mixed)
        check('no_hard_capacity_duplicate_parcel_stop_route_or_employee_overlap',int(c.cursor().execute("SELECT COUNT_BIG(*) FROM audit.dq_issue WHERE error_code IN ('HARD_SORT_CAPACITY','HARD_TRIP_CAPACITY','TRIP_DUPLICATE_PARCEL','STOP_ROUTE','EMPLOYEE_OVERLAP')").fetchval())==0)
        # A bad shift must affect associated task productivity eligibility, without deleting tasks.
        report['bad_shift_affected_tasks']=rows(c,'''SELECT i.source_table,COUNT(DISTINCT i._raw_row_id) tasks FROM audit.dq_issue i WHERE error_code IN ('SORT_SHIFT','TRIP_SHIFT') GROUP BY i.source_table''')
        report['capacity']=capacity_state(c)
        report['capacity']['log_file_allocated_mib']=float(c.cursor().execute('SELECT SUM(CONVERT(BIGINT,size))*8.0/1024 FROM sys.database_files WHERE type=1').fetchval())
        report['storage_by_schema']=rows(c,'''SELECT s.name schema_name,SUM(p.used_page_count)*8.0/1024 used_mib
FROM sys.dm_db_partition_stats p JOIN sys.objects o ON o.object_id=p.object_id JOIN sys.schemas s ON s.schema_id=o.schema_id GROUP BY s.name ORDER BY s.name''')
        check('capacity_below_T07_guard_limit',report['capacity']['data_used_mib']<9216 and report['capacity']['d_free_gib']>=10)
        check('raw_values_and_metadata_checksum_unchanged',raw_state(c)==baseline['raw'])
        check('legacy_catalog_columns_keys_FKs_rowcounts_unchanged',legacy_state(c)==baseline['legacy'])
        check('no_Fact_Dim_Mart_created',int(c.cursor().execute("SELECT COUNT_BIG(*) FROM sys.objects o JOIN sys.schemas s ON s.schema_id=o.schema_id WHERE o.type IN ('U','V') AND s.name IN ('dw','mart_delivery','mart_hub','mart_transfer','mart_staff')").fetchval())==0)
        report['samples']={}
        for t,field in [('shipments','weight_kg'),('shipments','created_at'),('shipments','service_id'),('hub_events','event_at'),('employee_shifts','actual_end_at'),('pickup_tasks','task_status')]:
            report['samples'][t+'.'+field]=rows(c,f'''SELECT TOP(4) i.error_code,r.[{field}] before_value,s.[{field}] after_value,s.[_q_{field}] field_status,s._quality_status,s._source_record_number
FROM audit.dq_issue i JOIN raw.[{t}] r ON i._raw_row_id=r._raw_row_id AND i._snapshot_id=r._snapshot_id JOIN stg.stg_{t} s ON s._raw_row_id=i._raw_row_id
WHERE i.source_table=? AND i.field_name=? ORDER BY i.error_code,i._source_record_number''',t,field)
        if verify_raw:
            source=RawSource();report['full_raw_verification']={}
            for t,spec in TABLES.items():
                f=rows(c,'SELECT file_id,batch_id,source_content_sha256 FROM audit.RawFile WHERE snapshot_id=? AND batch_id=(SELECT load_batch_id FROM audit.RawSnapshot WHERE snapshot_id=?) AND file_name=?',sid,sid,spec['filename'])[0]
                info=FileInfo(t,spec['filename'],spec['official_sha256'],spec['official_rows'])
                info.content_sha=f['source_content_sha256']
                report['full_raw_verification'][t]=verify_file(c,source,info,sid,f['file_id'],f['batch_id'])
                dump(EVIDENCE/'acceptance.json',report)
            check('all_Raw_fields_and_metadata_still_equal_official_CSV',len(report['full_raw_verification'])==16)
        dump(EVIDENCE/'content_after.json',content_state(c))
    current=file_state();modified=[n for n,h in baseline['files'].items() if current.get(n)!=h]
    report['baseline_files_modified']=modified
    check('baseline_files_preserved',set(modified)<= {'docs/v3_1/ExpressCourierDW_v3_1_CONTEXT_UPDATED.md','docs/v3_1/ExpressCourierDW_v3_1_TASKS_UPDATED.md'})
    dump(EVIDENCE/'acceptance.json',report)
    print(report['status'],sum(x['status']=='PASS' for x in report['checks']),'/',len(report['checks']))
    return report

from pathlib import Path
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--verify-raw',action='store_true');a=p.parse_args()
    try:
        result=accept(verify_raw=a.verify_raw)
    except Exception as exc:
        path=EVIDENCE/'acceptance.json'
        failed=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {'checks':[]}
        failed.update(status='FAIL',exception=str(exc))
        dump(path,failed)
        stamp=datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f')
        dump(EVIDENCE/('acceptance_failed_'+stamp+'.json'),failed)
        raise
    raise SystemExit(0 if result['status']=='PASS' else 1)
