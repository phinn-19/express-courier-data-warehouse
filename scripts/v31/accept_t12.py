"""T12 SQL acceptance and report evidence. Read-only, no rebuild or DDL."""
from datetime import datetime, timezone
from pathlib import Path
import json, uuid, traceback
import pyodbc
pyodbc.pooling = False
from run_marts import ROOT, connect, DB, CONTRACT, RECON, scalar, qualified, ident


def rows(c, sql, *params):
    cur=c.cursor().execute(sql,*params)
    names=[x[0] for x in cur.description]
    return [dict(zip(names,r)) for r in cur.fetchall()]


def main():
    out=ROOT/'logs/t12'/(datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);out.mkdir(parents=True)
    e={'task':'T12','status':'RUNNING','checks':{},'analysis':{},'limitations':['T09 dirty-data and full-build regression use previous T09/T10C evidence; not rerun here','Final redesigned web/API and cloud parity belong to T15','Trace samples are illustrative actual Fact rows, not independent raw reprocessing']};c=None
    def check(name,sql):
        n=scalar(c,sql);e['checks'][name]={'violations':n,'status':'PASS' if n==0 else 'FAIL'};print(e['checks'][name]['status'],name,n,flush=True)
    def capture(name,sql,*args):
        e['analysis'][name]=rows(c,sql,*args);print('EVIDENCE',name,len(e['analysis'][name]),flush=True)
    try:
        c=connect()
        if scalar(c,'SELECT DB_NAME()')!=DB:raise RuntimeError('WRONG_DATABASE')
        for resource in (DB+':T09:Transform',DB+':T08:RawWriter'):
            if scalar(c,"DECLARE @r int; EXEC @r=sys.sp_getapplock @Resource=?,@LockMode='Shared',@LockOwner='Session',@LockTimeout=5000; SELECT @r;",resource)<0:raise RuntimeError('LOCK_REFUSED:'+resource)
        check('trusted_fk_48',"SELECT ABS(COUNT(*)-48) FROM sys.foreign_keys WHERE schema_id=SCHEMA_ID('dw') AND is_disabled=0 AND is_not_trusted=0")
        check('pk_18',"SELECT ABS(COUNT(*)-18) FROM sys.key_constraints WHERE schema_id=SCHEMA_ID('dw') AND type='PK'")
        for name,spec in CONTRACT.items():
            q=qualified(name);keys=','.join(map(ident,spec['grain']));null=' OR '.join(ident(k)+' IS NULL' for k in spec['grain']);d=ident(spec['date_key'])
            check('grain:'+name,f'SELECT COUNT_BIG(*) FROM (SELECT {keys} FROM {q} GROUP BY {keys} HAVING COUNT_BIG(*)>1) g')
            check('axis:'+name,f'SELECT COUNT_BIG(*) FROM {q} WHERE {null} OR {d}<20240101 OR {d}>=20260101')
        for label,view,measure,fact,d,where,expr in RECON:
            # Full date-level comparison, not only grand totals.
            check('daily_recon:'+label,f'''WITH a AS (SELECT {ident(CONTRACT[view]['date_key'])} k,SUM(CONVERT(bigint,{ident(measure)})) n FROM {qualified(view)} GROUP BY {ident(CONTRACT[view]['date_key'])}), b AS (SELECT f.{d} k,SUM(CONVERT(bigint,{expr})) n FROM dw.{fact} f JOIN dw.dim_date dt ON dt.date_key=f.{d} AND dt.is_observed_day=1 WHERE {where} GROUP BY f.{d}) SELECT COUNT_BIG(*) FROM a FULL JOIN b ON a.k=b.k WHERE COALESCE(a.n,0)<>COALESCE(b.n,0)''')
        checks={
        'sla_balance': 'SELECT COUNT_BIG(*) FROM mart_delivery.v_shipment_cohort_daily WHERE COALESCE(sla_eligible_count,0)<>COALESCE(on_time_count,0)+COALESCE(late_delivery_count,0)',
        'attempt_balance':'SELECT COUNT_BIG(*) FROM mart_delivery.v_delivery_attempt_cohort_daily WHERE COALESCE(delivery_attempt_count,0)<>COALESCE(success_attempt_count,0)+COALESCE(failed_attempt_count,0)',
        'full_sort_duration':'SELECT COUNT_BIG(*) FROM mart_hub.v_hub_visit_daily WHERE full_sort_visit_count>0 AND (full_sort_dwell_minutes IS NULL OR full_sort_wait_minutes IS NULL OR full_sorting_minutes IS NULL OR full_sort_outbound_wait_minutes IS NULL OR ABS(full_sort_dwell_minutes-full_sort_wait_minutes-full_sorting_minutes-full_sort_outbound_wait_minutes)>full_sort_visit_count*0.0002)',
        'no_sort_not_in_sort':'SELECT COUNT_BIG(*) FROM dw.fact_hub_visit WHERE requires_sorting=0 AND (full_sort_visit_count<>0 OR valid_sort_wait_count<>0 OR valid_sorting_count<>0)',
        'inventory_valid_balance':'SELECT COUNT_BIG(*) FROM mart_hub.v_hub_daily WHERE inventory_valid_day_count=1 AND (opening_inventory_count IS NULL OR closing_inventory_count IS NULL OR closing_inventory_count<0 OR opening_inventory_count+inbound_count-outbound_count<>closing_inventory_count)',
        'inventory_invalid_null':'SELECT COUNT_BIG(*) FROM mart_hub.v_hub_daily WHERE inventory_valid_day_count=0 AND (opening_inventory_count IS NOT NULL OR closing_inventory_count IS NOT NULL)',
        'sort_capacity':'SELECT COUNT_BIG(*) FROM mart_hub.v_hub_daily WHERE valid_capacity_day_count=1 AND sorted_count>sort_capacity_count',
        'transfer_load':'SELECT COUNT_BIG(*) FROM mart_transfer.v_transfer_trip_daily WHERE valid_loaded_parcel_count>valid_parcel_capacity_count',
        'transfer_role_na':"SELECT COUNT_BIG(*) FROM mart_staff.v_staff_capacity_daily WHERE role_code='TRANSFER' AND capacity_coverage_valid_flag<>0",
        'sort_feasible':"SELECT COUNT_BIG(*) FROM mart_staff.v_staff_capacity_daily WHERE feasible_sort_capacity_count IS NOT NULL AND (role_code<>'SORT' OR feasible_sort_capacity_count<>CASE WHEN standard_capacity_count<sort_capacity_count THEN standard_capacity_count ELSE sort_capacity_count END)",
        'workload_balance':'SELECT COUNT_BIG(*) FROM mart_staff.v_workload_daily WHERE workload_balance_valid_flag=1 AND (opening_backlog_count IS NULL OR closing_backlog_count IS NULL OR closing_backlog_count<0 OR opening_backlog_count+new_ready_task_count-completed_task_count<>closing_backlog_count)',
        'workload_invalid_null':'SELECT COUNT_BIG(*) FROM mart_staff.v_workload_daily WHERE workload_balance_valid_flag=0 AND opening_backlog_count IS NOT NULL AND closing_backlog_count IS NOT NULL',
        'shift_overlap':"""WITH s AS (SELECT employee_key,actual_start_at,actual_end_at,MAX(actual_end_at) OVER(PARTITION BY employee_key ORDER BY actual_start_at,employee_shift_key ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) prev_end FROM dw.fact_employee_shift WHERE employee_key>0 AND shift_status='WORKED' AND actual_start_at IS NOT NULL AND actual_end_at>actual_start_at AND available_shift_valid_count=1) SELECT COUNT_BIG(*) FROM s WHERE actual_start_at<prev_end""",
        }
        for n,s in checks.items():check(n,s)
        capture('excluded_shipment_dates',"SELECT f.order_date_key,COUNT_BIG(*) rows,SUM(f.shipment_count) measure_count FROM dw.fact_shipment_lifecycle f JOIN dw.dim_date d ON d.date_key=f.order_date_key WHERE d.is_observed_day<>1 GROUP BY f.order_date_key ORDER BY f.order_date_key")
        capture('excluded_attempt_dates',"SELECT f.order_date_key,COUNT_BIG(*) rows,SUM(f.delivery_attempt_count) measure_count FROM dw.fact_task f JOIN dw.dim_date d ON d.date_key=f.order_date_key WHERE f.task_type='DELIVERY' AND d.is_observed_day<>1 GROUP BY f.order_date_key ORDER BY f.order_date_key")
        capture('inventory_coverage_by_hub',"SELECT h.hub_name,COUNT_BIG(*) days,SUM(f.inventory_valid_day_count) valid_days,MIN(CASE WHEN f.inventory_valid_day_count=0 THEN f.date_key END) first_invalid_date,SUM(CASE WHEN f.unknown_presence_count>0 THEN 1 ELSE 0 END) unknown_presence_days,MAX(f.unknown_presence_count) max_unknown_presence FROM dw.fact_hub_daily f JOIN dw.dim_hub h ON h.hub_key=f.hub_key GROUP BY h.hub_name")
        capture('staff_coverage_by_role',"SELECT role_code,COUNT_BIG(*) grid_rows,SUM(capacity_coverage_valid_flag) valid_rows FROM mart_staff.v_staff_capacity_daily GROUP BY role_code")
        capture('july_delivery_yoy',"""SELECT order_date_key/10000 yr,receiver_city_name,SUM(shipment_count) shipments,SUM(delivered_count) delivered,SUM(on_time_count) on_time,SUM(sla_eligible_count) sla_eligible,100.0*SUM(on_time_count)/NULLIF(SUM(sla_eligible_count),0) on_time_pct,100.0*SUM(retried_shipment_count)/NULLIF(SUM(attempted_shipment_count),0) retry_pct FROM mart_delivery.v_shipment_cohort_daily WHERE order_date_key BETWEEN 20240701 AND 20240731 OR order_date_key BETWEEN 20250701 AND 20250731 GROUP BY order_date_key/10000,receiver_city_name ORDER BY receiver_city_name,yr""")
        capture('july_staff_weekly',"""SELECT date_key/10000 yr,iso_year,iso_week,hub_name,role_code,COUNT_BIG(*) july_days,MIN(full_date) first_day,MAX(full_date) last_day,SUM(new_ready_task_count) new_tasks,SUM(completed_task_count) completed_tasks FROM mart_staff.v_workload_daily WHERE date_key BETWEEN 20240701 AND 20240731 OR date_key BETWEEN 20250701 AND 20250731 GROUP BY date_key/10000,iso_year,iso_week,hub_name,role_code ORDER BY yr,hub_name,role_code,iso_week""")
        capture('july2025_staff_shortage',"""WITH w AS (SELECT hub_key,role_key,MAX(hub_name) hub_name,MAX(role_code) role_code,MAX(CASE WHEN date_key=20250701 THEN opening_backlog_count END)+SUM(new_ready_task_count) demand FROM mart_staff.v_workload_daily WHERE date_key BETWEEN 20250701 AND 20250731 GROUP BY hub_key,role_key HAVING MIN(workload_balance_valid_flag)=1 AND COUNT_BIG(*)=31), c AS (SELECT hub_key,role_key,SUM(available_work_minutes)/60.0 hours,CASE WHEN MIN(capacity_coverage_valid_flag)=1 AND COUNT_BIG(*)=31 AND COUNT(standard_tasks_per_hour)=31 AND MIN(standard_tasks_per_hour)=MAX(standard_tasks_per_hour) THEN MIN(standard_tasks_per_hour) END rate,SUM(feasible_sort_capacity_count) feasible_sort_capacity FROM mart_staff.v_staff_capacity_daily WHERE work_date_key BETWEEN 20250701 AND 20250731 GROUP BY hub_key,role_key), j AS (SELECT w.*,c.hours,c.rate,c.feasible_sort_capacity,w.demand/NULLIF(c.rate,0) required_hours FROM w JOIN c ON w.hub_key=c.hub_key AND w.role_key=c.role_key) SELECT *,CASE WHEN required_hours IS NULL OR hours IS NULL THEN NULL WHEN required_hours>hours THEN required_hours-hours ELSE 0 END shortage_hours,CASE WHEN required_hours IS NULL OR hours IS NULL THEN NULL WHEN required_hours>hours THEN CEILING((required_hours-hours)/8.0) ELSE 0 END additional_shifts_8h FROM j ORDER BY hub_name,role_code""")
        capture('hub_stage_kpi',"SELECT hub_name,SUM(closed_visit_count) closed_visits,SUM(dwell_minutes)/NULLIF(SUM(valid_dwell_visit_count),0) avg_dwell_min,SUM(full_sort_wait_minutes)/NULLIF(SUM(full_sort_visit_count),0) avg_sort_wait_full_min,SUM(full_sorting_minutes)/NULLIF(SUM(full_sort_visit_count),0) avg_sort_full_min,SUM(full_sort_outbound_wait_minutes)/NULLIF(SUM(full_sort_visit_count),0) avg_outbound_full_min FROM mart_hub.v_hub_visit_daily GROUP BY hub_name")
        capture('transfer_kpi',"SELECT from_hub_name,to_hub_name,SUM(transfer_trip_count) trips,SUM(trip_duration_minutes)/NULLIF(SUM(valid_trip_duration_count),0) avg_trip_minutes,100.0*SUM(valid_loaded_parcel_count)/NULLIF(SUM(valid_parcel_capacity_count),0) utilization_pct FROM mart_transfer.v_transfer_trip_daily GROUP BY from_hub_name,to_hub_name")
        # Actual shipment trace samples, distinct cases.
        for label,predicate in [('retry_delivered','retried_shipment_count=1 AND delivered_count=1'),('returned','returned_count=1'),('pending','closed_shipment_count=0')]:
            sample=rows(c,f'SELECT TOP (1) shipment_id,created_at,picked_at,delivered_at,returned_at,closed_at,shipment_status FROM dw.fact_shipment_lifecycle WHERE {predicate} ORDER BY shipment_id')
            e['analysis']['trace_'+label]={'shipment':sample}
            if sample:
                sid=sample[0]['shipment_id'];e['analysis']['trace_'+label]['tasks']=rows(c,'SELECT task_type,source_task_id,requested_at,ready_at_effective,completed_at,task_status,delivery_outcome,attempt_no,trip_id,shift_id FROM dw.fact_task WHERE shipment_id=? ORDER BY requested_at,source_task_id',sid);e['analysis']['trace_'+label]['visits']=rows(c,'SELECT visit_id,hub_key,in_at,sort_start_at,sort_end_at,out_at,state_at_cutoff,dwell_minutes FROM dw.fact_hub_visit WHERE shipment_id=? ORDER BY in_at,visit_id',sid)
        e['status']='PASS_T12_SQL_SCOPE' if all(x['status']=='PASS' for x in e['checks'].values()) else 'FAIL_T12_SQL_SCOPE'
        print(e['status'],flush=True)
        if e['status'].startswith('FAIL'):raise RuntimeError('One or more SQL checks failed; inspect evidence')
    except Exception as ex:
        e['status']='FAIL_T12_SQL_SCOPE';e['error']=repr(ex);raise
    finally:
        if c is not None:c.close()
        p=out/'T12_EVIDENCE.json';p.write_text(json.dumps(e,indent=2,ensure_ascii=False,default=str),encoding='utf-8');print('Evidence:',p,flush=True)
if __name__=='__main__':main()
