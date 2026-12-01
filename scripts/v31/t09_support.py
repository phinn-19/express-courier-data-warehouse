"""Read-only evidence helpers for T09; writes always use the T07 guard."""
from __future__ import annotations
import hashlib
import json
import subprocess
from pathlib import Path
from environment import ROOT, connect
from accept_t08 import rows, legacy_catalog
from raw_source import TABLES

EVIDENCE = ROOT / 'logs/t09'

def dump(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str)+'\n', encoding='utf-8')

def file_state():
    names = subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard'], cwd=ROOT, text=True).splitlines()
    return {f: hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in names if (ROOT/f).is_file()}

def raw_state(c):
    return {t: rows(c, f'SELECT COUNT_BIG(*) n,MAX(_raw_row_id) mx,CHECKSUM_AGG(BINARY_CHECKSUM(*)) checksum FROM raw.[{t}]')[0] for t in TABLES}

def legacy_state(c):
    state = {}
    for db in ['ExpressCourierDW','ExpressCourierDW_Demo']:
        c.cursor().execute('USE ['+db+']')
        state[db] = legacy_catalog(c)
    c.cursor().execute('USE [ExpressCourierDW_V3_1]')
    return state

def baseline():
    EVIDENCE.mkdir(exist_ok=True)
    p = EVIDENCE/'baseline.json'
    if p.exists():
        raise RuntimeError('BASELINE_ALREADY_EXISTS')
    with connect() as c:
        state = {'files': file_state(), 'raw': raw_state(c), 'legacy': legacy_state(c)}
        state['snapshots'] = rows(c, 'SELECT * FROM audit.RawSnapshot')
        state['active'] = rows(c, 'SELECT * FROM audit.RawActiveSnapshot')
    dump(p, state)
    print('Baseline saved:', len(state['files']), 'files; raw/legacy SQL metadata captured')

if __name__ == '__main__':
    baseline()
