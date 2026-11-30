from datetime import date,timedelta
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import REGISTRY, evaluate, analyze, staffing, key, describe
A=date(2025,7,1);B=date(2025,7,3)
def test_ratio_weighted_and_null():
 s=REGISTRY['mart_delivery.v_shipment_cohort_daily'];m=s['metrics']['late_rate'];r=evaluate([{'late_delivery_count':10,'sla_eligible_count':20},{'late_delivery_count':1,'sla_eligible_count':100}],s,m,A,B);assert abs(r['value']-100*11/120)<1e-9
 assert evaluate([{'late_delivery_count':0,'sla_eligible_count':0}],s,m,A,B)['value'] is None
def test_stock_not_summed_across_days():
 s=REGISTRY['mart_hub.v_hub_daily'];rows=[{'date_key':key(d),'hub_key':h,'closing_inventory_count':n,'inventory_valid_day_count':1} for d,h,n in [(A,1,100),(A,2,50),(A+timedelta(days=1),1,20),(A+timedelta(days=1),2,90)]]
 assert evaluate(rows,s,s['metrics']['closing_inventory'],A,B)['value']==110
 assert evaluate(rows,s,s['metrics']['max_inventory'],A,B)['value']==150
 assert evaluate(rows,s,s['metrics']['avg_inventory'],A,B)['value']==130
 assert evaluate(rows[:-1],s,s['metrics']['closing_inventory'],A,B)['value'] is None
 rows[0]['inventory_valid_day_count']=0;assert evaluate(rows,s,s['metrics']['closing_inventory'],A,B)['value'] is None
def test_workload_opening_once():
 s=REGISTRY['mart_staff.v_workload_daily'];rows=[{'date_key':key(A+timedelta(days=i)),'hub_key':1,'role_key':1,'opening_backlog_count':200+i*500,'new_ready_task_count':n,'completed_task_count':800,'workload_balance_valid_flag':1} for i,n in enumerate([1000,1200])]
 assert evaluate(rows,s,s['metrics']['demand'],A,B)['value']==2400
 assert evaluate(rows,s,s['metrics']['new_ready_task_count'],A,B)['value']==2200
def test_service_share_ignores_service_filter_for_denominator():
 s=REGISTRY['mart_delivery.v_shipment_cohort_daily'];rs=[{'order_date_key':key(A),'service_key':i,'shipment_count':n} for i,n in [(1,30),(2,70)]]
 x=analyze(rs,s,'service_share','service_key',{'service_key':'1'},A,B);assert x['series'][0]['value']==30

def test_staffing_non_offset_and_transfer_null():
 w=[];c=[]
 for h,role,rate,n,mins in [(1,'PICKUP',5,100,600),(2,'PICKUP',5,10,600),(1,'TRANSFER',None,100,600)]:
  rk=1 if role=='PICKUP' else 2
  for i in range(2):
   k=key(A+timedelta(days=i));w.append(dict(date_key=k,hub_key=h,role_key=rk,role_code=role,opening_backlog_count=0,new_ready_task_count=n,workload_balance_valid_flag=1));c.append(dict(work_date_key=k,hub_key=h,role_key=rk,role_code=role,standard_tasks_per_hour=rate,available_work_minutes=mins,capacity_coverage_valid_flag=1,available_shift_valid_count=1,shift_count=1))
 x=staffing(w,c,{},A,B);assert [r['shortage_hours'] for r in x]==[20,None,0];assert x[0]['additional_shifts']==3

def test_iso_week_comparison():
 s=REGISTRY['mart_staff.v_workload_daily'];rows=[]
 for y,n in [(2024,100),(2025,120)]:
  lo=date.fromisocalendar(y,29,1)
  for i in range(7):rows.append(dict(date_key=key(lo+timedelta(days=i)),hub_key=1,role_key=1,new_ready_task_count=n))
 lo=date.fromisocalendar(2025,29,1);x=analyze(rows,s,'new_ready_task_count','week',{},lo,lo+timedelta(days=7));assert x['series'][0]['previous_iso_week']==700;assert x['series'][0]['weekly_growth_pct']==20

def test_discovery_does_not_auto_sum_unknown():
 s=describe('mart_delivery.v_shipment_cohort_daily',['order_date_key','shipment_count','new_numeric_measure']);assert 'shipment_count' in s['metrics'];assert 'new_numeric_measure' in s['unregistered_columns'];assert 'new_numeric_measure' not in s['metrics']
