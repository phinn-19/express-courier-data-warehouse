"""Lossless T08 snapshot loader. Production reads raw members only, via .venv."""
from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time
import uuid

import pyodbc

from environment import ROOT, assert_connection, connect, write_guard_sql
from raw_schema import ensure_schema, validate_raw_schema
from raw_source import CONTRACT, DATASET, TABLES, DEFAULT_ARCHIVE, RawSource, row_fingerprint

LOADER_VERSION = 'v3.1-t08-1'
LOCK = 'ExpressCourierDW_V3_1:T08:RawWriter'


def write(connection, statement, *params):
    assert_connection(connection)
    return connection.cursor().execute(write_guard_sql() + statement, *params)


def acquire_lock(connection):
    row = connection.cursor().execute('''DECLARE @r INT;
EXEC @r=sys.sp_getapplock @Resource=?,@LockMode='Exclusive',@LockOwner='Session',@LockTimeout=0;
SELECT @r;''', LOCK).fetchone()
    if row[0] < 0:
        raise RuntimeError('RAW_WRITER_ALREADY_RUNNING')


def active_snapshot(connection, dataset_key=DATASET):
    value = connection.cursor().execute(
        'SELECT snapshot_id FROM audit.RawActiveSnapshot WHERE dataset_key=?', dataset_key
    ).fetchval()
    return str(value).lower() if value else None


def snapshot_count(connection, snapshot_id):
    return sum(int(connection.cursor().execute(
        f'SELECT COUNT_BIG(*) FROM raw.[{table}] WHERE _snapshot_id=?', snapshot_id
    ).fetchval()) for table in TABLES)


def verify_file(connection, source, info, snapshot_id, physical_file_id, physical_batch_id):
    started = time.perf_counter(); digest = hashlib.sha256(); count = 0
    columns = ','.join('[' + c + ']' for c in TABLES[info.table]['columns'])
    cursor = connection.cursor().execute(
        f'SELECT _source_record_number,_source_row_number,_source_file_id,_batch_id,_row_sha256,{columns} '
        f'FROM raw.[{info.table}] WHERE _snapshot_id=? ORDER BY _source_record_number', snapshot_id
    )
    expected = iter(source.iter_rows(info.table))
    while True:
        batch = cursor.fetchmany(2000)
        if not batch:
            break
        for stored in batch:
            entry = next(expected, None)
            if entry is None:
                raise RuntimeError('SQL_HAS_EXTRA_ROWS: ' + info.filename)
            number, values = entry; actual = tuple(stored[5:])
            fingerprint = row_fingerprint(actual)
            if (
                actual != values or stored[0] != number or stored[1] != number + 1
                or stored[2] != physical_file_id
                or str(stored[3]).lower() != str(physical_batch_id).lower()
                or bytes(stored[4]) != fingerprint
            ):
                raise RuntimeError(f'LOSSLESS_CONTENT_OR_METADATA_MISMATCH: {info.filename} record {number}')
            digest.update(fingerprint); count += 1
    if next(expected, None) is not None or count != info.rows:
        raise RuntimeError('SQL_ROW_COUNT_MISMATCH: ' + info.filename)
    if digest.hexdigest() != info.content_sha or source.file_hash(info.filename) != info.expected_sha:
        raise RuntimeError('SOURCE_OR_SQL_CONTENT_CHANGED: ' + info.filename)
    return {'rows': count, 'stored_content_sha256': digest.hexdigest(),
            'verify_seconds': time.perf_counter() - started, 'exact_fields_equal': True}


def capacity_state(connection):
    state = assert_connection(connection, check_capacity=False)
    row = connection.cursor().execute('''SELECT total_log_size_in_bytes,used_log_space_in_bytes,
used_log_space_in_percent FROM sys.dm_db_log_space_usage''').fetchone()
    state.update({'log_allocated_mib': float(row[0]) / 1024**2,
                  'log_used_mib': float(row[1]) / 1024**2, 'log_used_percent': float(row[2])})
    return state


def load(source, *, dataset_key=DATASET, fixture=False, fail_after_rows=None, batch_size=1000):
    if dataset_key != DATASET and not (fixture and dataset_key.startswith('T08_TEST_')):
        raise ValueError('DATASET_CHANNEL_REFUSED')
    if fixture and dataset_key == DATASET:
        raise ValueError('FIXTURE_CANNOT_PUBLISH_OFFICIAL_DATASET')
    if fail_after_rows is not None and not fixture:
        raise ValueError('FAULT_INJECTION_ONLY_ON_FIXTURE_CHANNEL')
    if not 1 <= batch_size <= 5000:
        raise ValueError('batch_size must be 1..5000')
    batch_id = str(uuid.uuid4()); started = time.perf_counter()
    report = {'batch_id': batch_id, 'dataset_key': dataset_key, 'status': 'RUNNING',
              'source_ref': source.label, 'fixture': fixture, 'files': {}, 'rows_attempted': 0}
    evidence = ROOT / 'logs/t08/batches' / batch_id
    evidence.mkdir(parents=True, exist_ok=False)
    report['evidence_dir'] = str(evidence)
    report['started_at_utc'] = datetime.now(timezone.utc).isoformat()
    control = connect(); data = None; locked = False; batch_logged = False
    snapshot_id = None; reuse = False; infos = []

    def save():
        report['elapsed_seconds'] = time.perf_counter() - started
        (evidence / 'result.json').write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str) + '\n', encoding='utf-8')

    def file_event(event, info, error=None):
        if event == 'START':
            info.file_id = int(write(control, '''INSERT audit.RawFile
(batch_id,file_name,expected_sha256,expected_rows,status,header_json)
OUTPUT INSERTED.file_id VALUES(?,?,?,?,'VALIDATING',?)''',
                batch_id, info.filename, info.expected_sha, info.rows,
                json.dumps(list(TABLES[info.table]['columns']))).fetchval())
        else:
            write(control, '''UPDATE audit.RawFile SET actual_sha256=?,source_bytes=?,
source_rows=?,status=?,max_utf16_units_json=?,source_content_sha256=?,error_message=?
WHERE file_id=?''', info.actual_sha or None, info.source_bytes, info.rows if event == 'VALIDATED' else 0,
                  event, json.dumps(info.max_units), info.content_sha or None,
                  str(error) if error else None, info.file_id)
        report['files'][info.filename] = {'preflight': event, **asdict(info)}

    try:
        acquire_lock(control); locked = True
        ensure_schema(control)
        write(control, '''INSERT audit.RawBatch(batch_id,dataset_key,source_ref,status,loader_version)
VALUES(?,?,?,'RUNNING',?)''', batch_id, dataset_key, source.label, LOADER_VERSION)
        batch_logged = True
        manifest, manifest_sha, version, infos = source.inspect(fixture=fixture, on_file=file_event)
        report.update({'dataset_version': version, 'manifest_sha256': manifest_sha,
                       'expected_rows': sum(f.rows for f in infos), 'capacity_before': capacity_state(control)})
        existing = control.cursor().execute('''SELECT snapshot_id,status,load_batch_id
FROM audit.RawSnapshot WHERE dataset_key=? AND dataset_version=?''', dataset_key, version).fetchone()
        if existing:
            snapshot_id = str(existing[0]).lower(); reuse = existing[1] == 'READY'
            if not reuse:
                if snapshot_count(control, snapshot_id) != 0:
                    raise RuntimeError('INCOMPLETE_SNAPSHOT_HAS_COMMITTED_ROWS_STOP_FOR_INSPECTION')
                # A crashed writer lost its session lock and SQL transaction. Keep its audit trail.
                write(control, '''UPDATE audit.RawFile SET status='ROLLED_BACK',loaded_rows=0,
finished_at_utc=SYSUTCDATETIME() WHERE batch_id IN
(SELECT batch_id FROM audit.RawBatch WHERE snapshot_id=? AND status='RUNNING');
UPDATE audit.RawBatch SET status='FAILED',error_message=N'Writer lost session lock before publication',
finished_at_utc=SYSUTCDATETIME() WHERE snapshot_id=? AND status='RUNNING';
UPDATE audit.RawSnapshot SET status='LOADING',load_batch_id=?,finished_at_utc=NULL
WHERE snapshot_id=?''', snapshot_id, snapshot_id, batch_id, snapshot_id)
        else:
            snapshot_id = str(uuid.uuid4())
            write(control, '''INSERT audit.RawSnapshot(snapshot_id,dataset_key,dataset_version,status,
load_batch_id,manifest_sha256,expected_rows) VALUES(?,?,?,'LOADING',?,?,?)''',
                  snapshot_id, dataset_key, version, batch_id, manifest_sha, report['expected_rows'])
        report.update({'snapshot_id': snapshot_id, 'reused_snapshot': reuse,
                       'previous_active_snapshot': active_snapshot(control, dataset_key)})
        write(control, '''UPDATE audit.RawBatch SET dataset_version=?,snapshot_id=?,rows_read=? WHERE batch_id=?;
UPDATE audit.RawFile SET snapshot_id=? WHERE batch_id=?''',
              version, snapshot_id, report['expected_rows'], batch_id, snapshot_id, batch_id)
        physical_batch_id = str(existing[2]).lower() if reuse else batch_id
        physical_files = dict(control.cursor().execute(
            'SELECT file_name,file_id FROM audit.RawFile WHERE batch_id=?', physical_batch_id
        ).fetchall())
        data = connect(); data.timeout = 0
        write(data, 'SET XACT_ABORT ON; BEGIN TRANSACTION;')
        for info in infos:
            load_started = time.perf_counter(); loaded = 0
            if not reuse:
                columns = list(TABLES[info.table]['columns'])
                technical = ['_snapshot_id','_source_file_id','_source_record_number','_source_row_number','_batch_id','_row_sha256']
                insert = f'INSERT raw.[{info.table}] (' + ','.join('['+c+']' for c in technical + columns) + ') VALUES (' + ','.join('?' for _ in technical + columns) + ')'
                cursor = data.cursor(); cursor.fast_executemany = True
                cursor.setinputsizes([
                    (pyodbc.SQL_VARCHAR,36,0),(pyodbc.SQL_BIGINT,0,0),
                    (pyodbc.SQL_BIGINT,0,0),(pyodbc.SQL_BIGINT,0,0),
                    (pyodbc.SQL_VARCHAR,36,0),(pyodbc.SQL_BINARY,32,0),
                    *[(pyodbc.SQL_WVARCHAR,n,0) for n in TABLES[info.table]['columns'].values()],
                ])
                buffer = []

                def flush():
                    nonlocal loaded
                    assert_connection(data)
                    data.cursor().execute(write_guard_sql())
                    cursor.executemany(insert, buffer)
                    loaded += len(buffer); report['rows_attempted'] += len(buffer); buffer.clear()
                    if fail_after_rows is not None and report['rows_attempted'] >= fail_after_rows:
                        raise RuntimeError('INJECTED_MID_LOAD_FAILURE after ' + str(report['rows_attempted']) + ' rows')

                for number, row in source.iter_rows(info.table):
                    buffer.append((snapshot_id,info.file_id,number,number+1,batch_id,row_fingerprint(row),*row))
                    if len(buffer) >= batch_size:
                        flush()
                if buffer:
                    flush()
                if loaded != info.rows:
                    raise RuntimeError('LOAD_ROW_COUNT_CHANGED: ' + info.filename)
                cursor.close()
            load_seconds = time.perf_counter() - load_started
            verified = verify_file(data, source, info, snapshot_id, physical_files[info.filename], physical_batch_id)
            report['files'][info.filename].update(verified)
            report['files'][info.filename].update({'load_seconds': load_seconds, 'rows_inserted': loaded})
            write(control, '''UPDATE audit.RawFile SET status='VERIFIED',verified_rows=?,stored_content_sha256=?,
load_seconds=?,verify_seconds=? WHERE file_id=?''', verified['rows'], verified['stored_content_sha256'],
                  load_seconds, verified['verify_seconds'], info.file_id)
            state = capacity_state(data)
            report.setdefault('capacity_samples', []).append({'file': info.filename, **state})
            if state['log_used_mib'] >= 3686:
                raise RuntimeError('LOG_CAPACITY_REFUSED_BEFORE_4_GIB_LIMIT')
            print(f"VERIFIED {info.filename}: {verified['rows']:,}; inserted={loaded:,}", flush=True)
            save()
        # Recheck all bytes immediately before publication, including early files
        # that could have changed while later files were loading/verifying.
        for info in infos:
            if source.file_hash(info.filename) != info.expected_sha:
                raise RuntimeError('SOURCE_CHANGED_BEFORE_PUBLICATION: ' + info.filename)
        with source.binary('manifest.json') as stream:
            if hashlib.sha256(stream.read()).hexdigest() != manifest_sha:
                raise RuntimeError('MANIFEST_CHANGED_BEFORE_PUBLICATION')
        previous = active_snapshot(control, dataset_key)
        terminal = 'REUSED' if reuse else 'SUCCESS'
        action = 'REUSE_CURRENT' if previous == snapshot_id else ('REACTIVATE' if reuse else 'LOAD')
        if not reuse:
            write(data, '''UPDATE audit.RawSnapshot SET status='READY',loaded_rows=expected_rows,
verified_files=16,finished_at_utc=SYSUTCDATETIME() WHERE snapshot_id=? AND status='LOADING' ''', snapshot_id)
        for info in infos:
            write(data, '''UPDATE audit.RawFile SET status=?,loaded_rows=?,finished_at_utc=SYSUTCDATETIME()
WHERE file_id=?''', 'REUSED' if reuse else 'COMMITTED', 0 if reuse else info.rows, info.file_id)
        write(data, '''UPDATE audit.RawBatch SET status=?,rows_inserted=?,rows_attempted=?,
elapsed_seconds=?,finished_at_utc=SYSUTCDATETIME() WHERE batch_id=?''', terminal,
              0 if reuse else report['expected_rows'], report['rows_attempted'], time.perf_counter()-started, batch_id)
        write(data, '''UPDATE audit.RawActiveSnapshot SET snapshot_id=?,activated_by_batch_id=?,
activated_at_utc=SYSUTCDATETIME() WHERE dataset_key=?;
IF @@ROWCOUNT=0 INSERT audit.RawActiveSnapshot(dataset_key,snapshot_id,activated_by_batch_id) VALUES(?,?,?);
INSERT audit.RawPublication(dataset_key,previous_snapshot_id,snapshot_id,batch_id,action) VALUES(?,?,?,?,?)''',
              snapshot_id,batch_id,dataset_key,dataset_key,snapshot_id,batch_id,
              dataset_key,previous,snapshot_id,batch_id,action)
        write(data, 'COMMIT TRANSACTION;')
        report.update({'status': terminal, 'rows_inserted': 0 if reuse else report['expected_rows'],
                       'active_snapshot': active_snapshot(control, dataset_key), 'capacity_after': capacity_state(control)})
        save(); return report
    except Exception as exc:
        if data is not None:
            try:
                data.cursor().execute('IF @@TRANCOUNT>0 ROLLBACK TRANSACTION;')
            except pyodbc.Error:
                pass
        # Resolve a lost COMMIT acknowledgement using the status committed atomically with publication.
        committed = control.cursor().execute('SELECT status FROM audit.RawBatch WHERE batch_id=?', batch_id).fetchval() if batch_logged else None
        if committed in ('SUCCESS','REUSED'):
            report.update({'status': committed, 'commit_ack_recovered': True,
                           'active_snapshot': active_snapshot(control,dataset_key)})
            save(); return report
        report.update({'status':'FAILED','error':str(exc),'error_type':type(exc).__name__,'rows_inserted':0})
        if batch_logged:
            write(control, '''UPDATE audit.RawBatch SET status='FAILED',error_message=?,rows_attempted=?,
elapsed_seconds=?,finished_at_utc=SYSUTCDATETIME() WHERE batch_id=?;
UPDATE audit.RawFile SET status=CASE WHEN status='FAILED' THEN 'FAILED' ELSE 'ROLLED_BACK' END,
loaded_rows=0,finished_at_utc=SYSUTCDATETIME() WHERE batch_id=?''',
                  str(exc),report['rows_attempted'],time.perf_counter()-started,batch_id,batch_id)
            if snapshot_id and not reuse:
                write(control, '''UPDATE audit.RawSnapshot SET status='FAILED',loaded_rows=0,
verified_files=0,finished_at_utc=SYSUTCDATETIME() WHERE snapshot_id=? AND status='LOADING' ''', snapshot_id)
            report['active_snapshot'] = active_snapshot(control,dataset_key)
            if snapshot_id and not reuse:
                report['rows_left_after_rollback'] = snapshot_count(control,snapshot_id)
        save(); raise
    finally:
        if data is not None:
            data.close()
        if locked:
            control.cursor().execute("EXEC sys.sp_releaseapplock @Resource=?,@LockOwner='Session';", LOCK)
        control.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive',type=Path,default=DEFAULT_ARCHIVE)
    parser.add_argument('--batch-size',type=int,default=1000)
    parser.add_argument('--check',action='store_true',help='Inspect official raw input without SQL writes')
    args = parser.parse_args()
    source = RawSource(args.archive)
    if args.check:
        _, manifest_sha, version, files = source.inspect()
        print(json.dumps({'status':'VALIDATED','manifest_sha256':manifest_sha,'dataset_version':version,
                          'rows':sum(f.rows for f in files),'files':[asdict(f) for f in files]},indent=2))
    else:
        result = load(source,batch_size=args.batch_size)
        print(json.dumps({k:v for k,v in result.items() if k not in ('files','capacity_samples')},indent=2))


if __name__ == '__main__':
    main()
