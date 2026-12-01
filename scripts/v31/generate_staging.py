"""Generate reviewable dbt SQL from the T09 contract (not from data or error oracles)."""
from __future__ import annotations
import json
from environment import ROOT
from raw_source import TABLES
from staging_contract import KEYS, DOMAINS, NUMERIC, REFS, sql_type, null_reason, positive

BASE=ROOT/'dbt/v3_1'

def write(path, value):
    p=BASE/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(value+'\n',encoding='utf-8')

def ref(name): return "{{ ref('"+name+"') }}"

def config(schema, materialized='table', post=None):
    return "{{ config(materialized='"+materialized+"', schema='"+schema+"', pre_hook=v31_transform_guard(),"+ (" post_hook="+repr(post)+"," if post else '')+" as_columnstore=false) }}\n"

def normalization(t,s):
    cols=list(s['columns']); key=KEYS[t]
    text=[];typed=[];normal=[]
    for c in cols:
        clean="{{ v31_text('r.["+c+"]') }}"
        text.append(f'{clean} AS [_src_{c}]')
        typ=sql_type(c);x=f'x.[_src_{c}]'
        if typ.startswith('DATE'):
            v="{{ v31_local_datetime('"+x+"', "+('true' if typ=='DATE' else 'false')+") }}"
        elif c in NUMERIC: v=f'TRY_CONVERT({typ},{x})'
        elif c=='area_name': v="{{ v31_area_name('"+x+"') }}"
        elif c.endswith('_name'): v=x
        else: v=f'UPPER({x})'
        typed.append(f'{v} AS [{c}]')
        # Track lexical changes, not legitimate empty-to-NULL lifecycle fields.
        canon=f'CONVERT(NVARCHAR(64),n.[{c}],'+('23' if typ=='DATE' else '120')+')' if typ.startswith('DATE') else f'n.[{c}]'
        if c in NUMERIC: canon=x.replace('x.','n.')
        normal.append(f"(r.[{c}]<>COALESCE(CONVERT(NVARCHAR(256),{canon}),N'') COLLATE Latin1_General_100_BIN2 OR DATALENGTH(r.[{c}])<>DATALENGTH(COALESCE(CONVERT(NVARCHAR(256),{canon}),N'')))")
    keylist=','.join(f'[{c}]' for c in key)
    missing=' OR '.join(f'n.[{c}] IS NULL' for c in key)
    index=f'CREATE UNIQUE CLUSTERED INDEX IX_nrm_{t}_row ON {{{{ this }}}} (_raw_row_id); CREATE INDEX IX_nrm_{t}_key ON {{{{ this }}}} ({keylist});'
    return config('transform',post=index)+f'''WITH lexical AS (
SELECT r.*, {','.join(text)}, ROW_NUMBER() OVER(PARTITION BY r._row_sha256 ORDER BY r._source_record_number) AS _duplicate_rank
FROM {{{{ v31_snapshot_source('{t}') }}}} r
), typed AS (
SELECT {','.join('x.['+c+']' for c in ['_raw_row_id','_snapshot_id','_source_file_id','_source_record_number','_source_row_number','_batch_id','_row_sha256','_loaded_at_utc','_duplicate_rank'])},
 {','.join('x.[_src_'+c+']' for c in cols)}, {','.join(typed)} FROM lexical x
), keyed AS (
SELECT n.*, SUM(CASE WHEN _duplicate_rank=1 THEN 1 ELSE 0 END) OVER(PARTITION BY {keylist}) AS _key_versions FROM typed n
)
SELECT n.*, {{{{ v31_disposition({key!r}) }}}} _base_disposition,
CONVERT(BIT,CASE WHEN {' OR '.join(normal)} THEN 1 ELSE 0 END) _normalized
FROM keyed n JOIN {{{{ v31_snapshot_source('{t}') }}}} r ON r._raw_row_id=n._raw_row_id
'''

def local_issues(t,s):
    # One scan per table with VALUES: one record can emit many independent issues.
    rules=[];joins=[]
    def add(code,c,condition,action='NULL_FIELD',rule=None):
        rules.append((code,c,condition,action,rule or code))
    for c in s['columns']:
        null=null_reason(t,c);typ=sql_type(c)
        add('MISSING_REQUIRED',c,f'n.[_src_{c}] IS NULL AND ({null})=\'VALID\'')
        if c in NUMERIC or typ.startswith('DATE'):
            add('INVALID_TYPE',c,f'n.[_src_{c}] IS NOT NULL AND n.[{c}] IS NULL')
        if c in NUMERIC:
            test='<=0' if positive(c) else '<0'
            add('OUT_OF_DOMAIN',c,f'n.[{c}]{test}')
        if c=='attempt_no':add('ATTEMPT_RANGE',c,'n.attempt_no>3')
        if c in DOMAINS:
            values=','.join("N'"+d+"'" for d in DOMAINS[c]);add('INVALID_CODE',c,f'n.[{c}] IS NOT NULL AND n.[{c}] NOT IN ({values})')
        if c in REFS and REFS[c][0]!=t:
            target,k=REFS[c];alias='fk_'+c
            joins.append(f"LEFT JOIN {ref('nrm_'+target)} {alias} ON {alias}.[{k}]=n.[{c}] AND {alias}._base_disposition='KEEP'")
            add('UNRESOLVED_REFERENCE',c,f'n.[{c}] IS NOT NULL AND {alias}._raw_row_id IS NULL',rule=f'{c} references retained {target}.{k}')
        if null!="'VALID'":
            add('UNEXPECTED_VALUE',c,f"n.[_src_{c}] IS NOT NULL AND ({null})<>'VALID'",'FLAG_ONLY','value supplied for not-applicable/not-occurred field')
        # Audit actual transformations too, preserving exact original strings below.
        if c in NUMERIC:changed=f'DATALENGTH(r.[{c}])<>DATALENGTH(n.[_src_{c}])'
        else:
            canonical=f'CONVERT(NVARCHAR(64),n.[{c}],'+('23' if typ=='DATE' else '120')+')' if typ.startswith('DATE') else f'n.[{c}]'
            changed=f"(r.[{c}]<>CONVERT(NVARCHAR(256),{canonical}) COLLATE Latin1_General_100_BIN2 OR DATALENGTH(r.[{c}])<>DATALENGTH(CONVERT(NVARCHAR(256),{canonical})))"
        add('NORMALIZED',c,f'n.[{c}] IS NOT NULL AND {changed}','NORMALIZE')
    add('EXACT_DUPLICATE','_row', 'n._duplicate_rank>1','DROP_DUPLICATE','all source business values have identical SHA256; keep earliest ordinal')
    add('BUSINESS_KEY_CONFLICT','_key',"n._duplicate_rank=1 AND n._key_versions>1 AND "+' AND '.join(f'n.[{c}] IS NOT NULL' for c in KEYS[t]),'QUARANTINE','same normalized key, different source payload; no arbitrary winner')
    for c in KEYS[t]:
        add('MISSING_IDENTITY',c,f'n.[{c}] IS NULL AND n._duplicate_rank=1','QUARANTINE')
    values=[]
    for code,c,condition,action,rule in rules:
        source=f'r.[{c}]' if c in s['columns'] else "CONVERT(NVARCHAR(256),n._row_sha256,2)"
        values.append(f"(N'{code}',N'{c}',CONVERT(NVARCHAR(256),{source}),N'{action}',N'{rule.replace(chr(39),chr(39)*2)}',CASE WHEN {condition} THEN 1 ELSE 0 END)")
    return config('transform')+f'''SELECT CONVERT(NVARCHAR(64),N'{t}') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
v.error_code,v.field_name,v.source_value,v.action,v.rule_description,
CONVERT(VARCHAR(16),n._base_disposition) base_disposition
FROM {ref('nrm_'+t)} n JOIN {{{{ v31_snapshot_source('{t}') }}}} r ON r._raw_row_id=n._raw_row_id
{' '.join(joins)}
CROSS APPLY (VALUES {','.join(values)}) v(error_code,field_name,source_value,action,rule_description,failed)
WHERE v.failed=1
'''

def staging(t,s):
    fields=[]
    for c in s['columns']:
        null=null_reason(t,c)
        bad=f"MAX(CASE WHEN i.field_name=N'{c}' AND i.action IN ('NULL_FIELD','FLAG_ONLY') THEN 1 ELSE 0 END)"
        fields.append(f'{bad} AS [bad_{c}]')
        fields.append(f"MAX(CASE WHEN i.field_name=N'{c}' AND i.action='NULL_FIELD' THEN 1 ELSE 0 END) AS [null_{c}]")
    select=[]
    for c in s['columns']:
        null=null_reason(t,c)
        select.append(f'CASE WHEN q.[null_{c}]=1 THEN CONVERT({sql_type(c)},NULL) ELSE n.[{c}] END [{c}]')
        select.append(f"CONVERT(VARCHAR(16),CASE WHEN q.[bad_{c}]=1 THEN 'ERROR' WHEN n.[{c}] IS NULL THEN ({null}) ELSE 'VALID' END) [_q_{c}]")
    keys=','.join('['+c+']' for c in KEYS[t]);post=f'CREATE UNIQUE CLUSTERED INDEX IX_stg_{t}_key ON {{{{ this }}}} ({keys});'
    return config('stg',post=post)+f'''WITH q AS (
SELECT i._raw_row_id,COUNT_BIG(*) _issue_count,
SUM(CASE WHEN i.action IN ('NULL_FIELD','FLAG_ONLY') THEN 1 ELSE 0 END) _invalid_count,
STRING_AGG(CONVERT(NVARCHAR(MAX),i.error_code+':'+i.field_name),N';') WITHIN GROUP (ORDER BY i.error_code,i.field_name) _issue_codes,
{','.join(fields)} FROM {ref('dq_issue')} i WHERE i.source_table=N'{t}' GROUP BY i._raw_row_id
)
SELECT {','.join(select)},n._raw_row_id,n._snapshot_id,n._source_file_id,n._source_record_number,n._source_row_number,n._batch_id,n._loaded_at_utc,
CONVERT(UNIQUEIDENTIFIER,'{{{{ var("t09_run_id") }}}}') _run_id,
CONVERT(CHAR(64),'{{{{ var("t09_processing_version") }}}}') _processing_version,
CONVERT(CHAR(64),'{{{{ var("t09_dataset_version") }}}}') _dataset_version,
CONVERT(VARCHAR(24),CASE WHEN COALESCE(q._invalid_count,0)>0 THEN 'RETAINED_INVALID' WHEN n._normalized=1 THEN 'NORMALIZED' ELSE 'VALID' END) _quality_status,
COALESCE(q._issue_count,0) _issue_count,q._issue_codes
FROM {ref('nrm_'+t)} n LEFT JOIN q ON n._raw_row_id=q._raw_row_id
WHERE n._base_disposition='KEEP'
'''

def main():
    write('models/_sources.yml','version: 2\nsources:\n  - name: v31_raw\n    database: ExpressCourierDW_V3_1\n    schema: raw\n    description: "Physical history; access ONLY through v31_snapshot_source with immutable run UUID."\n    tables:\n'+''.join('      - name: '+t+'\n' for t in TABLES))
    for t,s in TABLES.items():
        write('models/normalize/nrm_'+t+'.sql',normalization(t,s))
        write('models/quality/dq_'+t+'.sql',local_issues(t,s))
        write('models/staging/stg_'+t+'.sql',staging(t,s))
    print('Generated 16 normalized, 16 local-quality, 16 Staging models and sources')

if __name__=='__main__':main()
