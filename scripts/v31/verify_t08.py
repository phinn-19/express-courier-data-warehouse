"""SQL Server T08 acceptance. Fixture data is tiny and isolated by dataset key."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import shutil
import sys
import time
import uuid

import pyodbc

from environment import ROOT, SERVER, DATABASE, DRIVER, DestinationRefused, connect
from raw_loader import load, write, acquire_lock, active_snapshot, snapshot_count, capacity_state, LOCK
from raw_schema import validate_raw_schema
from raw_source import RawSource, DEFAULT_ARCHIVE, TABLES, DATASET, row_fingerprint


def make_fixture(folder, label, original):
    path = folder / label / 'data/raw'; path.mkdir(parents=True, exist_ok=False)
    manifest = {'dataset': DATASET, 'fixture_label':label, 'files':{}}
    for table, spec in TABLES.items():
        rows = []
        for _, row in original.iter_rows(table):
            rows.append(list(row))
            if len(rows) == 2:
                break
        if table == 'cities':
            rows[0][1] = '  H\u00e0 N\u1ed9i \U0001f4e6\r\n"Quoted", ' + label + '  '
        if table == 'shipments':
            rows[0][list(spec['columns']).index('weight_kg')] = '-2.500'
            rows[0][list(spec['columns']).index('created_at')] = 'NOT_A_TIMESTAMP'
            rows[0][list(spec['columns']).index('service_id')] = 'INVALID_SERVICE'
            rows.append(rows[0].copy())
        with (path/spec['filename']).open('w',encoding='utf-8-sig',newline='') as stream:
            writer=csv.writer(stream,lineterminator='\n');writer.writerow(spec['columns']);writer.writerows(rows)
        payload=(path/spec['filename']).read_bytes()
        manifest['files'][spec['filename']]={'rows':len(rows),'sha256':hashlib.sha256(payload).hexdigest()}
    (path/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    return path


def corrupt_fixture(folder, original, name, mode):
    destination=folder/name/'data/raw';destination.parent.mkdir(parents=True,exist_ok=False)
    shutil.copytree(original,destination)
    manifest=json.loads((destination/'manifest.json').read_text(encoding='utf-8'))
    file=destination/'cities.csv';payload=file.read_bytes()
    if mode=='header':
        payload=payload.replace(b'city_id',b'bad_header',1)
    elif mode=='checksum':
        payload+=b'\n'
    elif mode=='bom':
        payload=payload[3:]
    elif mode=='width':
        rows=list(csv.reader(io.StringIO(payload.decode('utf-8-sig'),newline='')))
        rows[1][1]='X'*257
        stream=io.StringIO(newline='');csv.writer(stream,lineterminator='\n').writerows(rows)
        payload=b'\xef\xbb\xbf'+stream.getvalue().encode('utf-8')
    file.write_bytes(payload)
    if mode!='checksum':manifest['files']['cities.csv']['sha256']=hashlib.sha256(payload).hexdigest()
    (destination/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    return destination


def run_fixtures(output):
    pyodbc.pooling=False
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    report={'status':'RUNNING','checks':[],'loads':[],'output_dir':str(output)}
    def check(name, condition, detail=None):
        report['checks'].append({'name':name,'status':'PASS' if condition else 'FAIL','detail':detail})
        if not condition:report['status']='FAIL'
        (output/'fixture_acceptance.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
        if not condition:raise RuntimeError(name)
    original=RawSource()
    with connect() as connection:
        official_before=active_snapshot(connection)
    report['official_snapshot_before']=official_before
    fixtures=output/'fixtures'
    a=make_fixture(fixtures,'A',original);b=make_fixture(fixtures,'B',original);c=make_fixture(fixtures,'C',original)
    key='T08_TEST_'+uuid.uuid4().hex
    report['dataset_key']=key
    def run(path,**kw):
        r=load(RawSource(path),dataset_key=key,fixture=True,batch_size=2,**kw);report['loads'].append(r)
        return r
    first=run(a);sid=first['snapshot_id']
    with connect() as connection:
        count_a=snapshot_count(connection,sid)
        check('fixture_A_33_rows',count_a==33,count_a)
        check('official_channel_untouched_by_fixture',active_snapshot(connection)==official_before)
        validate_raw_schema(connection)
        check('16_raw_tables_and_16_read_views',connection.cursor().execute(
            "SELECT COUNT(*) FROM sys.tables WHERE schema_id=SCHEMA_ID('raw')").fetchval()==16
            and connection.cursor().execute("SELECT COUNT(*) FROM sys.views WHERE schema_id=SCHEMA_ID('raw')").fetchval()==16)
        check('no_raw_foreign_keys',connection.cursor().execute(
            "SELECT COUNT(*) FROM sys.foreign_keys WHERE schema_id=SCHEMA_ID('raw')").fetchval()==0)
        write(connection,"IF DATABASE_PRINCIPAL_ID(N'v31_raw_reader_probe') IS NULL BEGIN CREATE USER [v31_raw_reader_probe] WITHOUT LOGIN; ALTER ROLE [v31_raw_reader] ADD MEMBER [v31_raw_reader_probe]; END;")
    repeated=run(a)
    check('fixture_idempotent_same_snapshot_no_insert',repeated['snapshot_id']==sid and repeated['rows_inserted']==0 and repeated['status']=='REUSED')
    # A normal consumer has only pinned views, never unfiltered history access.
    reader=connect();reader.cursor().execute("EXECUTE AS USER=N'v31_raw_reader_probe';")
    try:
        check('unpinned_reader_fails_closed',reader.cursor().execute('SELECT COUNT(*) FROM raw.v_current_cities').fetchval()==0)
        pinned=str(reader.cursor().execute('EXEC audit.OpenRawSnapshot ?',key).fetchval()).lower()
        check('reader_pinned_to_A',pinned==sid)
        denied=False
        try:reader.cursor().execute('SELECT COUNT(*) FROM raw.cities').fetchval()
        except pyodbc.Error as exc:denied='229' in str(exc)
        check('reader_cannot_read_unfiltered_history',denied)
        next_version=run(b)
        check('B_has_new_checksum_and_snapshot',next_version['dataset_version']!=first['dataset_version'] and next_version['snapshot_id']!=sid)
        with connect() as connection:check('B_is_active',active_snapshot(connection,key)==next_version['snapshot_id'])
        # Pin remains A across all 16 queries after B is published.
        observed={}
        for table in TABLES:
            row=reader.cursor().execute(f'SELECT COUNT_BIG(*),MIN(CONVERT(VARCHAR(36),_snapshot_id)) FROM raw.v_current_{table}').fetchone()
            observed[table]={'rows':row[0],'snapshot':str(row[1]).lower()}
        check('reader_never_mixes_versions_across_16_queries',all(v['snapshot']==sid for v in observed.values()),observed)
        fresh=connect();fresh.cursor().execute("EXECUTE AS USER=N'v31_raw_reader_probe';")
        try:
            new_pin=str(fresh.cursor().execute('EXEC audit.OpenRawSnapshot ?',key).fetchval()).lower()
            check('new_reader_binds_B',new_pin==next_version['snapshot_id'])
        finally:fresh.cursor().execute('REVERT;');fresh.close()
    finally:reader.cursor().execute('REVERT;');reader.close()
    back=run(a)
    with connect() as connection:
        check('A_B_A_reactivates_original_A',back['snapshot_id']==sid and active_snapshot(connection,key)==sid and back['rows_inserted']==0)
        check('A_rows_not_duplicated',snapshot_count(connection,sid)==count_a)
        history=connection.cursor().execute('SELECT snapshot_id,action FROM audit.RawPublication WHERE dataset_key=? ORDER BY publication_id',key).fetchall()
        check('publication_history_A_A_B_A',[str(r[0]).lower() for r in history]==[sid,sid,next_version['snapshot_id'],sid],[(str(r[0]),r[1]) for r in history])
    for name,mode,marker in [('bad_header','header','HEADER_MISMATCH'),('bad_checksum','checksum','CHECKSUM_MISMATCH'),('no_bom','bom','UTF8_BOM_REQUIRED'),('too_wide','width','VALUE_TOO_LONG_NO_TRUNCATION')]:
        path=corrupt_fixture(fixtures,a,name,mode);failed=False
        try:run(path)
        except Exception as exc:failed=marker in str(exc)
        with connect() as connection:
            state=connection.cursor().execute('SELECT TOP(1) status,error_message FROM audit.RawBatch WHERE dataset_key=? ORDER BY started_at_utc DESC',key).fetchone()
            check(name+'_audited_and_active_A_preserved',failed and state[0]=='FAILED' and marker in state[1] and active_snapshot(connection,key)==sid)
    failed=False
    try:run(c,fail_after_rows=5)
    except Exception as exc:failed='INJECTED_MID_LOAD_FAILURE' in str(exc)
    with connect() as connection:
        state=connection.cursor().execute('SELECT TOP(1) batch_id,snapshot_id,status,rows_inserted,rows_attempted,error_message FROM audit.RawBatch WHERE dataset_key=? ORDER BY started_at_utc DESC',key).fetchone()
        pending=str(state[1]).lower()
        check('mid_load_error_persisted_after_rollback',failed and state[2]=='FAILED' and state[3]==0 and state[4]>=5 and 'INJECTED_MID_LOAD_FAILURE' in state[5])
        check('all_16_tables_rolled_back_and_active_unchanged',snapshot_count(connection,pending)==0 and active_snapshot(connection,key)==sid)
        check('rolled_back_file_audit_survives',connection.cursor().execute("SELECT COUNT(*) FROM audit.RawFile WHERE batch_id=? AND status='ROLLED_BACK'",str(state[0])).fetchval()==16)
    recovered=run(c)
    check('retry_failed_version_reuses_empty_snapshot',recovered['snapshot_id']==pending and recovered['status']=='SUCCESS')
    run(a)
    late=make_fixture(fixtures,'late_change',original)
    class LateChangingSource(RawSource):
        seen=0
        def iter_rows(self,table):
            yield from super().iter_rows(table)
            if table=='return_tasks':
                self.seen+=1
                if self.seen==3:
                    file=self.path/'cities.csv'
                    file.write_bytes(file.read_bytes()+b'\n')
    failed=False
    try:load(LateChangingSource(late),dataset_key=key,fixture=True,batch_size=2)
    except Exception as exc:failed='SOURCE_CHANGED_BEFORE_PUBLICATION' in str(exc)
    with connect() as connection:
        state=connection.cursor().execute('SELECT TOP(1) snapshot_id,status,rows_inserted FROM audit.RawBatch WHERE dataset_key=? ORDER BY started_at_utc DESC',key).fetchone()
        check('late_source_mutation_rolls_back_all_verified_files',failed and state[1]=='FAILED' and state[2]==0 and snapshot_count(connection,str(state[0]))==0 and active_snapshot(connection,key)==sid)
    with connect() as lock1,connect() as lock2:
        acquire_lock(lock1);refused=False
        try:acquire_lock(lock2)
        except RuntimeError as exc:refused='RAW_WRITER_ALREADY_RUNNING' in str(exc)
        finally:lock1.cursor().execute("EXEC sys.sp_releaseapplock @Resource=?,@LockOwner='Session';",LOCK)
        check('second_writer_refused',refused)
    for database in ['ExpressCourierDW','ExpressCourierDW_Demo']:
        connection=pyodbc.connect(f'DRIVER={{{DRIVER}}};SERVER={SERVER};DATABASE={database};Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;',timeout=10,autocommit=True)
        refused=False
        try:write(connection,'CREATE TABLE audit.__T08_should_never_exist (id INT);')
        except DestinationRefused:refused=True
        absent=connection.cursor().execute("SELECT OBJECT_ID(N'audit.__T08_should_never_exist')").fetchval() is None
        check('guard_blocks_'+database,refused and absent);connection.close()
    with connect() as connection:
        check('fixture_final_active_A',active_snapshot(connection,key)==sid and active_snapshot(connection)==official_before)
        check('T09_T11_schemas_still_empty',connection.cursor().execute("SELECT COUNT(*) FROM sys.objects WHERE is_ms_shipped=0 AND schema_id IN(SCHEMA_ID('stg'),SCHEMA_ID('transform'),SCHEMA_ID('dw'),SCHEMA_ID('mart_delivery'),SCHEMA_ID('mart_hub'),SCHEMA_ID('mart_transfer'),SCHEMA_ID('mart_staff'))").fetchval()==0)
        report['capacity']=capacity_state(connection)
    report['status']='PASS'
    (output/'fixture_acceptance.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
    print('FIXTURE_ACCEPTANCE_PASS',len(report['checks']),output,flush=True)
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fixtures',type=Path,required=True)
    args=parser.parse_args();run_fixtures(args.fixtures)


if __name__=='__main__':main()
