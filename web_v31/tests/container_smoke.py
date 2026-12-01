"""Pipe into python in the built Linux image; all network access stays in loopback."""
import os,subprocess,time,json,urllib.request,pathlib,hashlib
os.environ['PORT']='10123'
os.environ['DATABASE_URL']='postgresql://test@127.0.0.1:9/test'
server=subprocess.Popen(['sh','-c','uvicorn app:app --host 0.0.0.0 --port ${PORT:-10000}'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
checks=[]
try:
    for attempt in range(60):
        try:
            urllib.request.urlopen('http://127.0.0.1:10123/',timeout=1).close();break
        except Exception:time.sleep(.1)
    for path in ['/','/api/health','/api/metadata','/static/app.js','/static/vendor/echarts.min.js']:
        with urllib.request.urlopen('http://127.0.0.1:10123'+path,timeout=3) as response:
            value=response.read();checks.append({'path':path,'status':response.status,'bytes':len(value)})
    assert all(c['status']==200 for c in checks)
    assert not any(pathlib.Path(p).exists() for p in ('.qa','tests','.env'))
    print(json.dumps({'checks':checks,'passed':len(checks),'total':len(checks),'PORT':10123,'no_database_startup':True,'test_assets_excluded':True,'app_js_sha256':hashlib.sha256(pathlib.Path('static/app.js').read_bytes()).hexdigest()}))
finally:
    server.terminate();server.wait(timeout=10)
