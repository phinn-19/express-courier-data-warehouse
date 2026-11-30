"""Run on Windows next to SQL Server; DATABASE_URL is external Render PG URL."""
import argparse,os,time,hashlib,json
from store import read_local,publish
from engine import REGISTRY
p=argparse.ArgumentParser();p.add_argument('--watch',type=int,default=0,help='Interval seconds, >=60');args=p.parse_args()
if not os.environ.get('DATABASE_URL'):raise SystemExit('Set DATABASE_URL to external cloud PostgreSQL connection URL')
last=None
while True:
    try:
        data=read_local(REGISTRY,strict=True);digest=hashlib.sha256(json.dumps([data['views'],data.get('binding'),data.get('cutoff_summary')],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        changed=digest!=last
        # A successful read is also a source heartbeat, even when business values are unchanged.
        publish(data);last=digest
        print('SYNC PASS' if changed else 'HEARTBEAT PASS',data['synced_at'],{k:len(v['rows']) for k,v in data['views'].items()},flush=True)
    except Exception as e:
        print('SYNC FAILED:',type(e).__name__,'— kiểm tra kết nối/cột/grain; giữ snapshot trước đó',flush=True)
        if not args.watch:raise SystemExit(1)
    if not args.watch:break
    time.sleep(max(60,args.watch))
