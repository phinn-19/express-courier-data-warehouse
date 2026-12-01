"""T08 actual SQL acceptance and replay; no staging or business transformations."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

import pyodbc

from environment import ROOT, SERVER, DATABASE, DRIVER, connect, write_guard_sql
from raw_source import TABLES, DATASET, CONTRACT, DEFAULT_ARCHIVE, RawSource
from raw_loader import active_snapshot, capacity_state, load
from raw_schema import validate_raw_schema

pyodbc.pooling = False


def rows(connection, sql, *parameters):
    cursor = connection.cursor().execute(sql, *parameters)
    names = [col[0] for col in cursor.description]
    return [dict(zip(names, row)) for row in cursor.fetchall()]


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def legacy_catalog(connection):
    return {
        'tables': rows(connection, '''SELECT s.name schema_name,t.name table_name,SUM(p.rows) row_count
FROM sys.tables t JOIN sys.schemas s ON s.schema_id=t.schema_id
JOIN sys.partitions p ON p.object_id=t.object_id AND p.index_id IN(0,1)
GROUP BY s.name,t.name ORDER BY s.name,t.name'''),
        'columns': rows(connection, '''SELECT s.name schema_name,t.name table_name,c.column_id,c.name,
c.system_type_id,c.max_length,c.precision,c.scale,c.is_nullable,c.is_identity
FROM sys.tables t JOIN sys.schemas s ON s.schema_id=t.schema_id JOIN sys.columns c ON c.object_id=t.object_id
ORDER BY s.name,t.name,c.column_id'''),
        'keys': rows(connection, '''SELECT s.name schema_name,t.name table_name,k.name,k.type_desc
FROM sys.key_constraints k JOIN sys.tables t ON t.object_id=k.parent_object_id
JOIN sys.schemas s ON s.schema_id=t.schema_id ORDER BY s.name,t.name,k.name'''),
        'fks': rows(connection, '''SELECT s.name schema_name,t.name table_name,f.name,
f.is_disabled,f.is_not_trusted
FROM sys.foreign_keys f JOIN sys.tables t ON t.object_id=f.parent_object_id
JOIN sys.schemas s ON s.schema_id=t.schema_id ORDER BY s.name,t.name,f.name'''),
    }


def accept(run_dir: Path, first_batch: str, *, replay_batch: str | None = None):
    report = {'task': 'T08', 'status': 'RUNNING', 'checked_at_utc': datetime.now(timezone.utc).isoformat(),
              'server': SERVER, 'database': DATABASE, 'checks': []}
    output = run_dir / 'official_acceptance.json'

    def save():
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str) + '\n', encoding='utf-8')

    def check(name, condition, detail=None):
        report['checks'].append({'name': name, 'status': 'PASS' if condition else 'FAIL', 'detail': detail})
        if not condition:
            report['status'] = 'FAIL'
        save()
        if not condition:
            raise AssertionError(name)

    first = json.loads((ROOT / 'logs/t08/batches' / first_batch / 'result.json').read_text(encoding='utf-8'))
    fixture_path = run_dir / 'fixture_tests_published/fixture_acceptance.json'
    if not fixture_path.exists():
        fixture_path = run_dir / 'fixture_tests_final/fixture_acceptance.json'
    fixture = json.loads(fixture_path.read_text(encoding='utf-8'))
    report.update({'first_load': first, 'fixture': fixture})
    check('fixture_29_checks_pass', fixture['status'] == 'PASS' and len(fixture['checks']) == 29
          and all(c['status'] == 'PASS' for c in fixture['checks']))
    check('official_initial_load_committed', first['status'] == 'SUCCESS' and first['rows_inserted'] == 2272919)
    sid = first['snapshot_id']
    with connect() as connection:
        before = {t: rows(connection, f'SELECT COUNT_BIG(*) row_count,MAX(_raw_row_id) max_identity FROM raw.[{t}]')[0] for t in TABLES}
    if replay_batch:
        prior = json.loads((run_dir / 'official_acceptance_first_attempt.json').read_text(encoding='utf-8'))
        prior_proof = next(c for c in prior['checks'] if c['name'] == 'physical_counts_and_identities_unchanged_by_replay')
        if prior['official_replay']['batch_id'] != replay_batch or prior_proof['status'] != 'PASS':
            raise RuntimeError('REPLAY_PRE_STATE_EVIDENCE_REQUIRED')
        before = prior_proof['detail']['before']
        report['replay_pre_state_source'] = str(run_dir / 'official_acceptance_first_attempt.json')
        replay = json.loads((ROOT / 'logs/t08/batches' / replay_batch / 'result.json').read_text(encoding='utf-8'))
    else:
        replay = load(RawSource())
    report['official_replay'] = replay
    check('official_replay_reuses_A_without_insert', replay['status'] == 'REUSED' and replay['snapshot_id'] == sid
          and replay['active_snapshot'] == sid and replay['rows_inserted'] == 0)

    with connect() as connection:
        after = {t: rows(connection, f'SELECT COUNT_BIG(*) row_count,MAX(_raw_row_id) max_identity FROM raw.[{t}]')[0] for t in TABLES}
        check('physical_counts_and_identities_unchanged_by_replay', before == after, {'before': before, 'after': after})
        check('unicode_business_schema_matches_contract', validate_raw_schema(connection))
        counts = {}
        for table, spec in TABLES.items():
            actual = int(connection.cursor().execute(f'SELECT COUNT_BIG(*) FROM raw.[{table}] WHERE _snapshot_id=?', sid).fetchval())
            counts[table] = {'manifest': spec['official_rows'], 'active': actual, 'physical': after[table]['row_count']}
            check('manifest_count_' + table, actual == spec['official_rows'], counts[table])
        report['row_counts'] = counts
        check('official_total_2272919', sum(v['active'] for v in counts.values()) == 2272919)
        for label, result in [('initial', first), ('replay', replay)]:
            check(label + '_all_fields_and_technical_metadata_equal_source', len(result['files']) == 16
                  and all(f.get('exact_fields_equal') and f['rows'] == TABLES[f['table']]['official_rows']
                          for f in result['files'].values()),
                  {name: {'rows': f['rows'], 'exact_fields_equal': f.get('exact_fields_equal'),
                          'stored_content_sha256': f.get('stored_content_sha256')} for name, f in result['files'].items()})
        report['file_audit'] = rows(connection, '''SELECT file_name,expected_sha256,actual_sha256,expected_rows,
source_rows,loaded_rows,verified_rows,status,source_content_sha256,stored_content_sha256,
source_bytes,header_json,max_utf16_units_json,load_seconds,verify_seconds,started_at_utc,finished_at_utc
FROM audit.RawFile WHERE batch_id=? ORDER BY file_id''', first_batch)
        check('SQL_audit_16_committed_exact_hashes_counts', len(report['file_audit']) == 16 and all(
            f['status'] == 'COMMITTED' and f['source_rows'] == f['loaded_rows'] == f['verified_rows'] == f['expected_rows']
            and f['expected_sha256'] == f['actual_sha256'] == TABLES[f['file_name'][:-4]]['official_sha256']
            and f['source_content_sha256'] == f['stored_content_sha256'] for f in report['file_audit']))
        report['duplicates'] = {t: int(connection.cursor().execute(
            f'SELECT COALESCE(SUM(n-1),0) FROM (SELECT COUNT_BIG(*) n FROM raw.[{t}] WHERE _snapshot_id=? GROUP BY _row_sha256 HAVING COUNT_BIG(*)>1) d', sid).fetchval()) for t in TABLES}
        check('exact_duplicate_rows_retained', sum(report['duplicates'].values()) == 2870, report['duplicates'])
        dirty = rows(connection, '''SELECT
SUM(CASE WHEN TRY_CONVERT(DECIMAL(18,5),weight_kg)<0 THEN 1 ELSE 0 END) negative_weights,
SUM(CASE WHEN TRY_CONVERT(DECIMAL(18,5),weight_kg)=0 THEN 1 ELSE 0 END) zero_weights,
SUM(CASE WHEN created_at<>'' AND TRY_CONVERT(DATETIME2,created_at,120) IS NULL AND TRY_CONVERT(DATETIME2,created_at,103) IS NULL THEN 1 ELSE 0 END) invalid_created_at,
SUM(CASE WHEN known.found IS NULL THEN 1 ELSE 0 END) invalid_service
FROM raw.shipments r OUTER APPLY (SELECT TOP(1) 1 found FROM raw.services s WHERE s._snapshot_id=r._snapshot_id AND s.service_id=UPPER(TRIM(r.service_id))) known
WHERE r._snapshot_id=?''', sid)[0]
        report['dirty_signals'] = dirty
        check('negative_and_zero_weights_retained', dirty['negative_weights'] == 200 and dirty['zero_weights'] == 100, dirty)
        check('invalid_timestamp_strings_retained', dirty['invalid_created_at'] >= 40)
        check('invalid_service_codes_retained', dirty['invalid_service'] >= 80)
        report['dirty_samples'] = {
            'invalid_weight': rows(connection, '''SELECT TOP(3) _source_record_number,shipment_id,weight_kg FROM raw.shipments WHERE _snapshot_id=? AND TRY_CONVERT(DECIMAL(18,5),weight_kg)<=0 ORDER BY _source_record_number''', sid),
            'invalid_timestamp': rows(connection, '''SELECT TOP(3) _source_record_number,shipment_id,created_at FROM raw.shipments WHERE _snapshot_id=? AND created_at<>'' AND TRY_CONVERT(DATETIME2,created_at,120) IS NULL AND TRY_CONVERT(DATETIME2,created_at,103) IS NULL ORDER BY _source_record_number''', sid),
            'invalid_code': rows(connection, '''SELECT TOP(3) r._source_record_number,r.shipment_id,r.service_id FROM raw.shipments r WHERE r._snapshot_id=? AND NOT EXISTS(SELECT 1 FROM raw.services s WHERE s._snapshot_id=r._snapshot_id AND s.service_id=UPPER(TRIM(r.service_id))) ORDER BY r._source_record_number''', sid),
            'whitespace': rows(connection, '''SELECT TOP(3) _source_record_number,event_id,event_type,DATALENGTH(event_type) utf16_bytes FROM raw.hub_events WHERE _snapshot_id=? AND DATALENGTH(event_type)<>DATALENGTH(TRIM(event_type)) ORDER BY _source_record_number''', sid),
            'case': rows(connection, '''SELECT TOP(3) _source_record_number,pickup_task_id,task_status FROM raw.pickup_tasks WHERE _snapshot_id=? AND task_status<>UPPER(task_status COLLATE Latin1_General_100_CI_AS) COLLATE Latin1_General_100_BIN2 ORDER BY _source_record_number''', sid),
            'alternate_time_format': rows(connection, '''SELECT TOP(3) _source_record_number,event_id,event_at FROM raw.hub_events WHERE _snapshot_id=? AND event_at LIKE '%/%' ORDER BY _source_record_number''', sid),
            'empty': rows(connection, '''SELECT TOP(3) _source_record_number,delivery_task_id,failure_reason,DATALENGTH(failure_reason) utf16_bytes FROM raw.delivery_tasks WHERE _snapshot_id=? AND DATALENGTH(failure_reason)=0 ORDER BY _source_record_number''', sid),
        }
        check('whitespace_case_time_format_empty_retained', all(report['dirty_samples'].values()), report['dirty_samples'])
        report['table_storage'] = rows(connection, '''SELECT t.name table_name,SUM(CASE WHEN p.index_id IN(0,1) THEN p.row_count ELSE 0 END) physical_rows,
SUM(p.reserved_page_count)*8.0/1024 reserved_mib,SUM(p.used_page_count)*8.0/1024 used_mib,
SUM(CASE WHEN p.index_id IN(0,1) THEN p.in_row_data_page_count+p.lob_used_page_count+p.row_overflow_used_page_count ELSE 0 END)*8.0/1024 row_data_mib,
(SUM(p.used_page_count)-SUM(CASE WHEN p.index_id IN(0,1) THEN p.in_row_data_page_count+p.lob_used_page_count+p.row_overflow_used_page_count ELSE 0 END))*8.0/1024 index_and_overhead_mib
FROM sys.dm_db_partition_stats p JOIN sys.tables t ON t.object_id=p.object_id
WHERE t.schema_id=SCHEMA_ID('raw') GROUP BY t.name ORDER BY t.name''')
        report['database_capacity'] = capacity_state(connection)
        report['database_files'] = rows(connection, 'SELECT name,type_desc,physical_name,size*8.0/1024 allocated_mib,max_size*8.0/1024 max_mib,FILEPROPERTY(name,\'SpaceUsed\')*8.0/1024 used_mib FROM sys.database_files')
        check('data_below_10_GiB_and_guard_threshold', report['database_capacity']['data_used_mib'] < 9216)
        report['active_snapshot'] = rows(connection, '''SELECT a.dataset_key,a.snapshot_id,a.activated_by_batch_id,a.activated_at_utc,
s.dataset_version,s.status,s.expected_rows,s.loaded_rows,s.verified_files FROM audit.RawActiveSnapshot a
JOIN audit.RawSnapshot s ON s.snapshot_id=a.snapshot_id WHERE a.dataset_key=?''', DATASET)[0]
        check('final_active_is_official_complete_snapshot', str(report['active_snapshot']['snapshot_id']).lower() == sid
              and report['active_snapshot']['status'] == 'READY' and report['active_snapshot']['verified_files'] == 16
              and report['active_snapshot']['loaded_rows'] == 2272919)
        report['publications'] = rows(connection, 'SELECT * FROM audit.RawPublication WHERE dataset_key=? ORDER BY publication_id', DATASET)
        report['batch_audit'] = rows(connection, 'SELECT * FROM audit.RawBatch WHERE dataset_key=? ORDER BY started_at_utc', DATASET)
        report['fixture_audit_counts'] = rows(connection, "SELECT dataset_key,status,COUNT(*) batches FROM audit.RawBatch WHERE dataset_key LIKE 'T08_TEST_%' GROUP BY dataset_key,status ORDER BY dataset_key,status")
        check('no_running_batches_remain', connection.cursor().execute("SELECT COUNT(*) FROM audit.RawBatch WHERE status='RUNNING'").fetchval() == 0)
        check('16_raw_tables', connection.cursor().execute("SELECT COUNT(*) FROM sys.tables WHERE schema_id=SCHEMA_ID('raw')").fetchval() == 16)
        check('no_raw_business_FK', connection.cursor().execute("SELECT COUNT(*) FROM sys.foreign_keys WHERE schema_id=SCHEMA_ID('raw')").fetchval() == 0)
        report['raw_unique_index_columns'] = rows(connection, '''SELECT t.name table_name,i.name index_name,c.name column_name
FROM sys.tables t JOIN sys.indexes i ON i.object_id=t.object_id
JOIN sys.index_columns ic ON ic.object_id=i.object_id AND ic.index_id=i.index_id
JOIN sys.columns c ON c.object_id=ic.object_id AND c.column_id=ic.column_id
WHERE t.schema_id=SCHEMA_ID('raw') AND i.is_unique=1 AND ic.key_ordinal>0
ORDER BY t.name,i.name,ic.key_ordinal''')
        check('unique_constraints_only_on_technical_keys', all(r['column_name'].startswith('_') for r in report['raw_unique_index_columns']))
        check('T09_and_later_objects_absent', connection.cursor().execute("SELECT COUNT(*) FROM sys.objects WHERE is_ms_shipped=0 AND schema_id IN(SCHEMA_ID('stg'),SCHEMA_ID('transform'),SCHEMA_ID('dw'),SCHEMA_ID('quarantine'),SCHEMA_ID('mart_delivery'),SCHEMA_ID('mart_hub'),SCHEMA_ID('mart_transfer'),SCHEMA_ID('mart_staff'))").fetchval() == 0)
    with connect() as reader:
        reader.cursor().execute("EXECUTE AS USER='v31_raw_reader_probe';")
        pinned = str(reader.cursor().execute('EXEC audit.OpenRawSnapshot;').fetchval()).lower()
        view_counts = {t: int(reader.cursor().execute(f'SELECT COUNT_BIG(*) FROM raw.v_current_{t}').fetchval()) for t in TABLES}
        check('restricted_reader_reads_only_official_snapshot', pinned == sid and all(view_counts[t] == spec['official_rows'] for t,spec in TABLES.items()), view_counts)
        reader.cursor().execute('REVERT;')
    baseline = json.loads((ROOT / 'logs/t07/final_state_20261130_135350.json').read_text(encoding='utf-8'))
    report['legacy_after'] = {}
    for database, expected in baseline['source_final'].items():
        with pyodbc.connect(f'DRIVER={{{DRIVER}}};SERVER={SERVER};DATABASE={database};Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;',autocommit=True) as connection:
            current = legacy_catalog(connection)
        report['legacy_after'][database] = current
        for kind in ['tables','columns','keys','fks']:
            check(database + '_' + kind + '_unchanged_from_T07', current[kind] == expected[kind])
        with pyodbc.connect(f'DRIVER={{{DRIVER}}};SERVER={SERVER};DATABASE={database};Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;',autocommit=True) as wrong:
            refused = False
            try:
                wrong.cursor().execute(write_guard_sql() + "SELECT N'GUARD_SHOULD_HAVE_THROWN';")
            except pyodbc.Error as exc:
                refused = '51031' in str(exc) and 'V31_WRITE_GUARD_REFUSED' in str(exc)
            check(database + '_SQL_guard_throws_51031', refused)
    design = DEFAULT_ARCHIVE.with_name('ExpressCourierDW_v3_1_DESIGN_APPROVED.zip')
    report['input_archive_sha256'] = {'data': sha(DEFAULT_ARCHIVE), 'design': sha(design)}
    original_backup = Path(r'D:\ExpressCourierDW_Backups\T07_20261130_135350')
    check('official_input_archives_unchanged_from_T07_backup',
          report['input_archive_sha256']['data'] == sha(original_backup / DEFAULT_ARCHIVE.name)
          and report['input_archive_sha256']['design'] == sha(original_backup / design.name), report['input_archive_sha256'])
    with zipfile.ZipFile(design) as archive:
        approved = {}
        for member in archive.namelist():
            name = Path(member).name
            if any(token in name for token in ('T03_', 'T04_', 'T05_', 'T06_')) and not member.endswith('/'):
                path = ROOT / 'docs/v3_1' / name
                if path.exists():
                    approved[name] = sha(path) == hashlib.sha256(archive.read(member)).hexdigest()
        check('approved_T03_T06_files_byte_identical', bool(approved) and all(approved.values()), approved)
    check('SQL_write_guard_rejects_legacy_in_actual_connections', all(c['status'] == 'PASS' for c in fixture['checks'] if c['name'].startswith('guard_blocks_')))
    report['git'] = {name: subprocess.check_output(['git', *args],cwd=ROOT,text=True).strip() for name,args in {
        'branch':['branch','--show-current'], 'head':['rev-parse','HEAD'], 'status':['status','--short']}.items()}
    report['status'] = 'PASS'
    save()
    print('OFFICIAL_ACCEPTANCE_PASS', len(report['checks']), output, flush=True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir', type=Path, required=True)
    parser.add_argument('--first-batch', required=True)
    parser.add_argument('--replay-batch')
    args = parser.parse_args()
    accept(args.run_dir, args.first_batch, replay_batch=args.replay_batch)


if __name__ == '__main__':
    main()
