"""Read-only BI API; every query is bounded by the registered view and grain."""
from datetime import date, datetime, timezone
from pathlib import Path
import csv
import io
import os
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field
from engine import REGISTRY, describe, analyze, staffing, yoy, START, END, filtered, label, metric_metadata, cube, what_if
from store import get_data

app = FastAPI(title='ExpressCourier | Operations Intelligence v3.1')
ROOT = Path(__file__).parent
app.mount('/static', StaticFiles(directory=ROOT/'static'), name='static')

@app.get('/')
def home():
    return FileResponse(ROOT/'static/index.html')

def data():
    try:
        return get_data()
    except Exception:
        # The UI remains complete when the database is offline. Never leak connection strings.
        return {'views':{}, 'mode':'Render PostgreSQL' if os.getenv('DATABASE_URL') else 'SQL Server local',
                'connection_error':True, 'synced_at':None, 'data_as_of':None}

def source_info(p):
    age = None
    if p.get('synced_at'):
        try:
            ts = datetime.fromisoformat(p['synced_at'].replace('Z','+00:00'))
            age = max(0, (datetime.now(timezone.utc)-ts.astimezone(timezone.utc)).total_seconds())
        except (TypeError, ValueError):
            pass
    threshold=max(60,int(os.getenv('DATA_STALE_SECONDS','900')))
    return {**{k:p.get(k) for k in ('mode','synced_at','data_as_of')},
            'connection_error':bool(p.get('connection_error')), 'loading':bool(p.get('loading')), 'age_seconds':age,
            'stale':bool(p.get('connection_error')) or (age is not None and age>threshold),
            'refresh_seconds':max(30,int(os.getenv('DASHBOARD_REFRESH_SECONDS','60')))}

def view_description(name, actual):
    s = describe(name, actual['columns']) if actual else {**REGISTRY[name], 'name':name,
        'missing_columns':REGISTRY[name]['grain']+REGISTRY[name]['base_columns'], 'unregistered_columns':[]}
    return {**s, 'metrics':{k:metric_metadata(m) for k,m in s['metrics'].items()},
        'available':actual is not None and not s['missing_columns'] and not actual.get('error'),
        'validation_error':actual.get('error') if actual else None,
        'numeric_candidates':sorted(set(actual.get('numeric_columns',[])) & set(s['unregistered_columns'])) if actual else [],
        'row_count':len(actual['rows']) if actual else None}

@app.get('/api/health')
def health():
    p=data(); ready=sum(view_description(n,p['views'].get(n))['available'] for n in REGISTRY)
    return {'status':'degraded' if p.get('connection_error') else ('ready' if ready==len(REGISTRY) else 'waiting'),
            **source_info(p), 'available':ready,'expected':len(REGISTRY)}

@app.get('/api/metadata')
def metadata():
    p=data()
    return {**source_info(p), 'views':[view_description(n,p['views'].get(n)) for n in REGISTRY],
            'start':START.isoformat(),'end_exclusive':END.isoformat(),'cutoff_summary':p.get('cutoff_summary',{}),
            'coverage_note':'KPI trên tập xác định trong view. Độ phủ ngoài trục ngày cần đối soát T11–T12; thiếu dữ liệu không phải 0.'}

FilterValue = str | list[str]
class Request(BaseModel):
    view:str
    metric:str
    group:str='month'
    date_from:date=START
    date_to_exclusive:date=END
    filters:dict[str,FilterValue]=Field(default_factory=dict)

def period(a,b):
    if not START<=a<b<=END:
        raise HTTPException(422,'Kỳ phải nằm trong [2024-01-01, 2026-01-01). Ngày kết thúc không thuộc kỳ.')

def resolve(p,r):
    period(r.date_from,r.date_to_exclusive)
    if r.view not in REGISTRY:raise HTTPException(404,'View không có trong registry')
    actual=p['views'].get(r.view)
    if actual is None:raise HTTPException(409,'Chờ Data Mart: '+r.view)
    s=describe(r.view,actual['columns'])
    if actual.get('error'):raise HTTPException(409,'View chưa đúng hợp đồng: '+actual['error'])
    if s['missing_columns']:raise HTTPException(409,'View thiếu cột: '+', '.join(s['missing_columns']))
    if r.metric not in s['metrics'] or r.group not in {'day','week','month','year','total',*s['groups']}:
        raise HTTPException(422,'Measure hoặc Dimension không được hỗ trợ')
    if set(r.filters)-set(s['filters']):raise HTTPException(422,'Bộ lọc không áp dụng cho view')
    for k,v in r.filters.items():
        values=v if isinstance(v,list) else [v]
        if not values or len(values)>200:raise HTTPException(422,'Chọn từ 1 đến 200 giá trị mỗi Dimension')
        known={str(row.get(k)) for row in actual['rows']}
        if any(x not in known for x in values):raise HTTPException(422,'Giá trị bộ lọc không tồn tại: '+k)
    return s,actual['rows']

@app.get('/api/options')
def options(view:str):
    p=data()
    if view not in REGISTRY:raise HTTPException(404,'View không có trong registry')
    actual=p['views'].get(view)
    if actual is None:raise HTTPException(409,'Chưa có view')
    s=describe(view,actual['columns'])
    if s['missing_columns'] or actual.get('error'):raise HTTPException(409,'View chưa đúng hợp đồng')
    return {k:[{'value':v,'label':l} for v,l in sorted({str(r[k]):label(r,s,k) for r in actual['rows'] if r.get(k) is not None}.items(),key=lambda x:x[1])] for k in s['filters']}

def query_payload(p,r):
    s,rows=resolve(p,r)
    res=analyze(rows,s,r.metric,r.group,r.filters,r.date_from,r.date_to_exclusive)
    return {**res,**source_info(p),'date_basis':s['date_basis'],'filter_applied':r.filters,
            'period':[r.date_from,r.date_to_exclusive], 'comparison':yoy(rows,s,r.metric,r.filters,r.date_from,r.date_to_exclusive),
            'metric':metric_metadata(s['metrics'][r.metric])}

@app.post('/api/query')
def query(r:Request):return query_payload(data(),r)

class Batch(BaseModel):
    queries:dict[str,Request]=Field(max_length=80)

@app.post('/api/batch')
def batch(r:Batch):
    p=data(); results={}
    for k,q in r.queries.items():
        try:results[k]={'ok':True,**query_payload(p,q)}
        except HTTPException as e:results[k]={'ok':False,'status':e.status_code,'reason':e.detail}
    return {'results':results,**source_info(p)}

def csv_response(fields,rows):
    def safe(v):
        # Spreadsheet formula injection must not turn dimension labels into executable cells.
        return "'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@','\t','\r')) else v
    buf=io.StringIO();w=csv.DictWriter(buf,fieldnames=fields,extrasaction='ignore');w.writeheader()
    w.writerows({k:safe(v) for k,v in row.items()} for row in rows)
    return StreamingResponse(iter(['\ufeff'+buf.getvalue()]),media_type='text/csv; charset=utf-8',headers={'Content-Disposition':'attachment; filename=expresscourier-analysis.csv'})

@app.post('/api/export')
def export(r:Request):
    res=query(r)
    return csv_response(['key','label','value','numerator','denominator','valid_rows','rows','coverage_status','reason','previous_iso_week','weekly_growth_pct','date_from','date_to_exclusive'],res['series'])

class CubeRequest(BaseModel):
    view:str
    metrics:list[str]=Field(min_length=1,max_length=8)
    groups:list[str]=Field(default_factory=lambda:['month'],min_length=1,max_length=2)
    date_from:date=START
    date_to_exclusive:date=END
    filters:dict[str,FilterValue]=Field(default_factory=dict)

def cube_payload(p,r):
    for metric in r.metrics:
        for group in r.groups:
            s,rows=resolve(p,Request(view=r.view,metric=metric,group=group,date_from=r.date_from,date_to_exclusive=r.date_to_exclusive,filters=r.filters))
    if len(set(r.groups))!=len(r.groups) or len(set(r.metrics))!=len(r.metrics):raise HTTPException(422,'Không lặp Dimension hoặc Measure')
    if sum(g in {'day','week','month','year','total'} for g in r.groups)>1:raise HTTPException(422,'Chỉ chọn một cấp thời gian')
    for metric in r.metrics:
        m=s['metrics'][metric]
        if m['kind']=='share' and r.groups!=[m['share_group']]:raise HTTPException(422,'Tỷ trọng chỉ phân tích theo '+m['share_group']+'; chọn riêng Measure này')
        if metric=='failure_rate' and 'failure_reason' in r.groups:raise HTTPException(422,'Theo lý do thất bại hãy dùng số lần hoặc cơ cấu thất bại')
    res=cube(rows,s,r.metrics,r.groups,r.filters,r.date_from,r.date_to_exclusive)
    if len(res['cells'])>20000:raise HTTPException(422,'Quá nhiều ô; thu hẹp kỳ hoặc Dimension')
    return {**res,**source_info(p),'view':r.view,'grain':s['grain'],'date_basis':s['date_basis'],
            'groups':r.groups,'metrics':{m:metric_metadata(s['metrics'][m]) for m in r.metrics},
            'period':[r.date_from,r.date_to_exclusive],'filter_applied':r.filters}

@app.post('/api/cube')
def query_cube(r:CubeRequest):return cube_payload(data(),r)

@app.post('/api/cube/export')
def cube_export(r:CubeRequest):
    x=cube_payload(data(),r);rows=[]
    for cell in x['cells']:
        row=dict(zip(r.groups,cell['labels']))
        for m in r.metrics:
            row[m]=cell['values'][m]['value'];row[m+'__reason']=cell['values'][m]['reason']
        rows.append(row)
    return csv_response(r.groups+[k for m in r.metrics for k in (m,m+'__reason')],rows)

class StaffRequest(BaseModel):
    date_from:date=START
    date_to_exclusive:date=END
    filters:dict[str,FilterValue]=Field(default_factory=dict)

def staff_sources(p,r):
    names=['mart_staff.v_workload_daily','mart_staff.v_staff_capacity_daily'];period(r.date_from,r.date_to_exclusive)
    for n in names:
        resolve(p,Request(view=n,metric=next(iter(REGISTRY[n]['metrics'])),group='total',date_from=r.date_from,date_to_exclusive=r.date_to_exclusive,filters=r.filters))
    return [p['views'][n]['rows'] for n in names]

@app.post('/api/staffing')
def staff(r:StaffRequest):
    p=data();w,c=staff_sources(p,r)
    return {**source_info(p),'rows':staffing(w,c,r.filters,r.date_from,r.date_to_exclusive),
            'note':'Ước tính từng kho/vai trò; không bù trừ; ca quy đổi 8 giờ không phải số người tuyển.'}

class WhatIfRequest(StaffRequest):
    additional_shifts:int=Field(default=0,ge=0,le=10000)
    hours_per_shift:float=Field(default=8,gt=0,le=24,allow_inf_nan=False)
    standard_tasks_per_hour:float|None=Field(default=None,gt=0,le=10000,allow_inf_nan=False)

@app.post('/api/what-if')
def scenario(r:WhatIfRequest):
    if not {'hub_key','role_key'}<=r.filters.keys() or any(isinstance(r.filters[k],list) for k in ('hub_key','role_key')):
        raise HTTPException(422,'Chọn đúng một kho và một vai trò')
    p=data();w,c=staff_sources(p,r)
    try:return {**source_info(p),**what_if(w,c,r.filters,r.date_from,r.date_to_exclusive,r.additional_shifts,r.hours_per_shift,r.standard_tasks_per_hour)}
    except ValueError as e:raise HTTPException(422,str(e)) from e
