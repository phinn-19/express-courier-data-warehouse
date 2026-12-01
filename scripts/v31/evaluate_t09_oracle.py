"""Independent POST-TRANSFORM evaluation. NEVER imported by Transform or its runner.

The error journal is used only to score already-built Staging, never to alter it.
"""
from __future__ import annotations
import csv
import io
import json
from pathlib import Path
import zipfile
from collections import Counter
from datetime import datetime,timezone
from decimal import Decimal
from environment import ROOT,connect
from raw_source import DEFAULT_ARCHIVE,TABLES
from t09_support import EVIDENCE,rows,dump
from staging_contract import sql_type

def reference_compare(c,z):
    """Stream clean CSV and already-built SQL independently; never write repairs."""
    report={}
    for t,spec in TABLES.items():
        cols=list(spec['columns'])
        select=','.join('['+x+']' for x in cols)
        status=','.join('[_q_'+x+']' for x in cols)
        cursor=c.cursor().execute(f'SELECT _source_record_number,{select},{status} FROM stg.stg_{t} ORDER BY _source_record_number')
        stats={'clean_rows':0,'staging_rows_compared':0,'missing_clean_ordinals':0,'differing_cells':0,'null_error_cells':0,'unexpected_changes':0,'examples':[]}
        current=cursor.fetchone()
        with z.open('ExpressCourierDW_v3_1_data/data/reference_clean/'+spec['filename']) as binary:
            source=csv.DictReader(io.TextIOWrapper(binary,encoding='utf-8-sig',newline=''))
            for number,clean in enumerate(source,1):
                stats['clean_rows']+=1
                if current is None or current[0]>number:
                    stats['missing_clean_ordinals']+=1;continue
                if current[0]!=number:raise RuntimeError('STAGING_ORDINAL_NOT_IN_CLEAN_REFERENCE: '+t)
                stats['staging_rows_compared']+=1
                for i,col in enumerate(cols):
                    text=clean[col];typ=sql_type(col)
                    if text=='': expected=None
                    elif typ=='DATE':expected=datetime.strptime(text,'%Y-%m-%d').date()
                    elif typ.startswith('DATETIME'):expected=datetime.strptime(text,'%Y-%m-%d %H:%M:%S')
                    elif typ.startswith('DECIMAL'):expected=Decimal(text)
                    elif typ in ('INT','BIGINT'):expected=int(text)
                    else:expected=text
                    actual=current[1+i];quality=current[1+len(cols)+i]
                    if actual!=expected:
                        stats['differing_cells']+=1
                        justified=actual is None and quality=='ERROR'
                        stats['null_error_cells']+=int(justified);stats['unexpected_changes']+=int(not justified)
                        if len(stats['examples'])<3:stats['examples'].append({'source_record_number':number,'field':col,'clean_reference_value':str(expected),'staging_value':str(actual),'quality':quality})
                current=cursor.fetchone()
        if current is not None:raise RuntimeError('EXTRA_STAGING_ORDINAL: '+t)
        report[t]=stats
        print('Reference comparison',t,stats['differing_cells'],'different cells; unexpected',stats['unexpected_changes'],flush=True)
    return report

def evaluate(*,compare_reference=False):
    latest=Path(json.loads((EVIDENCE/'latest.json').read_text(encoding='utf-8'))['path'])
    build=json.loads((latest/'run.json').read_text(encoding='utf-8'))
    if build['status']!='SUCCESS':raise RuntimeError('SUCCESSFUL_TRANSFORM_REQUIRED_BEFORE_ORACLE_EVALUATION')
    with connect() as c:
        if c.cursor().execute("SELECT COUNT_BIG(*) FROM audit.TransformRun WHERE status='RUNNING'").fetchval():
            raise RuntimeError('ORACLE_EVALUATION_REFUSED_DURING_TRANSFORM')
        published=c.cursor().execute("SELECT run_id FROM audit.TransformPublication WHERE channel='T09'").fetchval()
        if str(published).lower()!=build['run_id']:raise RuntimeError('VALIDATED_PUBLICATION_REQUIRED')
    # This is intentionally the only T09 code path that opens the journal.
    with zipfile.ZipFile(DEFAULT_ARCHIVE) as z:
        entries=list(csv.DictReader(io.StringIO(z.read('ExpressCourierDW_v3_1_data/docs/injected_errors.csv').decode('utf-8-sig'))))
    scores=Counter();undetected=[];examples=[]
    reference=None
    with connect() as c:
        if compare_reference:
            with zipfile.ZipFile(DEFAULT_ARCHIVE) as z:reference=reference_compare(c,z)
        issues=rows(c,'''SELECT source_table,_source_record_number,error_code,field_name,source_value,final_disposition FROM audit.dq_issue''')
        indexed={}
        for i in issues:indexed.setdefault((i['source_table'],int(i['_source_record_number'])),[]).append(i)
        duplicate_groups=set()
        for t in TABLES:
            for row in rows(c,f'''SELECT DISTINCT original._source_record_number FROM transform.nrm_{t} original
JOIN transform.nrm_{t} dup ON dup._row_sha256=original._row_sha256 AND dup._duplicate_rank>1
JOIN audit.dq_issue i ON i.source_table=N'{t}' AND i._raw_row_id=dup._raw_row_id AND i.error_code=N'EXACT_DUPLICATE' '''):
                duplicate_groups.add((t,int(row['_source_record_number'])))
        for e in entries:
            t=e['table_name'].removesuffix('.csv');number=int(e['source_row_number'])-1
            found=indexed.get((t,number),[])
            kind=e['error_type'];field=e['column_name']
            if kind=='DUPLICATE':ok=(t,number) in duplicate_groups
            elif kind in ('WHITESPACE','CASE_VARIANT','ALT_DATE','ALT_TIMESTAMP'):
                ok=any(i['field_name']==field and i['error_code']=='NORMALIZED' for i in found)
            else:ok=any(i['field_name']==field and i['error_code'] not in ('NORMALIZED','EXACT_DUPLICATE') for i in found)
            scores[(kind,'detected' if ok else 'undetected')]+=1
            if not ok:undetected.append({k:v for k,v in e.items() if k!='clean_value'})
            if len(examples)<15 and ok:examples.append({'table':t,'source_record_number':number,'injected_type':kind,'audit_codes':[i['error_code'] for i in found]})
    result={'status':'PASS' if not undetected else 'PARTIAL','purpose':'independent detection evaluation only; no SQL or dataset writes',
            'evaluated_at_utc':datetime.now(timezone.utc).isoformat(),
            'evaluated_build':str(latest),'total_injected_entries':len(entries),
            'scores':{kind:{status:scores[(kind,status)] for status in ('detected','undetected')} for kind in sorted({k[0] for k in scores})},
            'undetected':undetected,'examples':examples,
            'note':'Issue counts differ from injected-entry counts because records can have multiple errors and relational impacts.'}
    if reference is not None:
        result['independent_reference_comparison']=reference
        if any(s['unexpected_changes'] for s in reference.values()):result['status']='FAIL'
    dump(EVIDENCE/'oracle_evaluation.json',result)
    stamp=datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f')
    dump(EVIDENCE/('oracle_evaluation_'+stamp+'_'+build['run_id'][:8]+'.json'),result)
    print(result['status'],len(entries)-len(undetected),'/',len(entries),'injected entries detected')
    return result

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--compare-reference',action='store_true');a=p.parse_args()
    evaluate(compare_reference=a.compare_reference)
