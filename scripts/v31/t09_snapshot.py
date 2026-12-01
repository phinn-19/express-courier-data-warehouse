"""Immutable run binding and multi-connection source contract tests before staging."""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
from environment import ROOT, connect, write_guard_sql, assert_connection
from raw_source import TABLES, DATASET
from raw_loader import acquire_lock
from t09_support import rows, dump, EVIDENCE

def verified_snapshot(c):
    result = rows(c, '''SELECT s.* FROM audit.RawActiveSnapshot a
JOIN audit.RawSnapshot s ON a.snapshot_id=s.snapshot_id WHERE a.dataset_key=?''', DATASET)
    if len(result)!=1:
        raise RuntimeError('T09_OFFICIAL_SNAPSHOT_REQUIRED')
    s=result[0]; sid=str(s['snapshot_id']).lower()
    if s['status']!='READY' or s['verified_files']!=16 or s['loaded_rows']!=2272919:
        raise RuntimeError('T09_READY_VERIFIED_SNAPSHOT_REQUIRED')
    files=rows(c, '''SELECT file_name,expected_sha256,actual_sha256,expected_rows,verified_rows,status
FROM audit.RawFile WHERE snapshot_id=? AND batch_id=?''',sid,s['load_batch_id'])
    if len(files)!=16 or any(f['status']!='COMMITTED' or f['expected_sha256']!=TABLES[f['file_name'][:-4]]['official_sha256']
      or f['actual_sha256']!=f['expected_sha256'] or f['verified_rows']!=TABLES[f['file_name'][:-4]]['official_rows'] for f in files):
        raise RuntimeError('T09_VERIFIED_FILE_CONTRACT_REFUSED')
    return sid, s['dataset_version']

def read_all(sid):
    with connect() as c:
        return {t:rows(c,f'''SELECT COUNT_BIG(*) n,COUNT(DISTINCT _snapshot_id) versions,
MIN(CONVERT(VARCHAR(36),_snapshot_id)) snapshot_id FROM raw.[{t}] WHERE _snapshot_id=?''',sid)[0] for t in TABLES}

def snapshot_tests():
    EVIDENCE.mkdir(exist_ok=True)
    with connect() as writer:
        acquire_lock(writer)
        sid,version=verified_snapshot(writer)
        # No SESSION_CONTEXT on any of the four physical connections.
        with ThreadPoolExecutor(max_workers=4) as pool:
            before=list(pool.map(read_all,[sid]*4))
        fixture=writer.cursor().execute("SELECT TOP(1) snapshot_id FROM audit.RawSnapshot WHERE dataset_key LIKE 'T08_TEST_%' AND status='READY'").fetchval()
        assert fixture
        writer.autocommit=False
        try:
            writer.cursor().execute(write_guard_sql()+'''UPDATE audit.RawActiveSnapshot SET snapshot_id=? WHERE dataset_key=?''',fixture,DATASET)
            changed=str(writer.cursor().execute('SELECT snapshot_id FROM audit.RawActiveSnapshot WHERE dataset_key=?',DATASET).fetchval()).lower()
            assert changed==str(fixture).lower()
            # The pointer update remains uncommitted and is ALWAYS rolled back. Readers
            # neither query nor lock that pointer; they read the immutable run UUID.
            with ThreadPoolExecutor(max_workers=4) as pool:
                during=list(pool.map(read_all,[sid]*4))
        finally:
            writer.rollback();writer.autocommit=True
        after=verified_snapshot(writer)
        for result in before+during:
            assert all(r['n']==TABLES[t]['official_rows'] and r['versions']==1 and r['snapshot_id'].lower()==sid for t,r in result.items())
        assert before==during and after==(sid,version)
        physical=sum(int(writer.cursor().execute(f'SELECT COUNT_BIG(*) FROM raw.[{t}] WHERE _snapshot_id<>?',sid).fetchval()) for t in TABLES)
        assert physical==297
    report={'status':'PASS','snapshot_id':sid,'dataset_version':version,'connections_per_phase':4,
      'before':before,'during_pointer_switch':during,'fixture_rows_excluded':physical,
      'pointer_switch':'actual UPDATE in guarded transaction; rolled back; concurrent readers do not access pointer',
      'all_16_sources_nonzero_without_session_context':True,'active_restored':True}
    dump(EVIDENCE/'snapshot_contract.json',report)
    print('PASS snapshot contract: 4 connections x 16 sources x 2 phases; 297 fixture rows excluded')
    return report

if __name__=='__main__':
    snapshot_tests()
