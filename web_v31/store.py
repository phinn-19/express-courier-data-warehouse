from __future__ import annotations
import os,json,datetime,decimal,threading,time
from engine import REGISTRY,validate
LOCK='ExpressCourierDW_V3_1:T09:Transform'
DB='ExpressCourierDW_V3_1'
def normalize(v):
    if isinstance(v,decimal.Decimal):return float(v)
    if isinstance(v,(datetime.date,datetime.datetime)):return v.isoformat()
    return v
def source():
    import pyodbc
    pyodbc.pooling=False
    cs=os.environ.get('SQLSERVER_CONNECTION_STRING')
    if not cs:
        drivers=pyodbc.drivers(); driver=next((x for x in ('ODBC Driver 18 for SQL Server','ODBC Driver 17 for SQL Server','SQL Server') if x in drivers),None)
        if not driver:raise RuntimeError('Cần Microsoft ODBC Driver 17 hoặc 18 for SQL Server')
        server=os.environ.get("SQLSERVER_SERVER",r"LAPTOP-FEPL79DG\SQLEXPRESS")
        cs=f'DRIVER={{{driver}}};SERVER={server};DATABASE={DB};Trusted_Connection=yes;TrustServerCertificate=yes;'
    return pyodbc.connect(cs,autocommit=True,timeout=10)
def read_local(names,strict=False):
    c=source(); data={}
    try:
        cur=c.cursor();actual=cur.execute('SELECT DB_NAME()').fetchval()
        if actual!=DB:raise RuntimeError('Wrong database; expected '+DB)
        res=cur.execute("DECLARE @r int; EXEC @r=sys.sp_getapplock @Resource=?,@LockMode='Shared',@LockOwner='Session',@LockTimeout=5000; SELECT @r;",LOCK).fetchval()
        if res<0:raise RuntimeError('DW đang cập nhật hoặc replay; thử lại sau')
        binding=None;cutoff_summary={}
        if cur.execute("SELECT OBJECT_ID(N'audit.FactPublication',N'U')").fetchval() is not None:
            pub=cur.execute("SELECT fact_name,CONVERT(varchar(36),t09_run_id),CONVERT(varchar(36),snapshot_id),dataset_version,processing_version FROM audit.FactPublication").fetchall()
            expected={'fact_task','fact_hub_visit','fact_hub_daily','fact_employee_shift','fact_courier_trip','fact_shipment_lifecycle'}
            bs={tuple(str(v).strip().lower() for v in r[1:]) for r in pub}
            if {r[0] for r in pub}==expected and len(bs)==1:
                binding=dict(zip(('t09_run_id','snapshot_id','dataset_version','processing_version'),next(iter(bs))))
                current=cur.execute("SELECT CONVERT(varchar(36),run_id),CONVERT(varchar(36),snapshot_id),processing_version FROM audit.TransformPublication WHERE channel='T09'").fetchone()
                if current is None or tuple(str(v).strip().lower() for v in current)!=(binding['t09_run_id'],binding['snapshot_id'],binding['processing_version']):raise RuntimeError('Fact publication stale relative to T09')
                rr=cur.execute("SELECT COUNT_BIG(CASE WHEN state_at_cutoff='OPEN' THEN 1 END),COUNT_BIG(CASE WHEN state_at_cutoff='UNKNOWN' THEN 1 END),AVG(CASE WHEN state_at_cutoff='OPEN' THEN elapsed_open_minutes END) FROM dw.fact_hub_visit").fetchone()
                cutoff_summary['hub_visit']=dict(zip(('open_visits','unknown_visits','avg_open_minutes'),map(normalize,rr)))
                rr=cur.execute("SELECT COUNT_BIG(transfer_open_wait_minutes),AVG(transfer_open_wait_minutes) FROM dw.fact_task WHERE task_type='TRANSFER'").fetchone()
                cutoff_summary['transfer']=dict(zip(('open_transfers','avg_open_wait_minutes'),map(normalize,rr)))
        if strict and binding is None:raise RuntimeError('6 Fact publication cùng binding chưa sẵn sàng')
        for name in names:
            if name not in REGISTRY:raise ValueError('View không được đăng ký')
            schema,view=name.split('.')
            if cur.execute('SELECT OBJECT_ID(?,N\'V\')',name).fetchval() is None:
                if strict:raise RuntimeError('Chưa có view '+name)
                continue
            cur.execute(f'SELECT * FROM [{schema}].[{view}]');cols=[x[0] for x in cur.description];numeric_columns=[x[0] for x in cur.description if x[1] in (int,float,decimal.Decimal)];rows=[{k:normalize(v) for k,v in zip(cols,r)} for r in cur]
            # Contract explicitly receiver-role city. Support canonical receiver_city_id only, never guess city.
            # T06 role-aware label alias, never map ambiguous generic city_id.
            if name.startswith('mart_delivery.') and 'receiver_city_id' not in cols and 'receiver_area_city_id' in cols:
                cols.append('receiver_city_id')
                for r in rows:r['receiver_city_id']=r['receiver_area_city_id']
            if name.startswith('mart_delivery.') and 'receiver_city_name' not in cols and 'receiver_area_city_name' in cols:
                cols.append('receiver_city_name')
                for r in rows:r['receiver_city_name']=r['receiver_area_city_name']
            if binding is None:continue
            error=None
            try:validate(name,cols,rows)
            except ValueError as e:
                if strict:raise
                error=str(e)
            data[name]={'columns':cols,'numeric_columns':numeric_columns,'rows':rows,'error':error}
        return {'views':data,'synced_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'data_as_of':'2026-01-01T00:00:00+07:00' if binding else None,'binding':binding,'cutoff_summary':cutoff_summary,'mode':'SQL Server local'}
    finally:c.close()
def pg_url():return os.environ.get('DATABASE_URL','').replace('postgres://','postgresql://',1)
def pg_connect():
    import psycopg
    return psycopg.connect(pg_url(),connect_timeout=15)
def publish(payload):
    from snapshot_v2 import publish_v2
    if set(payload['views'])!=set(REGISTRY):raise ValueError('Không xuất bản một phần: cần đủ 9 view')
    for name,view in payload['views'].items():
        if view.get('error'):raise ValueError('View chưa đúng hợp đồng: '+name)
        validate(name,view['columns'],view['rows'])
    publish_v2(payload, pg_connect)

def read_cloud(previous=None):
    from snapshot_v2 import read_v2
    with pg_connect() as c:
        c.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
        result=read_v2(c, previous)
        if result is not None:return result
        # Backwards-compatible reader; do not delete a previously committed v1 snapshot.
        if not c.execute("SELECT to_regclass('public.ecdw_web_snapshot')").fetchone()[0]:return {'views':{},'mode':'Render PostgreSQL','synced_at':None,'data_as_of':None}
        row=c.execute('SELECT payload FROM public.ecdw_web_snapshot WHERE id=1').fetchone()
        if not row:return {'views':{},'mode':'Render PostgreSQL','synced_at':None,'data_as_of':None}
        return {**row[0],'mode':'Render PostgreSQL'}
_cache=None;_at=0;_lock=threading.Lock()
_refreshing=False;_error=False;_retry_at=0

def _refresh():
    global _cache,_at,_refreshing,_error,_retry_at
    try:
        new=read_cloud(_cache) if os.environ.get('DATABASE_URL') else read_local(REGISTRY)
        with _lock:
            _cache=new;_at=time.monotonic();_error=False
    except Exception:
        with _lock:_error=True
    finally:
        with _lock:
            _refreshing=False;_retry_at=time.monotonic()+30

def get_data():
    global _refreshing
    with _lock:
        now=time.monotonic()
        if not _refreshing and now>=_retry_at and (_cache is None or now-_at>=30):
            _refreshing=True
            threading.Thread(target=_refresh,name='mart-reader',daemon=True).start()
        # Slow SQL view reads never block page navigation, health checks or the last good snapshot.
        p=_cache or {'views':{},'mode':'Render PostgreSQL' if os.environ.get('DATABASE_URL') else 'SQL Server local','synced_at':None,'data_as_of':None}
        return {**p,'connection_error':_error,'loading':_refreshing}
