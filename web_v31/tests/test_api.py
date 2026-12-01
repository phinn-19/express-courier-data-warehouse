import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
import app as a
from engine import REGISTRY

def test_waiting_and_home(monkeypatch):
 monkeypatch.setattr(a,'get_data',lambda:{'views':{},'mode':'TEST','data_as_of':None})
 c=TestClient(a.app);assert c.get('/').status_code==200
 m=c.get('/api/metadata').json();assert len(m['views'])==9 and not any(x['available'] for x in m['views'])
 assert c.post('/api/query',json={'view':next(iter(REGISTRY)),'metric':'shipment_count'}).status_code==409

def test_query_filter_and_export(monkeypatch):
 name='mart_delivery.v_shipment_cohort_daily';s=REGISTRY[name];cols=list(set(s['grain']+s['base_columns']+list(s['filters'])))
 row={x:0 for x in cols};row.update(order_date_key=20250701,sender_area_key=1,receiver_area_key=2,service_key=3,receiver_city_id='HN',shipment_count=11)
 monkeypatch.setattr(a,'get_data',lambda:{'views':{name:{'columns':cols,'rows':[row]}},'mode':'TEST','data_as_of':'2026-01-01'})
 c=TestClient(a.app);req={'view':name,'metric':'shipment_count','group':'month','date_from':'2025-07-01','date_to_exclusive':'2025-08-01'}
 assert c.post('/api/query',json=req).json()['total']['value']==11
 assert c.post('/api/export',json=req).status_code==200
 assert c.post('/api/query',json={**req,'filters':{'employee_key':'1'}}).status_code==422
