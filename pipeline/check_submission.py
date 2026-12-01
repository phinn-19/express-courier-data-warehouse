"""Offline checks. Never opens a SQL Server or PostgreSQL connection."""
from __future__ import annotations
import argparse
import ast
import hashlib
import importlib
import importlib.metadata
import json
from pathlib import Path
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SKIP = {'.venv','.venv-dbt','__pycache__','.pytest_cache','.qa','runs','target','logs','dbt_packages'}
SECRET_PATTERNS = {
    'private_key': re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----'),
    'github_token': re.compile(r'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})\b'),
    'aws_access_key': re.compile(r'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b'),
    'credential_uri': re.compile(r'(?i)postgres(?:ql)?://[^\s/:@]+:[^\s@]+@'),
    'literal_password': re.compile(r'''(?im)(?:password|pwd|DATABASE_URL)\s*[:=]\s*["'](?:[^"'\n]{8,})["']'''),
}

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

def text_file(p):
    data=p.read_bytes()
    return data.decode('utf-16' if data.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig')

def accepted():
    folder=ROOT/'evidence/accepted'
    origins=json.loads((folder/'ORIGINS.json').read_text(encoding='utf-8'))
    data={}
    for item in origins:
        p=ROOT/item['target']
        assert sha(p)==item['sha256'], 'Accepted evidence changed: '+item['target']
        x=json.loads(p.read_text(encoding='utf-8'))
        assert x['status']==item['status']
        data[item['label']]=x
    actual=data['t10c_replay']['after']
    dims=actual['dimensions']; facts=actual['facts']; cat=actual['catalog']
    assert len(dims)==12 and len(facts)==6
    assert len(cat['primary_keys'])==18 and len(cat['foreign_keys'])==48
    assert all(not any(row[2:]) for row in cat['foreign_keys'])
    counts={name:spec['rows'] for name,spec in facts.items()}
    assert sum(counts.values())==1289914
    assert len(data['t11']['views'])==9
    assert len({n.split('.')[0] for n in data['t11']['views']})==4
    for label,status in [('t10c','PASS_T10C_LOCAL_SCOPE'),('t11','PASS_T11_LOCAL_SCOPE'),('t12','PASS_T12_SQL_SCOPE'),('index','PASS_INDEX_BENCHMARK_KEPT')]:
        assert data[label]['status']==status
    return dict(dimensions=len(dims),facts=counts,total_fact_rows=sum(counts.values()),primary_keys=18,trusted_foreign_keys=48,marts=4,views=9,
                index_status=data['index']['status'],retained_indexes=data['index']['retained_indexes'])

def environment():
    assert sys.version_info[:2]==(3,12), 'Use Python 3.12'
    packages={}
    for name in ['pandas','pyodbc','fastapi','uvicorn','psycopg']:
        importlib.import_module(name)
        packages[name]=importlib.metadata.version(name)
    import pyodbc
    return dict(python=sys.version,packages=packages,odbc_drivers=pyodbc.drivers(),
                note='ODBC drivers are reported, not a live database connectivity check')

def scan_text(label, text, findings):
    for name,pattern in SECRET_PATTERNS.items():
        for match in pattern.finditer(text):
            # Programmatic environment lookups and documented placeholders are not credentials.
            value=match.group(0)
            if name=='literal_password' and any(t in value for t in ['os.environ','getenv','<','EXAMPLE','YOUR_','DATABASE_URL','password or API','passwords or API']): continue
            # Source expression PWD=' + escaped + ' is an assembled connection
            # option, not a literal password. Keep scanning real quoted values.
            if name=='literal_password' and re.search(r'''["']\s*\+\s*[A-Za-z_][A-Za-z0-9_]*\s*\+\s*["']''',value):continue
            findings.append(dict(path=label,kind=name,line=text.count('\n',0,match.start())+1))

def static():
    findings=[];compiled=[];large=[];excluded_local=[]
    for p in ROOT.rglob('*'):
        if not p.is_file() or any(n in SKIP for n in p.relative_to(ROOT).parts):continue
        rel=p.relative_to(ROOT).as_posix()
        # setup and the assessment legitimately create local configuration.
        # Scan the shippable file set, matching the ZIP packager exclusions.
        if p.name in {'profiles.yml','.user.yml'} or rel=='config/rebuild.local.json' or (p.name.startswith('.env') and p.name!='.env.example'):
            excluded_local.append(rel);continue
        assert p.stat().st_size<100*1024**2, 'GitHub file exceeds 100 MiB: '+rel
        if p.stat().st_size>50*1024**2:large.append(dict(path=rel,bytes=p.stat().st_size))
        if p.suffix=='.py':
            compile(p.read_text(encoding='utf-8-sig'),str(p),'exec');compiled.append(rel)
        if p.suffix.lower() in {'.py','.ps1','.md','.json','.yml','.yaml','.txt','.sql','.sqlplan','.xml','.svg','.js','.html','.css'}:
            scan_text(rel,text_file(p),findings)
    required=['scripts/03_Load_Raw_Idempotent_v2.py','sql/v3_1/T08_Raw.sql','sql/v3_1/T09_Audit.sql',
              'sql/v3_1/T10A_Dimensions.sql','sql/v3_1/T10A_LoadDimensions.sql','sql/v3_1/T10B1_HubVisit.sql',
              'config/v3_1/raw_contract.json','config/v3_1/t10a_contract.json','config/v3_1/dbt_project_t10.template',
              'dbt/dbt_project.yml','web_v31/app.py','web_v31/Dockerfile','web_v31/.dockerignore',
              'README.md','PROJECT_AUDIT.md','REPOSITORY_STRUCTURE.md','PIPELINE_RUNBOOK.md','SUBMISSION_READINESS.md',
              'setup.ps1','run_pipeline.ps1']
    for name in required:assert (ROOT/name).is_file(), 'Missing dependency: '+name
    contract=json.loads((ROOT/'config/v3_1/t10a_contract.json').read_text(encoding='utf-8'))
    assert sha(ROOT/'config/v3_1/dbt_project_t10.template')==contract['dbt_project_t10_sha256']
    assert sha(ROOT/'dbt/dbt_project.yml')==contract['dbt_project_t10_sha256']
    for n in ['guard.sql','generate_schema_name.sql']:
        assert sha(ROOT/'dbt/v3_1/macros'/n)==sha(ROOT/'dbt/v3_1_t10/macros'/n)
    digest=hashlib.sha256()
    paths=sorted((ROOT/'dbt/v3_1').rglob('*.sql'))+sorted((ROOT/'dbt/v3_1').rglob('*.yml'))+[ROOT/'scripts/v31/staging_contract.py']
    for p in paths:
        digest.update(p.relative_to(ROOT).as_posix().encode());digest.update(p.read_bytes())
    accepted_version=json.loads((ROOT/'docs/v3_1/T09_EVIDENCE_SUMMARY.json').read_text(encoding='utf-8-sig'))['binding']['processing_version']
    assert digest.hexdigest()==accepted_version, 'T09 processing fingerprint differs from accepted publication'
    assert len(list((ROOT/'sql/v3_1/t11').glob('*.sql')))==9
    assert not findings, 'Potential secrets (paths/kinds only): '+json.dumps(findings)
    return dict(compiled_python_files=len(compiled),required_dependencies=len(required),t09_processing_version=digest.hexdigest(),secret_scan='No high-confidence matches in shippable files; pattern scan is not a full security audit',excluded_local_configuration_files=excluded_local,large_files=large)

def archive_check(path):
    provenance=json.loads((ROOT/'data/ARCHIVE_PROVENANCE.json').read_text(encoding='utf-8'))
    assert sha(path)==provenance['sha256'], 'Official archive checksum mismatch'
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        findings=[]
        for n in z.namelist():
            if n.endswith(('.py','.md','.txt','.json','.yml','.yaml')):scan_text('archive!'+n,z.read(n).decode('utf-8-sig'),findings)
        assert not findings, json.dumps(findings)
        for folder in ['raw','reference_clean']:
            prefix='ExpressCourierDW_v3_1_data/data/'+folder+'/'
            manifest=json.loads(z.read(prefix+'manifest.json'))
            assert len(manifest['files'])==16
            for name,meta in manifest['files'].items():
                assert hashlib.sha256(z.read(prefix+name)).hexdigest()==meta['sha256'], 'CSV hash: '+folder+'/'+name
        for p in (ROOT/'data/generator/scripts').glob('*.py'):
            assert p.read_bytes()==z.read('ExpressCourierDW_v3_1_data/scripts/'+p.name)
    return dict(sha256=provenance['sha256'],raw_csv=16,reference_csv=16,generator='4 original scripts match archive bytes',zip_crc='PASS',csv_sha256='32/32 match manifests')

def delivery_extensions():
    readme=(ROOT/'README.md').read_text(encoding='utf-8')
    headings={re.sub(r'[^\w\s-]','',line[3:].strip().lower()).replace(' ','-') for line in readme.splitlines() if line.startswith('## ')}
    image_paths=re.findall(r'!\[[^\]]*\]\(([^)]+)\)',readme)
    for target in image_paths:
        assert not target.startswith(('http:','https:')), 'README image must be repository-local: '+target
        assert (ROOT/target).is_file(), 'Missing README image: '+target
    for target in re.findall(r'(?<!!)\[[^\]]*\]\(([^)]+)\)',readme):
        if target.startswith(('https:','http:','mailto:')):continue
        if target.startswith('#'):assert target[1:] in headings, 'Broken README navigation: '+target
        else:assert (ROOT/target.split('#')[0]).exists(), 'Broken README file link: '+target
    sources=json.loads((ROOT/'docs/images/badges/SOURCES.json').read_text(encoding='utf-8'))
    assert len(sources)==15
    for item in sources:
        p=ROOT/'docs/images/badges'/item['file']
        assert item['url'].startswith('https://img.shields.io/badge/') and sha(p)==item['sha256']
        ET.fromstring(p.read_bytes())
    schema=json.loads((ROOT/'docs/images/SCHEMA_SOURCES.json').read_text(encoding='utf-8'))
    assert (schema['dimensions'],schema['facts'],schema['foreign_keys'])==(12,6,48)
    prov=json.loads((ROOT/'evidence/index_plans/PROVENANCE.json').read_text(encoding='utf-8'))
    assert prov['benchmark_status']=='PASS_INDEX_BENCHMARK_KEPT' and len(prov['files'])==12
    for item in prov['files']:
        p=ROOT/'evidence/index_plans'/item['file'];assert sha(p)==item['sha256'];assert ET.fromstring(p.read_bytes()).tag.endswith('ShowPlanXML')
    benchmark=json.loads((ROOT/'evidence/accepted/INDEX_EVIDENCE.json').read_text(encoding='utf-8'))
    for query,c in benchmark['comparison'].items():
        row=next(line for line in readme.splitlines() if line.startswith('| '+query+' |'))
        assert all(str(n) in row for n in [c['client_before_ms'],c['client_after_ms'],c['reads_before'],c['reads_after']]), 'README benchmark mismatch: '+query
    for p in (ROOT/'sql/rebuild').glob('*.sql'):
        source=p.read_text(encoding='utf-8');assert ':On Error exit' in source
        assert 'DROP DATABASE' not in source.upper()
        targets=re.findall(r'(?:CREATE|ALTER)\s+DATABASE\s+\[([^]]+)\]',source,re.I)
        assert all(n=='ExpressCourierDW_V3_1_TEST' for n in targets)
    return dict(readme_local_images=len(image_paths),shields_badges_verified=15,execution_plans_verified=12,readme_links='PASS',benchmark_table='Matches accepted evidence',sql_provisioning='STATIC_TARGET_REVIEW_ONLY_NOT_EXECUTED')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--environment',action='store_true');p.add_argument('--indexes',action='store_true')
    p.add_argument('--archive',type=Path,default=ROOT/'data/ExpressCourierDW_v3_1_data.zip')
    a=p.parse_args()
    if a.environment:result=environment()
    elif a.indexes:result=accepted()
    else:result=dict(static=static(),accepted=accepted(),archive=archive_check(a.archive),delivery=delivery_extensions())
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
