"""Run the four original generator/validator scripts inside a new directory."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--archive',type=Path,default=ROOT/'data/ExpressCourierDW_v3_1_data.zip')
    a=p.parse_args();out=a.output.resolve()
    if out.exists():raise SystemExit('Refuse to overwrite existing output')
    out.mkdir(parents=True)
    scripts=out/'scripts';scripts.mkdir()
    for f in (ROOT/'data/generator/scripts').glob('*.py'):shutil.copy2(f,scripts/f.name)
    clean=out/'data/reference_clean';raw=out/'data/raw';docs=out/'docs'
    commands=[
        ['generate_data.py','--out',str(clean),'--seed','20261130'],
        ['validate_data.py','--clean',str(clean),'--report',str(docs/'validation_results.json')],
        ['inject_dirty_data.py','--clean',str(clean),'--raw',str(raw),'--docs',str(docs),'--seed','20261201'],
        ['validate_dirty_data.py'],
    ]
    for command in commands:
        print('Running original '+command[0],flush=True)
        subprocess.run([sys.executable,'-B',str(scripts/command[0]),*command[1:]],cwd=out,check=True)
    comparison={}
    with zipfile.ZipFile(a.archive) as z:
        for folder in ['raw','reference_clean']:
            official=json.loads(z.read(f'ExpressCourierDW_v3_1_data/data/{folder}/manifest.json'))
            checks={}
            for name,meta in official['files'].items():
                h=hashlib.sha256((out/'data'/folder/name).read_bytes()).hexdigest()
                checks[name]=h==meta['sha256']
            comparison[folder]=checks
    report=dict(status='PASS' if all(all(x.values()) for x in comparison.values()) else 'FAIL',comparison=comparison,
                note='Generated output never replaces the canonical official archive')
    (out/'generation_comparison.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,indent=2))
    if report['status']!='PASS':raise SystemExit(1)

if __name__=='__main__':main()
