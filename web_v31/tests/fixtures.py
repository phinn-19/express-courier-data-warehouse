"""Independent synthetic fixtures. Never imported by the production app/store/sync."""
from datetime import date, timedelta, datetime, timezone
from engine import REGISTRY, key, validate

def payload(count=9):
    result={}
    hubs=[(11,'Kho thử nghiệm A','HN','Hà Nội'),(12,'Kho thử nghiệm B','HN','Hà Nội'),(21,'Kho thử nghiệm C','HCM','TP.HCM'),(22,'Kho thử nghiệm D','HCM','TP.HCM')]
    roles=[(1,'PICKUP'),(2,'SORT'),(3,'DELIVERY'),(4,'TRANSFER')]
    for name,s in list(REGISTRY.items())[:count]:
        rows=[]
        for year in (2024,2025):
            for offset in range(31):
                dt=date(year,7,1)+timedelta(days=offset)
                for hub,hubname,city,cityname in hubs:
                    variants=roles if name.startswith('mart_staff.') else [(1,'')]
                    for role,code in variants:
                        cols=set(s['grain']+s['base_columns']+list(s['filters'])+list(s['groups']))-{'area_pair','hub_pair'}
                        r={c:0 for c in cols}
                        r.update({s['date_key']:key(dt),'hub_key':hub,'hub_name':hubname,'city_id':city,'city_name':cityname,
                            'receiver_city_id':city,'receiver_city_name':cityname,'sender_area_key':hub,'receiver_area_key':hub+100,
                            'sender_area_name':'Vùng gửi '+str(hub),'receiver_area_name':'Vùng nhận '+str(hub),
                            'service_key':1 if hub%2 else 2,'service_name':'Tiêu chuẩn' if hub%2 else 'Nhanh',
                            'from_hub_key':hub,'to_hub_key':hub+1 if hub%2 else hub-1,
                            'from_hub_name':hubname,'to_hub_name':next(h[1] for h in hubs if h[0]==(hub+1 if hub%2 else hub-1)),
                            'role_key':role,'role_code':code,'visit_type_key':1,'visit_type_code':'INITIAL',
                            'task_state_key':1,'failure_reason':'Không liên hệ được','transfer_direction':'FORWARD'})
                        n=(60+offset*2+hub%10)*(1.2 if year==2025 else 1)
                        for c in s['base_columns']:
                            if c.endswith(('_flag','_day_count')):r[c]=1
                        if 'shipment_cohort' in name:
                            r.update(shipment_count=n,delivered_count=n*.9,returned_count=n*.04,closed_shipment_count=n*.94,sla_eligible_count=n*.85,
                                on_time_count=n*.8,late_delivery_count=n*.05,attempted_shipment_count=n*.95,retried_shipment_count=n*.08,
                                delivery_lead_time_minutes=n*.9*420,delivery_lead_time_valid_count=n*.9,total_dwell_minutes=n*.8*140,total_dwell_valid_shipment_count=n*.8)
                        elif 'attempt_cohort' in name:r.update(delivery_request_count=n,delivery_attempt_count=n,success_attempt_count=n*.9,failed_attempt_count=n*.1)
                        elif 'hub_visit' in name:r.update(closed_visit_count=n,dwell_minutes=n*140,valid_dwell_visit_count=n,sort_wait_minutes=n*50,valid_sort_wait_count=n,sorting_minutes=n*15,valid_sorting_count=n,outbound_wait_minutes=n*75,valid_outbound_wait_count=n,full_sort_visit_count=n,full_sort_dwell_minutes=n*140,full_sort_wait_minutes=n*50,full_sorting_minutes=n*15,full_sort_outbound_wait_minutes=n*75)
                        elif name.endswith('v_hub_daily'):r.update(sort_capacity_count=200,sorted_count=n,sort_requested_count=n+10,inbound_count=n+20,outbound_count=n,opening_inventory_count=40+offset*20,closing_inventory_count=60+offset*20,unsorted_eod_count=20,sorted_waiting_outbound_count=30,unsorted_opening_count=15,sort_ready_opening_count=15,sort_ready_new_count=n+10,capacity_reached_flag=0)
                        elif 'transfer_flow' in name:r.update(transfer_count=n,transfer_minutes=n*55,valid_transfer_duration_count=n)
                        elif 'transfer_wait' in name:r.update(departed_transfer_count=n,transfer_wait_minutes=n*(40+hub%10*4+offset),valid_wait_count=n)
                        elif 'transfer_trip' in name:r.update(transfer_trip_count=4,loaded_known_trip_count=4,loaded_known_parcel_count=n,valid_load_trip_count=4,valid_loaded_parcel_count=n,valid_parcel_capacity_count=200)
                        elif 'workload' in name:r.update(new_ready_task_count=n,completed_task_count=n-1,opening_backlog_count=20+offset,closing_backlog_count=21+offset)
                        elif 'staff_capacity' in name:
                            rate=10 if code=='SORT' else None if code=='TRANSFER' else 5
                            r.update(shift_count=2,worked_shift_count=1,absent_shift_count=1,available_work_minutes=480,available_shift_valid_count=2,
                                standard_tasks_per_hour=rate,standard_capacity_count=8*rate if rate else None,feasible_sort_capacity_count=min(8*rate,200) if code=='SORT' else None,sort_capacity_count=200 if code=='SORT' else None,
                                productivity_task_count=n,productivity_available_minutes=480,activity_productive_minutes=300,activity_available_minutes=480)
                        rows.append(r)
        cols=sorted(set().union(*(r.keys() for r in rows)))
        validate(name,cols,rows)
        result[name]={'columns':cols,'numeric_columns':[c for c in cols if isinstance(rows[0].get(c),(int,float))],'rows':rows}
    return {'views':result,'mode':'TEST FIXTURE — dữ liệu minh họa kiểm thử','synced_at':datetime.now(timezone.utc).isoformat(),'data_as_of':'2026-01-01T00:00:00+07:00'}
