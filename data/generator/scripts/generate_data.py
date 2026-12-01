"""Nguồn giao dịch giả lập. Python 3.10+, thư viện chuẩn. Không sinh Fact/KPI."""
import argparse,csv,hashlib,heapq,json,math,random
from pathlib import Path
from collections import defaultdict
from datetime import datetime,timedelta
ROOT=Path(__file__).resolve().parents[1]
START=datetime(2024,1,1); END=datetime(2026,1,1); DAYS=(END-START).days
SCHEMA={
'cities':'city_id,city_name',
'hubs':'hub_id,hub_name,city_id',
'areas':'area_id,area_name,city_id,hub_id',
'services':'service_id,service_name,sla_hours,pickup_target_hours',
'employees':'employee_id,hub_id,role,contract_type,hire_date',
'employee_shifts':'shift_id,employee_id,hub_id,role,work_date,shift_status,planned_start_at,planned_end_at,actual_start_at,actual_end_at,standard_tasks_per_hour',
'hub_daily_capacity':'hub_id,work_date,max_sort_parcels',
'shipments':'shipment_id,created_at,sender_area_id,receiver_area_id,sender_stop_code,receiver_stop_code,origin_hub_id,destination_hub_id,service_id,promised_delivery_at,weight_kg,shipping_fee_vnd,cod_amount_vnd',
'courier_trips':'trip_id,trip_type,base_hub_id,employee_id,shift_id,area_id,destination_hub_id,parcel_limit,start_at,end_at',
'trip_stops':'stop_id,trip_id,stop_sequence,location_type,area_id,stop_code,hub_id,arrived_at,departed_at',
'pickup_tasks':'pickup_task_id,shipment_id,hub_id,requested_at,trip_id,stop_id,service_start_at,picked_at,task_status',
'hub_events':'event_id,shipment_id,visit_id,hub_id,event_type,event_at,visit_type,sort_task_id',
'sort_tasks':'sort_task_id,shipment_id,visit_id,hub_id,requested_at,employee_id,shift_id,start_at,end_at,task_status',
'transfer_tasks':'transfer_task_id,shipment_id,from_visit_id,to_visit_id,from_hub_id,to_hub_id,direction,requested_at,ready_at,trip_id,stop_id,departed_at,arrived_at,task_status',
'delivery_tasks':'delivery_task_id,shipment_id,visit_id,hub_id,attempt_no,requested_at,ready_at,trip_id,stop_id,service_start_at,outcome_at,task_status,outcome,failure_reason,cod_collected_vnd',
'return_tasks':'return_task_id,shipment_id,visit_id,hub_id,requested_at,ready_at,trip_id,stop_id,service_start_at,returned_at,task_status,return_reason',
}
TIME_FIELDS={k for header in SCHEMA.values() for k in header.split(',') if k.endswith('_at')}
def stamp(m): return (START+timedelta(minutes=m)).isoformat(sep=' ',timespec='seconds') if m is not None else ''
def date(d): return (START+timedelta(days=d)).date().isoformat()
def generate(out,seed):
    rng=random.Random(seed); out.mkdir(parents=True,exist_ok=True); files={}; writers={}; counts=defaultdict(int)
    for name,header in SCHEMA.items():
        f=(out/f'{name}.csv').open('w',encoding='utf-8-sig',newline=''); files[name]=f; writers[name]=csv.writer(f,lineterminator='\n'); writers[name].writerow(header.split(','))
    def emit(name,*row):
        fields=SCHEMA[name].split(','); assert len(row)==len(fields),(name,row)
        writers[name].writerow([stamp(v) if k in TIME_FIELDS else ('' if v is None else v) for k,v in zip(fields,row)]); counts[name]+=1
    seq=defaultdict(int)
    def new(p): seq[p]+=1; return f'{p}{seq[p]:08d}'
    hubs=[('HN01','Cầu Giấy','HN',48,85,['Cầu Giấy','Nam Từ Liêm','Bắc Từ Liêm']),('HN02','Hoàng Mai','HN',50,88,['Hoàng Mai','Hai Bà Trưng','Thanh Xuân']),('HCM01','Tân Bình','HCM',62,110,['Tân Bình','Tân Phú','Phú Nhuận']),('HCM02','Thủ Đức','HCM',65,114,['Thủ Đức 1','Thủ Đức 2','Thủ Đức 3'])]
    peer={'HN01':'HN02','HN02':'HN01','HCM01':'HCM02','HCM02':'HCM01'}
    emit('cities','HN','Hà Nội'); emit('cities','HCM','TP. Hồ Chí Minh')
    services={'STD':(72,24,22000),'EXP':(36,12,32000),'SAME':(12,4,48000)}
    for sid,label in [('STD','Tiêu chuẩn'),('EXP','Nhanh'),('SAME','Hỏa tốc 12 giờ')]: emit('services',sid,label,*services[sid][:2])
    staff=defaultdict(list); areas={}; data={}
    for hid,label,city,base,cap,names in hubs:
        emit('hubs',hid,label,city); areas[hid]=[]
        for i,n in enumerate(names,1):
            aid=f'{hid}-A{i}'; areas[hid].append(aid); emit('areas',aid,n,city,hid)
        for role,n in [('PICKUP',3 if city=='HN' else 4),('SORT',2),('DELIVERY',3 if city=='HN' else 4),('TRANSFER',2)]:
            for i in range(n+(role!='TRANSFER')):
                eid=new('E'); hire=0 if i<n else 366+rng.randrange(0,65); contract='PART_TIME' if i==n-1 and role in ('PICKUP','DELIVERY') else 'FULL_TIME'
                off=(i+{'PICKUP':0,'SORT':2,'DELIVERY':4,'TRANSFER':1}[role])%7; rate={'PICKUP':5,'SORT':10,'DELIVERY':5,'TRANSFER':None}[role]
                staff[hid].append((eid,role,hire,contract,off,rate)); emit('employees',eid,hid,role,contract,date(hire))
    queues=defaultdict(list)
    def enqueue(h,role,group,ready,p):
        seq['Q']+=1; heapq.heappush(queues[h,role,group],(ready,seq['Q'],p))
    def event(s,v,h,typ,at,kind,sortid=None): emit('hub_events',new('EV'),s,v,h,typ,at,kind,sortid)
    def next_day(at): return (at//1440+1)*1440+480
    def add_delivery(s,v,h,at,attempt,kind,reason=None):
        ready=at if attempt==1 else next_day(at)+(1440 if reason=='RESCHEDULED' and rng.random()<.25 else 0)
        enqueue(h,'DELIVERY',data[s]['receiver'],ready,('DELIVERY',new('DE'),s,v,attempt,kind,None,at))
    def add_return(s,v,h,at,reason):
        o=data[s]['origin']
        if h!=o: enqueue(h,'TRANSFER',o,next_day(at),('RETURN',new('TF'),s,v,'RETURN_STAGING',at,reason))
        else: enqueue(h,'DELIVERY',data[s]['sender'],next_day(at),('RETURN',new('RT'),s,v,None,'RETURN_AT_ORIGIN',reason,at))
    def enter(s,h,at,kind,attempt=1,reason=None):
        v=new('V'); event(s,v,h,'IN',at,kind)
        if kind in ('INITIAL','TRANSFER_IN'): enqueue(h,'SORT','',at,(new('SO'),s,v,kind))
        elif kind=='RETRY': add_delivery(s,v,h,at,attempt,kind,reason)
        elif kind in ('RETURN_STAGING','RETURN_AT_ORIGIN'): add_return(s,v,h,at,reason)
        else: raise ValueError(kind)
        return v
    def allocate(pool,ready,dur,cutoff):
        choices=[(max(a,ready),i,eid,sid,end) for i,(a,eid,sid,end) in enumerate(pool) if max(a,ready)+dur<=min(end,cutoff)]
        if not choices: return None
        start,i,eid,sid,end=min(choices); pool[i]=(start+dur,eid,sid,end); return start,eid,sid
    # One route serves one area, several clusters; each stop can serve several parcels.
    def route_plan(payloads,role):
        groups=defaultdict(list)
        for p in payloads:
            s=p[1] if role=='PICKUP' else p[2]; loc=data[s]['sender_stop'] if role=='PICKUP' or p[0]=='RETURN' else data[s]['receiver_stop']; groups[loc].append(p)
        stops=[]; cursor=12
        for loc,ps in sorted(groups.items()):
            if stops: cursor+=7
            a=cursor; jobs=[]
            for p in ps:
                dur=rng.randint(3,6); jobs.append((p,cursor,cursor+dur)); cursor+=dur
            stops.append((loc,a,cursor,jobs))
        return cursor+12,stops
    def run_routes(h,role,pool,cutoff):
        blocked=set(); limit=10 if role=='PICKUP' else 12
        while pool:
            candidates=[(q[0][0],g) for (hh,rr,g),q in queues.items() if hh==h and rr==role and q and g not in blocked and q[0][0]<cutoff]
            if not candidates: break
            ready,g=min(candidates); q=queues[h,role,g]
            choices=[max(a,ready) for a,e,sid,end in pool if max(a,ready)+27<=min(end,cutoff)]
            if not choices: blocked.add(g); continue
            first=min(choices); target=min(first+25,cutoff-1); eligible=[]
            while q and q[0][0]<=target and len(eligible)<limit: eligible.append(heapq.heappop(q))
            chosen=None
            while eligible:
                duration,stops=route_plan([x[2] for x in eligible],role); alloc=allocate(pool,max(first,max(x[0] for x in eligible)),duration,cutoff)
                if alloc: chosen=(duration,stops,alloc); break
                heapq.heappush(q,eligible.pop())
            if chosen is None: blocked.add(g); continue
            duration,stops,(start,eid,sid)=chosen; end=start+duration; trip=new('TR')
            emit('courier_trips',trip,role,h,eid,sid,g,None,limit,start,end)
            for j,(loc,a,b,jobs) in enumerate(stops,1):
                stop=new('ST'); emit('trip_stops',stop,trip,j,'AREA',g,loc,None,start+a,start+b)
                for p,sa,sb in jobs:
                    sa+=start; sb+=start
                    if role=='PICKUP':
                        task,s,requested=p; emit('pickup_tasks',task,s,h,requested,trip,stop,sa,sb,'COMPLETED'); enter(s,h,end,'INITIAL')
                    else:
                        typ,task,s,v,attempt,kind,reason,requested=p; rr=next(x[0] for x in eligible if x[2][1]==task)
                        event(s,v,h,'OUT',start,kind)
                        if typ=='RETURN': emit('return_tasks',task,s,v,h,requested,rr,trip,stop,sa,sb,'COMPLETED',reason); continue
                        success=rng.random()<({1:.89,2:.79,3:.70}[attempt]); fail=None if success else rng.choices(['UNREACHABLE','RESCHEDULED','BAD_ADDRESS','REFUSED'],[.43,.30,.15,.12])[0]
                        emit('delivery_tasks',task,s,v,h,attempt,requested,rr,trip,stop,sa,sb,'COMPLETED','DELIVERED' if success else 'FAILED',fail,data[s]['cod'] if success else 0)
                        if not success:
                            if fail=='REFUSED' or attempt==3: enter(s,h,end,'RETURN_STAGING' if h!=data[s]['origin'] else 'RETURN_AT_ORIGIN',reason='REFUSED' if fail=='REFUSED' else 'MAX_ATTEMPTS')
                            else: enter(s,h,end,'RETRY',attempt+1,fail)
    def run_transfer(h,pool,cutoff):
        to=peer[h]; q=queues[h,'TRANSFER',to]; limit=40
        while q and q[0][0]<cutoff:
            ready=q[0][0]; choices=[max(a,ready) for a,e,sid,end in pool if max(a,ready)+100<=min(end,cutoff)]
            if not choices: break
            first=min(choices); target=first+60; entries=[]
            while q and q[0][0]<=target and len(entries)<limit: entries.append(heapq.heappop(q))
            while entries:
                alloc=allocate(pool,max(first,max(x[0] for x in entries)),100,cutoff)
                if alloc: break
                heapq.heappush(q,entries.pop())
            if not entries: break
            start,eid,sid=alloc; end=start+100; arr=start+55; trip=new('TR'); stop=new('ST')
            emit('courier_trips',trip,'TRANSFER',h,eid,sid,None,to,limit,start,end); emit('trip_stops',stop,trip,1,'HUB',None,None,to,start+45,arr)
            for rr,_,p in entries:
                direction,task,s,v,kind,requested,reason=p; event(s,v,h,'OUT',start,kind); v2=enter(s,to,arr,'TRANSFER_IN' if direction=='FORWARD' else 'RETURN_AT_ORIGIN',reason=reason)
                emit('transfer_tasks',task,s,v,v2,h,to,direction,requested,rr,trip,stop,start,arr,'COMPLETED')
    for d in range(DAYS):
        day=START+timedelta(days=d); t=d*1440; cutoff=t+1440; dow=day.weekday(); pools=defaultdict(list)
        for h,label,city,base,cap,names in hubs:
            for eid,role,hire,contract,off,rate in staff[h]:
                if d<hire: continue
                sid=new('SF'); start=t+{'PICKUP':7,'SORT':8,'DELIVERY':8,'TRANSFER':8}[role]*60+rng.choice([0,0,30,60]); hrs=rng.choice([4,6]) if contract=='PART_TIME' else rng.choice([7,8,8,8,9]); end=start+hrs*60
                if dow==off: status='OFF'; ps=pe=ac=ae=None
                elif rng.random()<.035: status='ABSENT'; ps,pe=start,end; ac=ae=None
                else: status='WORKED'; ps,pe,ac,ae=start,end,start,end; pools[h,role].append((ac,eid,sid,ae))
                emit('employee_shifts',sid,eid,h,role,date(d),status,ps,pe,ac,ae,rate)
            emit('hub_daily_capacity',h,date(d),cap)
            factor=[1.04,1.06,1.04,1,1.07,.89,.65][dow]*(1.16 if day.year==2025 else 1)*[.98,.88,.96,1,1.01,1.04,1.10,1.02,1.05,1.10,1.17,1.16][day.month-1]
            if '2024-02-08'<=date(d)<='2024-02-14' or '2025-01-27'<=date(d)<='2025-02-02': factor*=.36
            if day.month==7 and 15<=day.day<=21: factor*=1.62
            if day.month in (9,10,11,12) and day.month<=day.day<=day.month+2: factor*=1.75
            n=max(0,round(rng.gauss(base*factor,max(3,math.sqrt(base*factor)))))
            for _ in range(n):
                s=new('SH'); created=t+rng.randrange(420,1320); service=rng.choices(list(services),[.57,.32,.11])[0]; sla,_,fee=services[service]; dest=peer[h] if rng.random()<.30 else h
                sender=rng.choice(areas[h]); receiver=rng.choice(areas[dest]); sc=f'{sender}-P{rng.randint(1,4)}'; rc=f'{receiver}-P{rng.randint(1,4)}'; weight=round(min(15,max(.15,rng.lognormvariate(-.1,.75))),2); cod=rng.randrange(1,101)*10000 if rng.random()<.62 else 0
                data[s]={'origin':h,'dest':dest,'sender':sender,'receiver':receiver,'sender_stop':sc,'receiver_stop':rc,'cod':cod}
                emit('shipments',s,created,sender,receiver,sc,rc,h,dest,service,created+sla*60,weight,fee+(8000 if dest!=h else 0)+max(0,math.ceil(weight-1))*4000,cod); enqueue(h,'PICKUP',sender,created,(new('PU'),s,created))
        for h,*_ in hubs: run_routes(h,'PICKUP',pools[h,'PICKUP'],cutoff)
        for h,label,city,base,cap,names in hubs:
            q=queues[h,'SORT','']; count=0
            while q and q[0][0]<cutoff and count<cap:
                ready,k,p=heapq.heappop(q); task,s,v,kind=p; dur=rng.randint(4,8); a=allocate(pools[h,'SORT'],ready,dur,cutoff)
                if not a: heapq.heappush(q,(ready,k,p)); break
                start,eid,sid=a; end=start+dur; count+=1; emit('sort_tasks',task,s,v,h,ready,eid,sid,start,end,'COMPLETED'); event(s,v,h,'SORT_START',start,kind,task); event(s,v,h,'SORT_END',end,kind,task)
                if kind=='INITIAL' and data[s]['dest']!=h: enqueue(h,'TRANSFER',data[s]['dest'],end,('FORWARD',new('TF'),s,v,kind,end,None))
                else: add_delivery(s,v,h,end,1,kind)
        for h,*_ in hubs: run_transfer(h,pools[h,'TRANSFER'],cutoff)
        for h,*_ in hubs: run_routes(h,'DELIVERY',pools[h,'DELIVERY'],cutoff)
        if d%120==0: print(date(d),counts['shipments'],flush=True)
    for (h,role,g),q in sorted(queues.items()):
        for rr,k,p in sorted(q):
            if role=='PICKUP': task,s,req=p; emit('pickup_tasks',task,s,h,req,None,None,None,None,'PENDING')
            elif role=='SORT': task,s,v,kind=p; emit('sort_tasks',task,s,v,h,rr,None,None,None,None,'PENDING')
            elif role=='TRANSFER': direction,task,s,v,kind,req,reason=p; emit('transfer_tasks',task,s,v,None,h,g,direction,req,rr,None,None,None,None,'PENDING')
            else:
                typ,task,s,v,attempt,kind,reason,req=p
                if typ=='RETURN': emit('return_tasks',task,s,v,h,req,rr,None,None,None,None,'PENDING',reason)
                else: emit('delivery_tasks',task,s,v,h,attempt,req,rr,None,None,None,None,'PENDING',None,None,None)
    for f in files.values(): f.close()
    manifest={'dataset':'ExpressCourierDW_v3_1_clean','seed':seed,'period_start':str(START),'cutoff_exclusive':str(END),'timezone':'Asia/Ho_Chi_Minh (local, no offset)','files':{f'{n}.csv':{'rows':counts[n],'sha256':hashlib.sha256((out/f'{n}.csv').read_bytes()).hexdigest()} for n in SCHEMA}}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n',encoding='utf-8'); print(json.dumps(dict(counts),indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--out',type=Path,default=ROOT/'data/reference_clean'); p.add_argument('--seed',type=int,default=20261130); a=p.parse_args(); generate(a.out,a.seed)
