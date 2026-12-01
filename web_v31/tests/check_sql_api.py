"""Compare BI results with independent SELECT aggregates; no database mutations."""
import sys,json,time,urllib.request
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from store import source
url=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8014'
def query(view,metric):
    body={'view':view,'metric':metric,'group':'month','date_from':'2025-07-01','date_to_exclusive':'2025-08-01','filters':{}}
    req=urllib.request.Request(url+'/api/query',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=180) as r:return json.load(r)['total']['value']
checks=[]
with source() as conn:
    cur=conn.cursor();assert cur.execute('SELECT DB_NAME()').fetchval()=='ExpressCourierDW_V3_1'
    lock=cur.execute("DECLARE @r int; EXEC @r=sys.sp_getapplock @Resource=?,@LockMode='Shared',@LockOwner='Session',@LockTimeout=5000; SELECT @r;",'ExpressCourierDW_V3_1:T09:Transform').fetchval();assert lock>=0
    tests=[('mart_delivery.v_shipment_cohort_daily','shipment_count',"SELECT SUM(CAST(shipment_count AS bigint)) FROM mart_delivery.v_shipment_cohort_daily WHERE order_date_key>=20250701 AND order_date_key<20250801"),
           ('mart_delivery.v_shipment_cohort_daily','on_time_rate',"SELECT 100.0*SUM(CAST(on_time_count AS float))/NULLIF(SUM(CAST(sla_eligible_count AS float)),0) FROM mart_delivery.v_shipment_cohort_daily WHERE order_date_key>=20250701 AND order_date_key<20250801 AND sla_eligible_count>0 AND on_time_count IS NOT NULL"),
           ('mart_hub.v_hub_daily','closing_inventory',"SELECT CASE WHEN MIN(inventory_valid_day_count)=1 THEN SUM(CAST(closing_inventory_count AS bigint)) END FROM mart_hub.v_hub_daily WHERE date_key=20250731"),
           ('mart_transfer.v_transfer_trip_daily','fill_rate',"SELECT 100.0*SUM(CAST(valid_loaded_parcel_count AS float))/NULLIF(SUM(CAST(valid_parcel_capacity_count AS float)),0) FROM mart_transfer.v_transfer_trip_daily WHERE trip_start_date_key>=20250701 AND trip_start_date_key<20250801 AND valid_parcel_capacity_count>0 AND valid_loaded_parcel_count IS NOT NULL"),
           ('mart_staff.v_staff_capacity_daily','productivity',"SELECT 60.0*SUM(CAST(productivity_task_count AS float))/NULLIF(SUM(CAST(productivity_available_minutes AS float)),0) FROM mart_staff.v_staff_capacity_daily WHERE work_date_key>=20250701 AND work_date_key<20250801 AND productivity_available_minutes>0 AND productivity_task_count IS NOT NULL")]
    for view,metric,sql in tests:
        expected=cur.execute(sql).fetchval();expected=float(expected) if expected is not None else None
        actual=query(view,metric);passed=(expected is None and actual is None) or (expected is not None and actual is not None and abs(expected-actual)<1e-6)
        checks.append({'view':view,'metric':metric,'sql':expected,'api':actual,'passed':passed})
result={'period':['2025-07-01','2025-08-01'],'checks':checks,'passed':sum(c['passed'] for c in checks),'total':len(checks),'writes':0}
Path(__file__).resolve().parents[1].joinpath('.qa/sql-api.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False));assert all(c['passed'] for c in checks)
