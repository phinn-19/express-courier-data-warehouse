"""Cloud transport regression with in-memory connections; no network/database."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pytest
import snapshot_v2 as s

def payload():
    return {'views':{'example.view':{'columns':['id','value'],'rows':[{'id':i,'value':None if i%2 else 'Hà Nội'} for i in range(s.BATCH+1)]}},
            'synced_at':'2026-12-01T00:00:00+07:00','binding':{'snapshot_id':'test'}}

class Reader:
    def __init__(self,parts):self.parts=dict(parts);self.record=None;self.queries=[]
    def execute(self,sql,params=None):
        self.queries.append(sql)
        if 'ANY(%s)' in sql:
            self.record=[(part,self.parts[part]) for part in params[0] if part in self.parts]
        else:
            self.record=('public.ecdw_web_snapshot_v2',) if params is None else (self.parts[params[0]],) if params[0] in self.parts else None
        return self
    def fetchone(self):return self.record
    def fetchall(self):return self.record

def test_chunk_roundtrip_preserves_values_nulls_and_unicode():
    p=payload();parts=list(s.chunks(p))
    assert len(parts)==3 and parts[-1][0]=='@manifest'
    result=s.read_v2(Reader(parts))
    assert [dict(r) for r in result['views']['example.view']['rows']]==p['views']['example.view']['rows']
    assert result['binding']==p['binding']

def test_missing_chunk_is_refused():
    parts=list(s.chunks(payload()));parts.pop(0)
    with pytest.raises(RuntimeError,match='Incomplete cloud snapshot'):s.read_v2(Reader(parts))

def test_wrong_row_count_is_refused():
    parts=dict(s.chunks(payload()));m=s.decode(parts['@manifest']);m['views']['example.view']['row_count']+=1
    parts['@manifest']=s.encode(m)
    with pytest.raises(RuntimeError,match='row count mismatch'):s.read_v2(Reader(parts))

def test_wrong_column_count_is_refused():
    parts=dict(s.chunks(payload()));part=next(k for k in parts if k!='@manifest');rows=s.decode(parts[part]);rows[0].append('extra');parts[part]=s.encode(rows)
    with pytest.raises(RuntimeError,match='column mismatch'):s.read_v2(Reader(parts))

def test_heartbeat_reuses_rows_and_updates_freshness():
    p=payload();previous=s.read_v2(Reader(s.chunks(p)));p['synced_at']='2026-12-01T00:05:00+07:00'
    result=s.read_v2(Reader(s.chunks(p)),previous)
    assert result['views'] is previous['views'] and result['synced_at']==p['synced_at']

def test_failed_insert_exits_transaction_with_exception():
    exits=[]
    class Broken:
        def __enter__(self):return self
        def __exit__(self,typ,*rest):exits.append(typ)
        def execute(self,sql,*args):
            if sql.startswith('INSERT'):raise OSError('simulated failed upload')
    with pytest.raises(OSError,match='simulated failed upload'):s.publish_v2(payload(),Broken)
    assert exits==[OSError]


def test_bulk_reads_constant_query_count_and_heartbeat():
    p=payload();p['views']['example.view']['rows']*=12
    reader=Reader(s.chunks(p));previous=s.read_v2(reader)
    assert len(reader.queries)==3
    assert len(previous['views']['example.view']['rows'])==len(p['views']['example.view']['rows'])
    p['synced_at']='2026-12-01T00:05:00+07:00'
    reader=Reader(s.chunks(p));result=s.read_v2(reader,previous)
    assert len(reader.queries)==2
    assert result['views'] is previous['views']

def test_registered_snapshot_indexes_date_windows_without_reordering():
    from engine import REGISTRY, DateIndexedRows, filtered
    from datetime import date
    name='mart_delivery.v_shipment_cohort_daily'
    dc=REGISTRY[name]['date_key']
    rows=[{dc:20250702,'x':1},{dc:20250630,'x':2},{dc:20250701,'x':3},{dc:20250702,'x':4}]
    p={'views':{name:{'columns':[dc,'x'],'rows':rows}}}
    result=s.read_v2(Reader(s.chunks(p)))['views'][name]['rows']
    assert isinstance(result,DateIndexedRows)
    for a,b in [(date(2025,7,1),date(2025,8,1)),(date(2024,1,1),date(2026,1,1)),(date(2024,1,1),date(2024,2,1))]:
        for filters in ({},{'x':['1','3']},{'x':'4'}):
            assert [dict(r) for r in filtered(result,REGISTRY[name],filters,a,b)]==filtered(rows,REGISTRY[name],filters,a,b)
