from datetime import date, timedelta
from copy import deepcopy
import pytest
from fastapi.testclient import TestClient
import app as application
import store
from engine import REGISTRY, cube, what_if, metric_metadata, key
from tests.fixtures import payload

@pytest.fixture
def client(monkeypatch):
    data=payload()
    monkeypatch.setattr(application,'get_data',lambda:data)
    return TestClient(application.app),data

def request(**kw):
    return dict(view='mart_delivery.v_shipment_cohort_daily',metric='shipment_count',group='day',date_from='2025-07-01',date_to_exclusive='2025-08-01',**kw)

@pytest.mark.parametrize('count',[0,4,9])
def test_readiness(client,count):
    c,p=client;p['views']=dict(list(p['views'].items())[:count])
    m=c.get('/api/metadata').json()
    assert sum(v['available'] for v in m['views'])==count
    assert c.get('/api/health').json()['available']==count
    assert c.get('/').status_code==200

def test_detect_new_view_and_measure(client):
    c,p=client;name=next(iter(REGISTRY));view=p['views'].pop(name)
    assert not next(v for v in c.get('/api/metadata').json()['views'] if v['name']==name)['available']
    p['views'][name]=view
    assert next(v for v in c.get('/api/metadata').json()['views'] if v['name']==name)['available']
    REGISTRY[name]['metrics']['registered_test']={'label':'Registered test','numerator':'shipment_count','unit':'đơn','kind':'sum','factor':1}
    try:
        assert 'registered_test' in next(v for v in c.get('/api/metadata').json()['views'] if v['name']==name)['metrics']
        assert c.post('/api/cube',json={'view':name,'metrics':['registered_test'],'groups':['month']}).status_code==200
    finally:REGISTRY[name]['metrics'].pop('registered_test')

def test_schema_missing_column(client):
    c,p=client;name=next(iter(REGISTRY));p['views'][name]['columns'].remove('shipment_count')
    assert not c.get('/api/metadata').json()['views'][0]['available']
    assert c.post('/api/query',json=request()).status_code==409
    assert c.get('/api/options',params={'view':name}).status_code==409

def test_offline_does_not_break_metadata(monkeypatch):
    def fail():raise RuntimeError('secret credential must never be returned')
    monkeypatch.setattr(application,'get_data',fail);c=TestClient(application.app)
    assert c.get('/api/metadata').json()['connection_error']
    assert c.get('/api/health').json()['status']=='degraded'
    assert 'secret credential' not in c.get('/api/metadata').text

def test_stale_snapshot(client):
    c,p=client;p['synced_at']='2024-01-01T00:00:00+00:00'
    assert c.get('/api/metadata').json()['stale']
    p['connection_error']=True
    assert c.get('/api/health').json()['status']=='degraded'

def test_keep_last_good_cache(monkeypatch):
    def fail(*args):raise RuntimeError('offline')
    monkeypatch.setattr(store,'_cache',{'views':{'kept':1},'synced_at':'2025-01-01'})
    monkeypatch.setattr(store,'_at',0);monkeypatch.setattr(store,'_refreshing',False)
    monkeypatch.setattr(store,'_retry_at',0);monkeypatch.setattr(store,'_error',False)
    monkeypatch.delenv('DATABASE_URL',raising=False);monkeypatch.setattr(store,'read_local',fail)
    assert store.get_data()['views']=={'kept':1}
    import time
    for _ in range(100):
        if not store._refreshing:break
        time.sleep(.01)
    assert store.get_data()['connection_error'] and store.get_data()['views']=={'kept':1}

@pytest.mark.parametrize('body',[
 {'view':'dbo.secret; DROP TABLE x--'}, {'metric':'shipment_count; DROP TABLE x'},
 {'group':'arbitrary_column'}, {'filters':{'employee_key':'1'}},
 {'filters':{'receiver_city_id':'does-not-exist'}},
 {'date_from':'2023-01-01'},{'date_to_exclusive':'2025-06-01'}])
def test_allowlist(client,body):
    c,_=client;assert c.post('/api/query',json={**request(),**body}).status_code in (404,422)

def test_multi_filter_and_yoy(client):
    c,_=client;r=c.post('/api/query',json=request(filters={'receiver_city_id':['HN','HCM']})).json()
    assert r['comparison']['growth_pct']==pytest.approx(20)
    single=c.post('/api/query',json=request(filters={'receiver_city_id':'HN'})).json()
    assert r['total']['value']>single['total']['value']

def test_batch_partial_and_metadata(client):
    c,p=client;queries={'good':request(),'bad':{**request(),'view':'not.allowed'}}
    r=c.post('/api/batch',json={'queries':queries}).json()['results']
    assert r['good']['ok'] and not r['bad']['ok']
    assert c.post('/api/batch',json={'queries':{str(i):request() for i in range(81)}}).status_code==422
    metric=r['good']['metric'];assert metric['formula']=='1 × SUM(shipment_count)' and metric['additivity']=='additive'

def test_cube_recomputes_ratios(client):
    c,_=client;name='mart_delivery.v_shipment_cohort_daily'
    body={'view':name,'metrics':['shipment_count','on_time_rate'],'groups':['month','receiver_city_id'],'date_from':'2025-07-01','date_to_exclusive':'2025-08-01'}
    x=c.post('/api/cube',json=body);assert x.status_code==200;x=x.json()
    assert len(x['cells'])==2
    assert sum(cell['values']['shipment_count']['value'] for cell in x['cells'])==pytest.approx(x['totals']['shipment_count']['value'])
    for cell in x['cells']:
        v=cell['values']['on_time_rate'];assert v['value']==pytest.approx(v['numerator']/v['denominator']*100)
    assert c.post('/api/cube',json={**body,'metrics':['fill_rate']}).status_code==422
    assert c.post('/api/cube',json={**body,'groups':['year','month']}).status_code==422
    assert c.post('/api/cube',json={**body,'metrics':['service_share']}).status_code==422

def test_cube_week_partial_not_peak(client):
    c,_=client;x=c.post('/api/cube',json={'view':'mart_staff.v_workload_daily','metrics':['new_ready_task_count'],'groups':['week'],'date_from':'2025-07-01','date_to_exclusive':'2025-08-01'}).json()
    assert x['cells'][0]['values']['new_ready_task_count']['value'] is None
    assert any(cell['values']['new_ready_task_count']['value'] is not None for cell in x['cells'])

def test_stock_boundary_cube_and_null(client):
    c,p=client;body={'view':'mart_hub.v_hub_daily','metrics':['closing_inventory'],'groups':['month'],'date_from':'2025-07-01','date_to_exclusive':'2025-08-01'}
    x=c.post('/api/cube',json=body).json()
    assert x['totals']['closing_inventory']['value']==4*(60+30*20)
    row=p['views'][body['view']]['rows'][-1];row['inventory_valid_day_count']=0
    assert c.post('/api/cube',json=body).json()['totals']['closing_inventory']['value'] is None

def test_csv_unicode_formula_safety(client):
    c,p=client;name=next(iter(REGISTRY))
    for row in p['views'][name]['rows']:row['receiver_city_name']='=HYPERLINK("unsafe")'
    x=c.post('/api/export',json={**request(),'group':'receiver_city_id'})
    assert x.status_code==200 and "'=HYPERLINK" in x.text and x.content.startswith(b'\xef\xbb\xbf')
    x=c.post('/api/cube/export',json={'view':name,'metrics':['shipment_count','on_time_rate'],'groups':['month','receiver_city_id']})
    assert x.status_code==200 and 'on_time_rate__reason' in x.text

def test_staff_whatif_monotonic_and_hard_limit(client):
    c,_=client;body={'date_from':'2025-07-01','date_to_exclusive':'2025-08-01','filters':{'hub_key':'11','role_key':'2'},'additional_shifts':0,'hours_per_shift':8}
    x=c.post('/api/what-if',json=body);assert x.status_code==200;x=x.json()
    y=c.post('/api/what-if',json={**body,'additional_shifts':1000}).json()
    assert y['projected_capacity']>x['projected_capacity']
    assert y['remaining_demand']<=x['remaining_demand']
    assert y['feasible_capacity']==31*200
    assert y['projected_capacity']>y['feasible_capacity']
    assert c.post('/api/what-if',json={**body,'filters':{'hub_key':'11','role_key':'4'}}).status_code==422
    for bad in ({'additional_shifts':-1},{'additional_shifts':1.5},{'hours_per_shift':0},{'filters':{}}):
        assert c.post('/api/what-if',json={**body,**bad}).status_code==422

def test_whatif_refuses_incomplete_scaffold(client):
    c,p=client;name='mart_staff.v_staff_capacity_daily'
    p['views'][name]['rows']=[r for r in p['views'][name]['rows'] if not(r['work_date_key']==20250731 and r['hub_key']==11 and r['role_key']==1)]
    body={'date_from':'2025-07-01','date_to_exclusive':'2025-08-01','filters':{'hub_key':'11','role_key':'1'}}
    assert c.post('/api/what-if',json=body).status_code==422
import threading,time

def reset_cache(monkeypatch):
    for name,value in [('_cache',None),('_at',0),('_refreshing',False),('_error',False),('_retry_at',0)]:monkeypatch.setattr(store,name,value)
    monkeypatch.delenv('DATABASE_URL',raising=False)

def test_source_refresh_is_nonblocking_and_discovers_views(monkeypatch):
    reset_cache(monkeypatch);release=threading.Event();finished=threading.Event()
    def slow(*args):
        release.wait(2);finished.set();return {'views':{'newly-created-view':{'rows':[]}},'mode':'TEST'}
    monkeypatch.setattr(store,'read_local',slow)
    start=time.perf_counter();first=store.get_data()
    assert time.perf_counter()-start<.25 and first['views']=={} and first['loading']
    release.set();assert finished.wait(2)
    for _ in range(100):
        if not store._refreshing:break
        time.sleep(.01)
    assert 'newly-created-view' in store.get_data()['views']

def test_cloud_source_selected_and_last_snapshot_survives(monkeypatch):
    reset_cache(monkeypatch);monkeypatch.setenv('DATABASE_URL','postgresql://test-not-a-real-secret')
    monkeypatch.setattr(store,'read_cloud',lambda previous=None:{'views':{'cloud-snapshot':{}},'mode':'Render PostgreSQL'})
    store.get_data()
    for _ in range(100):
        if not store._refreshing:break
        time.sleep(.01)
    assert store.get_data()['mode']=='Render PostgreSQL'
    monkeypatch.setattr(store,'_retry_at',0);monkeypatch.setattr(store,'_at',0)
    def offline(previous=None):raise OSError('offline')
    monkeypatch.setattr(store,'read_cloud',offline);store.get_data()
    for _ in range(100):
        if not store._refreshing:break
        time.sleep(.01)
    assert store.get_data()['connection_error'] and 'cloud-snapshot' in store.get_data()['views']

def test_publish_atomic_parameters_and_rejects_partial(monkeypatch):
    calls=[]
    class Connection:
        def __enter__(self):return self
        def __exit__(self,*args):calls.append(('transaction_exit',args[0] is None))
        def execute(self,*args):calls.append(args)
    monkeypatch.setattr(store,'pg_connect',Connection)
    p=payload();store.publish(p)
    from snapshot_v2 import chunks, decode
    expected=list(chunks(p))
    assert calls[-1]==('transaction_exit',True)
    assert 'pg_advisory_xact_lock' in calls[1][0]
    assert calls[2][0].startswith('DELETE FROM public.ecdw_web_snapshot_v2')
    inserts=calls[3:-1]
    assert len(inserts)==len(expected)
    for call,(part,blob) in zip(inserts,expected):
        assert call[0].startswith('INSERT INTO public.ecdw_web_snapshot_v2')
        assert 'VALUES(%s,%s)' in call[0] and call[1]==(part,blob)
        assert isinstance(blob,bytes)
    manifest=decode(inserts[-1][1][1])
    assert inserts[-1][1][0]=='@manifest' and set(manifest['views'])==set(p['views'])
    calls_before_rejection=len(calls)
    p['views'].pop(next(iter(p['views'])))
    with pytest.raises(ValueError):store.publish(p)
    assert len(calls)==calls_before_rejection

def test_publish_refuses_bad_grain(monkeypatch):
    p=payload();name=next(iter(p['views']));p['views'][name]['rows'].append(p['views'][name]['rows'][0])
    with pytest.raises(ValueError):store.publish(p)
