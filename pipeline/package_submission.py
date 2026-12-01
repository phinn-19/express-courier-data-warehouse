"""Create the fallback ZIP outside this package, excluding local runtime outputs."""
from pathlib import Path
import argparse
import csv
import datetime
import hashlib
import json
import zipfile

ROOT=Path(__file__).resolve().parents[1]
SKIP={'.git','.venv','.venv-dbt','__pycache__','.pytest_cache','.qa','target','logs','dbt_packages'}

def digest(stream):
    h=hashlib.sha256()
    for b in iter(lambda:stream.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    out=a.output.resolve()
    receipt=Path(str(out)+'.receipt.json')
    if out==ROOT or ROOT in out.parents:raise SystemExit('ZIP output must be outside package root')
    if out.exists() or receipt.exists():raise SystemExit('Refuse to overwrite an existing ZIP or receipt')
    out.parent.mkdir(parents=True,exist_ok=True)
    files=[]
    for f in sorted(ROOT.rglob('*')):
        if not f.is_file():continue
        rel=f.relative_to(ROOT)
        if rel.as_posix()=='config/rebuild.local.json':continue
        if any(n in SKIP for n in rel.parts) or rel.parts[:2]==('evidence','runs'):continue
        if rel.parts[:3] in [('data','generator','data'),('data','generator','docs')]:continue
        if f.name in {'profiles.yml','.user.yml'} or (f.name.startswith('.env') and f.name!='.env.example'):continue
        if f.suffix.lower() in {'.pyc','.bak','.mdf','.ldf','.pem','.key','.p8','.log'}:continue
        files.append(f)
    manifest=ROOT/'evidence/audit/package_manifest.csv';manifest.parent.mkdir(parents=True,exist_ok=True)
    rows=[]
    for f in files:
        if f==manifest:continue
        with f.open('rb') as stream:h=digest(stream)
        rows.append(dict(path=f.relative_to(ROOT).as_posix(),bytes=f.stat().st_size,sha256=h))
    with manifest.open('w',encoding='utf-8-sig',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=['path','bytes','sha256']);w.writeheader();w.writerows(rows)
    if manifest not in files:files.append(manifest)
    with zipfile.ZipFile(out,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for f in files:
            name=ROOT.name+'/'+f.relative_to(ROOT).as_posix()
            z.write(f,name,compress_type=zipfile.ZIP_STORED if f.suffix.lower() in {'.zip','.png','.woff2'} else zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        assert len(z.namelist())==len(files)
        forbidden=[n for n in z.namelist() if Path(n).name in {'profiles.yml','.user.yml','rebuild.local.json'} or (Path(n).name.startswith('.env') and Path(n).name!='.env.example')]
        assert not forbidden,forbidden
        for row in rows:
            with z.open(ROOT.name+'/'+row['path']) as stream:assert digest(stream)==row['sha256'],row['path']
            assert z.getinfo(ROOT.name+'/'+row['path']).file_size==row['bytes']
    with out.open('rb') as f:
        checksum=digest(f)
    result=dict(file=out.name,bytes=out.stat().st_size,sha256=checksum,files=len(files),zip_crc='PASS',manifest_file_sha256='PASS (manifest excludes itself)',forbidden_configuration_files=[],created_at=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).isoformat(),source_directory=ROOT.name)
    with receipt.open('x',encoding='utf-8') as stream:json.dump(result,stream,ensure_ascii=False,indent=2);stream.write('\n')
    print(f'ZIP PASS: {len(files)} files; {out.stat().st_size} bytes; SHA256={checksum}; {out}; receipt={receipt.name}')

if __name__=='__main__':main()
