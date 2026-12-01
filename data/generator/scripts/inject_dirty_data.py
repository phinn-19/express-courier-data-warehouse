"""Tạo bản xuất CSV có lỗi độc lập từ nguồn chuẩn; không sửa bản chuẩn."""
import argparse,csv,hashlib,json,random
from datetime import datetime,timedelta
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
# Mỗi lỗi được chèn lên dòng khác nhau. Không tự điền giá trị thất lạc bằng ground truth trong ETL.
PLAN={
 'areas': [('WHITESPACE','area_name',2),('CASE_VARIANT','area_name',1)],
 'services':[('WHITESPACE','service_name',1)],
 'employees':[('WHITESPACE','role',3),('CASE_VARIANT','contract_type',2)],
 'employee_shifts':[('CASE_VARIANT','shift_status',80),('ALT_DATE','work_date',100),('MISSING','employee_id',40)],
 'shipments':[('NEGATIVE_WEIGHT','weight_kg',200),('ZERO_WEIGHT','weight_kg',100),('MISSING','receiver_area_id',100),('UNKNOWN_KEY','service_id',80),('ALT_TIMESTAMP','created_at',300),('WHITESPACE','sender_area_id',200),('BAD_TIMESTAMP','created_at',40),('DUPLICATE','shipment_id',180)],
 'courier_trips':[('MISSING','employee_id',80),('WHITESPACE','trip_type',120),('ALT_TIMESTAMP','start_at',150),('DUPLICATE','trip_id',80)],
 'trip_stops':[('ALT_TIMESTAMP','arrived_at',200),('WHITESPACE','stop_code',100),('DUPLICATE','stop_id',120)],
 'pickup_tasks':[('MISSING','shipment_id',60),('ALT_TIMESTAMP','picked_at',200),('CASE_VARIANT','task_status',200),('DUPLICATE','pickup_task_id',160)],
 'hub_events':[('DUPLICATE','event_id',1800),('WHITESPACE','event_type',300),('ALT_TIMESTAMP','event_at',600),('BAD_CHRONOLOGY','event_at',100)],
 'sort_tasks':[('MISSING','employee_id',120),('ALT_TIMESTAMP','start_at',160),('DUPLICATE','sort_task_id',200)],
 'transfer_tasks':[('ALT_TIMESTAMP','arrived_at',100),('WHITESPACE','direction',80),('DUPLICATE','transfer_task_id',100)],
 'delivery_tasks':[('MISSING','trip_id',120),('CASE_VARIANT','outcome',180),('ALT_TIMESTAMP','outcome_at',260),('DUPLICATE','delivery_task_id',200)],
 'return_tasks':[('ALT_TIMESTAMP','returned_at',50),('DUPLICATE','return_task_id',30)]}
def inject(clean,raw,docs,seed):
    rng=random.Random(seed); raw.mkdir(parents=True,exist_ok=True); docs.mkdir(parents=True,exist_ok=True)
    manifest=json.loads((clean/'manifest.json').read_text(encoding='utf-8')); counts=Counter(); outmeta={}
    with (docs/'injected_errors.csv').open('w',encoding='utf-8-sig',newline='') as f:
        log=csv.writer(f,lineterminator='\n'); log.writerow(['table_name','source_row_number','source_key','error_type','column_name','clean_value','dirty_value'])
        for fn,meta in manifest['files'].items():
            name=Path(fn).stem
            # stream rows, select disjoint indexes by eligibility, preserving file order; duplicates appended.
            with (clean/fn).open(encoding='utf-8-sig',newline='') as inp:
                reader=csv.reader(inp); header=next(reader); rows=list(reader)
            reserved=set(); errors={}; duplicates=[]
            for kind,col,n in PLAN.get(name,[]):
                ix=header.index(col); elig=[i for i,r in enumerate(rows) if i not in reserved and r[ix]!='' and (kind!='BAD_CHRONOLOGY' or r[header.index('event_type')]=='OUT')]
                for i in rng.sample(elig,n):
                    reserved.add(i); row=rows[i]; old=row[ix]; key=row[0]
                    if kind=='DUPLICATE': duplicates.append(row.copy()); new=old
                    else:
                        if kind=='WHITESPACE': new='  '+old+' '
                        elif kind=='CASE_VARIANT': new=old.lower() if old.lower()!=old else old.upper()
                        elif kind=='MISSING': new=''
                        elif kind=='UNKNOWN_KEY': new='UNKNOWN_SERVICE'
                        elif kind=='NEGATIVE_WEIGHT': new=str(-float(old))
                        elif kind=='ZERO_WEIGHT': new='0'
                        elif kind=='ALT_DATE': new=datetime.fromisoformat(old).strftime('%d/%m/%Y')
                        elif kind=='ALT_TIMESTAMP': new=datetime.fromisoformat(old).strftime('%d/%m/%Y %H:%M:%S')
                        elif kind=='BAD_TIMESTAMP': new='2025-13-40 25:61:00'
                        elif kind=='BAD_CHRONOLOGY': new=(datetime.fromisoformat(old)-timedelta(days=60)).isoformat(sep=' ',timespec='seconds')
                        else: raise ValueError(kind)
                        assert old!=new,(name,kind,i); row[ix]=new
                    log.writerow([name,i+2,key,kind,col,old,new]); counts[name,kind]+=1
            with (raw/fn).open('w',encoding='utf-8-sig',newline='') as o:
                w=csv.writer(o,lineterminator='\n'); w.writerow(header); w.writerows(rows); w.writerows(duplicates)
            outmeta[fn]={'rows':len(rows)+len(duplicates),'sha256':hashlib.sha256((raw/fn).read_bytes()).hexdigest()}
            assert len(rows)==meta['rows']; print(name,len(rows),len(duplicates),flush=True)
    m={**manifest,'dataset':'ExpressCourierDW_v3_1_dirty_source','corruption_seed':seed,'files':outmeta}; (raw/'manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    report={'total_injected_errors':sum(counts.values()),'duplicate_rows':sum(v for (t,k),v in counts.items() if k=='DUPLICATE'),'by_type':dict(Counter({k:sum(v for (t,j),v in counts.items() if j==k) for t,k in counts})),'by_table':{t:{k:v for (a,k),v in counts.items() if a==t} for t,k in counts}}
    (docs/'dirty_profile.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8'); print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--clean',type=Path,default=ROOT/'data/reference_clean'); p.add_argument('--raw',type=Path,default=ROOT/'data/raw'); p.add_argument('--docs',type=Path,default=ROOT/'docs'); p.add_argument('--seed',type=int,default=20261201); a=p.parse_args(); inject(a.clean,a.raw,a.docs,a.seed)
