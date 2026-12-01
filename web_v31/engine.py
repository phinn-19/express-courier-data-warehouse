"""Semantic layer: never infer aggregation from numeric type alone."""
from __future__ import annotations
from collections import defaultdict
from bisect import bisect_left
from itertools import chain
from datetime import date,timedelta
from pathlib import Path
import json, math
REGISTRY=json.loads(Path(__file__).with_name('registry.json').read_text(encoding='utf-8'))
START=date(2024,1,1); END=date(2026,1,1)
def day(k): return date.fromisoformat(f'{int(k):08d}'[:4]+'-'+f'{int(k):08d}'[4:6]+'-'+f'{int(k):08d}'[6:])
def key(d): return int(d.strftime('%Y%m%d'))
def label(r,s,c):
    if c=='area_pair': return label(r,s,'sender_area_key')+' → '+label(r,s,'receiver_area_key')
    if c=='hub_pair': return label(r,s,'from_hub_key')+' → '+label(r,s,'to_hub_key')
    v=r.get(c)
    if v in (-1,'-1',None): return 'Không xác định'
    if v in (-2,'-2'): return 'Không áp dụng'
    for x in s['labels'].get(c,[]):
        if r.get(x) not in (None,''): return str(r[x])
    return str(v)
def needed(m): return [m[k] for k in ('numerator','denominator','valid_flag','opening','new') if m.get(k)]
def describe(name,columns):
    s=REGISTRY[name]; c=set(columns)
    # Delivery city has explicitly receiver-role label. Never fall back to generic ambiguous city.
    groups={k:v for k,v in s['groups'].items() if k in c or (k=='area_pair' and {'sender_area_key','receiver_area_key'}<=c) or (k=='hub_pair' and {'from_hub_key','to_hub_key'}<=c)}
    metrics={k:v for k,v in s['metrics'].items() if set(needed(v))<=c}
    return {**s,'name':name,'filters':{k:v for k,v in s['filters'].items() if k in c},'groups':groups,'metrics':metrics,'missing_columns':sorted(set(s['grain']+s['base_columns']+list(s['filters'])+(['role_code'] if name.startswith('mart_staff.') else [])+(['failure_reason'] if 'attempt_cohort' in name else []))-c),'unregistered_columns':sorted(c-set(s['grain']+s['base_columns'])-set(s['groups'])-set(x for a in s['labels'].values() for x in a))}
def validate(name,cols,rows):
    s=REGISTRY[name]; missing=set(describe(name,cols)['missing_columns'])
    if missing: raise ValueError(f'{name}: thiếu cột {sorted(missing)}')
    seen=set()
    for r in rows:
        g=tuple(r[x] for x in s['grain'])
        if None in g or g in seen: raise ValueError(f'{name}: grain NULL hoặc trùng {g}')
        seen.add(g)
        if not START<=day(r[s['date_key']])<END: raise ValueError(f'{name}: ngày ngoài kỳ quan sát')
def number(r,k):
    v=r.get(k)
    return float(v) if isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) else (float(v) if isinstance(v,bool) else None)
def total(rows,k,strict=False):
    vs=[number(r,k) for r in rows]
    if strict and any(v is None for v in vs): return None
    xs=[v for v in vs if v is not None]; return sum(xs) if xs else None
def div(a,b,f=1): return a/b*f if a is not None and b is not None and b>0 else None
def complete_grid(rows,s,a,b):
    # Scaffold check per known hub/role plus expected days. No inference that missing rows mean zero.
    if not rows:return False
    dc=s['date_key']; groups={tuple(r[k] for k in s['grain'][1:]) for r in rows}
    expected=(b-a).days*len(groups)
    return expected>0 and len(rows)==expected and len({tuple(r[k] for k in s['grain']) for r in rows})==expected

def evaluate(rows,s,m,a,b):
    kind=m['kind']; n=m['numerator']; d=m.get('denominator'); f=m.get('factor',1); flag=m.get('valid_flag'); dc=s['date_key']
    base={'value':None,'numerator':None,'denominator':None,'valid_rows':0,'rows':len(rows),'coverage_status':'NOT_APPLICABLE','reason':'Không có dữ liệu hoặc không áp dụng'}
    if not rows:return base
    eligible=[r for r in rows if not flag or number(r,flag)==1]
    def result(v,num=None,den=None,valid=None,reason=None):
        cnt=len(eligible) if valid is None else valid
        return {**base,'value':v,'numerator':num,'denominator':den,'valid_rows':cnt,'coverage_status':'PARTIAL' if v is not None else 'NOT_APPLICABLE','reason':reason or ('Chỉ trên tập dữ liệu view; độ phủ ngoài trục cần đối soát audit.' if v is not None else 'Thiếu mẫu số, dữ liệu hoặc độ phủ.')}
    if kind=='share':return result(None,reason='Tỷ trọng cần nhóm đúng chiều phân tích.')
    if kind=='sum':
        x=total(eligible,n); return result(x*f if x is not None else None,x,valid=sum(number(r,n) is not None for r in eligible))
    if kind=='ratio':
        # NULL numerator can represent zero only where mart explicitly supplies 0; otherwise refuse unmatched rows.
        pairs=[r for r in eligible if number(r,d) is not None and number(r,d)>0 and number(r,n) is not None]
        num=total(pairs,n);den=total(pairs,d);return result(div(num,den,f),num,den,len(pairs))
    if not complete_grid(rows,s,a,b) or len(eligible)!=len(rows): return result(None,reason='Thiếu scaffold hoặc cờ cân đối hợp lệ; không công bố tồn/nhu cầu đầy đủ.')
    if kind in ('first','last'):
        ds=key(a if kind=='first' else b-timedelta(days=1)); part=[r for r in rows if r[dc]==ds]; x=total(part,n,True);return result(x,x,valid=len(part))
    if kind in ('daily_max','daily_avg'):
        daily=defaultdict(list)
        for r in rows:daily[r[dc]].append(r)
        xs=[total(p,n,True) for p in daily.values()]
        if not xs or any(x is None for x in xs):return result(None)
        return result(max(xs) if kind=='daily_max' else sum(xs)/len(xs),sum(xs),len(xs))
    if kind in ('demand','boundary_ratio'):
        op=total([r for r in rows if r[dc]==key(a)],m['opening'],True);new=total(rows,m['new'],True);dem=op+new if op is not None and new is not None else None
        if kind=='demand':return result(dem,dem)
        num=total(rows,n,True);return result(div(num,dem,f),num,dem)
    raise ValueError('Unknown aggregation')
class DateIndexedRows(list):
    """Cloud snapshot rows: select date windows without scanning every row.

    Snapshot rows are read-only by contract; preserve original order so existing
    aggregation semantics (including floating-point summation) do not change.
    """
    def __init__(self, rows, date_key):
        super().__init__(rows)
        self.date_key = date_key
        self._positions = defaultdict(list)
        for i, row in enumerate(self):
            self._positions[row[date_key]].append(i)
        self._days = sorted(self._positions)

    def between(self, lo, hi):
        start = bisect_left(self._days, lo)
        stop = bisect_left(self._days, hi)
        if start == 0 and stop == len(self._days):
            return self[:]
        positions = sorted(chain.from_iterable(self._positions[d] for d in self._days[start:stop]))
        return [self[i] for i in positions]

def filtered(rows,s,filters,a,b):
    lo,hi=key(a),key(b);dc=s['date_key']
    choices={k:{str(x) for x in (v if isinstance(v,list) else [v])} for k,v in filters.items()}
    if isinstance(rows, DateIndexedRows) and rows.date_key == dc:
        candidates=rows.between(lo,hi)
        if not choices:return candidates
        return [r for r in candidates if all(str(r.get(k)) in values for k,values in choices.items())]
    if not choices:return [r for r in rows if lo<=r[dc]<hi]
    return [r for r in rows if lo<=r[dc]<hi and all(str(r.get(k)) in values for k,values in choices.items())]
def buckets(rows,s,group,a,b):
    out=defaultdict(list); ranges={}; names={}; date_cache={}
    for r in rows:
        date_value=r[s['date_key']]
        if date_value not in date_cache:date_cache[date_value]=day(date_value)
        dt=date_cache[date_value];lo,hi=a,b
        if group=='day': g=dt.isoformat();lo=dt;hi=dt+timedelta(days=1)
        elif group=='month':
            lo=dt.replace(day=1);hi=(lo.replace(day=28)+timedelta(days=4)).replace(day=1);g=lo.strftime('%Y-%m')
        elif group=='week':
            y,w,_=dt.isocalendar();lo=dt-timedelta(days=dt.weekday());hi=lo+timedelta(days=7);g=f'{y}-W{w:02}'
        elif group=='year':g=str(dt.year);lo=date(dt.year,1,1);hi=date(dt.year+1,1,1)
        elif group=='total':g='Toàn kỳ'
        elif group=='area_pair':g=f"{r['sender_area_key']}|{r['receiver_area_key']}"
        elif group=='hub_pair':g=f"{r['from_hub_key']}|{r['to_hub_key']}"
        else:g=str(r.get(group))
        out[g].append(r);ranges[g]=(max(lo,a),min(hi,b));names[g]=g if group in ('day','week','month','year','total') else label(r,s,group)
    return out,ranges,names
def analyze(rows,s,metric,group,filters,a,b):
    m=s['metrics'][metric]; rr=filtered(rows,s,filters,a,b);out,ranges,names=buckets(rr,s,group,a,b)
    result=[]
    for g,rs in sorted(out.items()):
        lo,hi=ranges[g];e=evaluate(rs,s,m,lo,hi)
        if m['kind']=='share' and group==m['share_group']:
            wider={k:v for k,v in filters.items() if k!=m.get('remove_filter')}
            den=total(filtered(rows,s,wider,lo,hi),m['numerator']);num=total(rs,m['numerator']);e.update(value=div(num,den,100),numerator=num,denominator=den,valid_rows=len(rs),coverage_status='PARTIAL',reason='Mẫu là tất cả nhóm trong cùng phạm vi, không lọc riêng nhóm hiển thị.')
        if group=='week' and metric=='new_ready_task_count' and ((hi-lo).days!=7 or lo<START or hi>END or not complete_grid(rs,s,lo,hi)):e.update(value=None,reason='Tuần ISO không đủ 7 ngày trong phạm vi.')
        if group=='failure_reason' and metric=='failure_rate':e.update(value=None,reason='Không tính tỷ lệ thất bại trên tập bị lọc theo lý do; dùng số lần thất bại.')
        previous=None;growth=None
        if group=='week' and metric=='new_ready_task_count' and e['value'] is not None:
            y,w,_=lo.isocalendar()
            try:
                pa=date.fromisocalendar(y-1,w,1);pb=pa+timedelta(days=7)
                if START<=pa<pb<=END:
                    prior=filtered(rows,s,filters,pa,pb)
                    if complete_grid(prior,s,pa,pb):previous=evaluate(prior,s,m,pa,pb)['value'];growth=div(e['value']-previous,previous,100) if previous is not None else None
            except ValueError:pass
        result.append({'key':g,'label':names[g],**e,'previous_iso_week':previous,'weekly_growth_pct':growth,'date_from':lo.isoformat(),'date_to_exclusive':hi.isoformat()})
    return {'total':evaluate(rr,s,m,a,b),'series':result,'source_rows':len(rr),'unit':m['unit']}
def previous_year(d):
    try:return d.replace(year=d.year-1)
    except ValueError:return d.replace(year=d.year-1,day=28)
def yoy(rows,s,metric,filters,a,b):
    pa,pb=previous_year(a),previous_year(b)
    if pa<START or pb>END:return {'previous':None,'growth_pct':None,'reason':'Kỳ năm trước ngoài lịch sử quan sát.'}
    # leap day partial dates: reject mismatched period rather than claim exact comparison
    if (a.month,a.day)!=(pa.month,pa.day) or (b.month,b.day)!=(pb.month,pb.day):return {'previous':None,'growth_pct':None,'reason':'Không có ngày tương ứng năm trước.'}
    m=s['metrics'][metric];cur=evaluate(filtered(rows,s,filters,a,b),s,m,a,b)['value'];prev=evaluate(filtered(rows,s,filters,pa,pb),s,m,pa,pb)['value'];return {'previous':prev,'growth_pct':div(cur-prev,prev,100) if cur is not None and prev is not None else None,'period':[pa.isoformat(),pb.isoformat()],'reason':'Cùng ngày/tháng, cùng bộ lọc; tăng trưởng tương đối.'}
def staffing(work,capacity,filters,a,b):
    w=REGISTRY['mart_staff.v_workload_daily'];c=REGISTRY['mart_staff.v_staff_capacity_daily'];wr=filtered(work,w,filters,a,b);cr=filtered(capacity,c,filters,a,b)
    ww=defaultdict(list);cc=defaultdict(list)
    for r in wr:ww[(r['hub_key'],r['role_key'])].append(r)
    for r in cr:cc[(r['hub_key'],r['role_key'])].append(r)
    results=[]
    for g in sorted(set(ww)|set(cc)):
        x,y=ww[g],cc[g];ref=(x or y)[0];role=ref.get('role_code');demand=evaluate(x,w,w['metrics']['demand'],a,b)['value'];rate_set={number(r,'standard_tasks_per_hour') for r in y};rate=next(iter(rate_set)) if len(rate_set)==1 else None
        hours=total(y,'available_work_minutes',True);hours=hours/60 if hours is not None else None
        valid=bool(x and y and complete_grid(y,c,a,b) and all(number(r,'capacity_coverage_valid_flag')==1 and number(r,'available_shift_valid_count')==number(r,'shift_count') for r in y))
        required=div(demand,rate) if valid and role!='TRANSFER' else None;gap=max(0,required-hours) if required is not None and hours is not None else None
        feasible=total(y,'feasible_sort_capacity_count',True) if valid and role=='SORT' else None
        results.append({'hub_key':g[0],'role_key':g[1],'role_code':role,'hub':label(ref,w,'hub_key'),'role':label(ref,w,'role_key'),'demand':demand,'available_hours':hours,'rate':rate,'required_hours':required,'shortage_hours':gap,'additional_shifts':math.ceil(gap/8) if gap is not None else None,'feasible_sort_capacity':feasible,'feasible_gap':max(0,demand-feasible) if demand is not None and feasible is not None else None,'reason':'Không có định mức TRANSFER' if role=='TRANSFER' else ('Ước tính lịch sử; ca 8 giờ; không phải số người tuyển.' if gap is not None else 'Thiếu coverage, giờ hoặc định mức đồng nhất.')})
    return results

def metric_metadata(m):
    """Explain registered semantics, without inferring a calculation from SQL types."""
    n=m['numerator']; kind=m['kind']; factor=m.get('factor',1)
    formulas={'sum':f'{factor:g} × SUM({n})','ratio':f'{factor:g} × SUM({n}) / SUM({m.get("denominator")})',
              'first':f'SUM({n}) tại ngày đầu kỳ','last':f'SUM({n}) tại ngày cuối kỳ',
              'daily_max':f'MAX theo ngày của SUM({n})','daily_avg':f'AVG theo ngày của SUM({n})',
              'demand':f'SUM({m.get("opening")}) ngày đầu + SUM({m.get("new")}) trong kỳ',
              'boundary_ratio':f'{factor:g} × SUM({n}) / (opening đầu kỳ + new trong kỳ)',
              'share':f'100 × SUM({n}) của nhóm / SUM({n}) mọi nhóm cùng phạm vi'}
    return {**m,'definition':m.get('definition',m['label']+'; chỉ trên tập có thể đánh giá trong view.'),
            'formula':formulas[kind],'aggregation':kind,
            'additivity':'additive' if kind=='sum' else ('semi-additive' if kind in ('first','last','daily_avg','daily_max','demand') else 'non-additive'),
            'validity':f'{m["valid_flag"]} = 1' if m.get('valid_flag') else 'NULL không được thay bằng 0; mẫu số phải dương'}

def cube(rows,s,metrics,groups,filters,a,b):
    """Partition one view only. Each cell and total is evaluated from source rows."""
    rr=filtered(rows,s,filters,a,b); partitions={((),a,b):rr}; names={():[]}
    for group in groups:
        nxt={}; newnames={}
        for (path,lo,hi),part in partitions.items():
            out,ranges,labels=buckets(part,s,group,lo,hi)
            for g,rs in out.items():
                path2=path+(g,);nxt[(path2,*ranges[g])]=rs;newnames[path2]=names[path]+[labels[g]]
        partitions=nxt;names=newnames
    cells=[]
    for (path,lo,hi),part in sorted(partitions.items()):
        values={}
        for metric in metrics:
            # Share denominators retain the complete filtered view, not just this cell.
            m=s['metrics'][metric]
            if m['kind']=='share':
                values[metric]=next((x for x in analyze(rows,s,metric,groups[0],filters,a,b)['series'] if x['key']==path[0]),evaluate([],s,m,lo,hi))
            else:
                values[metric]=evaluate(part,s,m,lo,hi)
                if 'week' in groups and metric=='new_ready_task_count' and ((hi-lo).days!=7 or not complete_grid(part,s,lo,hi)):
                    values[metric].update(value=None,reason='Tuần ISO không đủ 7 ngày trong phạm vi.')
        cells.append({'keys':list(path),'labels':names[path],'values':values,'date_from':lo.isoformat(),'date_to_exclusive':hi.isoformat()})
    return {'cells':cells,'totals':{m:evaluate(rr,s,s['metrics'][m],a,b) for m in metrics},'source_rows':len(rr)}

def what_if(work,capacity,filters,a,b,extra_shifts,hours_per_shift,override_rate=None):
    base=staffing(work,capacity,filters,a,b)
    if len(base)!=1:raise ValueError('Chọn đúng một kho và một vai trò có dữ liệu.')
    base=base[0];rate=override_rate if override_rate is not None else base['rate']
    if base['role_code']=='TRANSFER':raise ValueError('TRANSFER chưa có định mức được duyệt; không ước tính thiếu ca.')
    if base['required_hours'] is None or rate is None or rate<=0:raise ValueError('Thiếu coverage hoặc định mức đồng nhất; chưa thể chạy kịch bản.')
    extra_hours=extra_shifts*hours_per_shift
    rows=filtered(capacity,REGISTRY['mart_staff.v_staff_capacity_daily'],filters,a,b)
    projected=(base['available_hours']+extra_hours)*rate
    feasible=None
    if base['role_code']=='SORT':
        # Explicit planning assumption: added hours spread evenly over observed days.
        daily_extra=extra_hours/(b-a).days
        limits=[number(r,'sort_capacity_count') for r in rows]
        if all(x is not None and x>=0 for x in limits):
            feasible=sum(min((number(r,'available_work_minutes')/60+daily_extra)*rate,limit) for r,limit in zip(rows,limits))
    effective=feasible if base['role_code']=='SORT' else projected
    return {'baseline':base,'additional_shifts':extra_shifts,'hours_per_shift':hours_per_shift,'scenario_rate':rate,
            'additional_hours':extra_hours,'projected_capacity':projected,'feasible_capacity':feasible,
            'remaining_demand':max(0,base['demand']-effective) if effective is not None else None,
            'note':'Kịch bản lịch sử, không phải dự báo hay số nhân viên tuyển. Giờ bổ sung phân đều các ngày; SORT giới hạn từng kho/ngày. Chưa mô phỏng lịch đến của việc và ca.'}
