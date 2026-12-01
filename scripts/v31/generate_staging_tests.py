"""Independent dbt invariants for T09 retained data and audit reconciliation."""
from generate_staging import write, ref
from raw_source import TABLES
from staging_contract import KEYS, sql_type

def main():
    for t in TABLES:
        keys=','.join('['+c+']' for c in KEYS[t])
        missing=' OR '.join(f'[{c}] IS NULL' for c in KEYS[t])
        write('tests/t09_grain_'+t+'.sql',f'''SELECT {keys},COUNT_BIG(*) n FROM {ref('stg_'+t)} GROUP BY {keys} HAVING COUNT_BIG(*)>1 OR {missing}''')
        write('tests/t09_reconcile_'+t+'.sql',f'''SELECT N'{t}' source_table FROM (SELECT COUNT_BIG(*) n FROM {{{{ v31_snapshot_source('{t}') }}}} r) raw_count
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {ref('stg_'+t)}) kept
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {ref('nrm_'+t)} WHERE _base_disposition='DUPLICATE') dup
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {ref('rejected_rows')} WHERE source_table=N'{t}') quarantined
WHERE raw_count.n<>kept.n+dup.n+quarantined.n''')
        write('tests/t09_snapshot_'+t+'.sql',f'''SELECT _raw_row_id FROM {ref('stg_'+t)} WHERE _snapshot_id<>{{{{ v31_uuid(var('t09_snapshot_id')) }}}}
OR _dataset_version<>'{{{{ var("t09_dataset_version") }}}}' OR _processing_version<>'{{{{ var("t09_processing_version") }}}}'
OR _run_id<>{{{{ v31_uuid(var('t09_run_id')) }}}}''')
    expected=[]
    for t,s in TABLES.items():
        for c in s['columns']:
            typ=sql_type(c).lower();name=typ.split('(')[0]
            scale=3 if typ=='decimal(12,3)' else 4 if typ=='decimal(18,4)' else 0
            expected.append(f"(N'stg_{t}',N'{c}',N'{name}',{scale})")
    write('tests/t09_types.sql',f'''SELECT e.* FROM (VALUES {','.join(expected)}) e(table_name,column_name,type_name,scale)
LEFT JOIN sys.schemas s ON s.name=N'stg' LEFT JOIN sys.tables t ON t.schema_id=s.schema_id AND t.name=e.table_name
LEFT JOIN sys.columns c ON c.object_id=t.object_id AND c.name=e.column_name
LEFT JOIN sys.types ty ON ty.user_type_id=c.user_type_id WHERE ty.name IS NULL OR ty.name<>e.type_name OR (e.type_name IN ('datetime2','decimal') AND c.scale<>e.scale)''')
    write('tests/t09_audit_unique.sql',f'''SELECT source_table,_raw_row_id,error_code,field_name,COUNT_BIG(*) n FROM {ref('dq_issue')}
GROUP BY source_table,_raw_row_id,error_code,field_name HAVING COUNT_BIG(*)<>1''')
    write('tests/t09_disposition_unique.sql',f'''SELECT source_table,_raw_row_id FROM {ref('dq_issue')} GROUP BY source_table,_raw_row_id HAVING COUNT(DISTINCT final_disposition)>1''')
    write('tests/t09_safe_fields.sql',f'''SELECT shipment_id record_id,N'weight' [rule_name] FROM {ref('stg_shipments')} WHERE weight_kg<=0
UNION ALL SELECT event_id,N'out timestamp' FROM {ref('stg_hub_events')} e WHERE EXISTS(SELECT 1 FROM {ref('dq_issue')} i WHERE i.source_table=N'hub_events' AND i._raw_row_id=e._raw_row_id AND i.field_name=N'event_at' AND i.action='NULL_FIELD') AND e.event_at IS NOT NULL
UNION ALL SELECT shipment_id,N'unknown service' FROM {ref('stg_shipments')} WHERE service_id IS NOT NULL AND NOT EXISTS(SELECT 1 FROM {ref('stg_services')} s WHERE s.service_id=stg_shipments.service_id)''')
    write('tests/t09_null_semantics.sql',f'''SELECT shift_id record_id FROM {ref('stg_employee_shifts')} WHERE
(shift_status='OFF' AND (_q_actual_start_at<>'NOT_APPLICABLE' OR _q_planned_start_at<>'NOT_APPLICABLE'))
OR (shift_status='ABSENT' AND _q_actual_start_at<>'NOT_APPLICABLE')
UNION ALL SELECT delivery_task_id FROM {ref('stg_delivery_tasks')} WHERE
(task_status='PENDING' AND outcome_at IS NULL AND _q_outcome_at<>'NOT_OCCURRED')
OR (task_status='COMPLETED' AND outcome_at IS NULL AND _q_outcome_at<>'ERROR')''')
    write('tests/t09_future_ready.sql',f'''WITH expected AS (
SELECT N'delivery_tasks' t,delivery_task_id id,ready_at FROM {ref('nrm_delivery_tasks')} WHERE _base_disposition='KEEP' AND ready_at>=CONVERT(DATETIME2(0),'2026-01-01',23)
UNION ALL SELECT N'return_tasks',return_task_id,ready_at FROM {ref('nrm_return_tasks')} WHERE _base_disposition='KEEP' AND ready_at>=CONVERT(DATETIME2(0),'2026-01-01',23)
UNION ALL SELECT N'transfer_tasks',transfer_task_id,ready_at FROM {ref('nrm_transfer_tasks')} WHERE _base_disposition='KEEP' AND ready_at>=CONVERT(DATETIME2(0),'2026-01-01',23)), actual AS (
SELECT N'delivery_tasks' t,delivery_task_id id,ready_at FROM {ref('stg_delivery_tasks')}
UNION ALL SELECT N'return_tasks',return_task_id,ready_at FROM {ref('stg_return_tasks')}
UNION ALL SELECT N'transfer_tasks',transfer_task_id,ready_at FROM {ref('stg_transfer_tasks')})
SELECT e.* FROM expected e LEFT JOIN actual a ON a.t=e.t AND a.id=e.id AND a.ready_at=e.ready_at WHERE a.id IS NULL''')
    write('tests/t09_explicit_date_formats.sql', '''WITH samples AS (
SELECT N'03/04/2025 08:09:10' raw_value,CONVERT(DATETIME2(0),'2025-04-03 08:09:10',120) expected
UNION ALL SELECT N'2025-04-03 08:09:10',CONVERT(DATETIME2(0),'2025-04-03 08:09:10',120)
UNION ALL SELECT N'2025-13-40 25:61:00',NULL
UNION ALL SELECT N'04/13/2025 08:09:10',NULL
UNION ALL SELECT N'2025-04-03T08:09:10+07:00',NULL), parsed AS (
SELECT *,{{ v31_local_datetime('raw_value') }} actual FROM samples)
SELECT * FROM parsed WHERE actual<>expected OR (actual IS NULL AND expected IS NOT NULL) OR (actual IS NOT NULL AND expected IS NULL)''')
    write('tests/t09_conflict_fixture.sql', '''WITH fixture AS (
SELECT * FROM (VALUES (1,N'A',N'one','QUARANTINED'),(2,N'A',N'one','DUPLICATE'),
(3,N'A',N'two','QUARANTINED'),(4,NULL,N'no identity','QUARANTINED'),
(5,N'B',N'valid','KEEP'),(6,N'C',N'equal','KEEP'),(7,N'C',N'equal','DUPLICATE')) f(_raw_row_id,id,payload,expected)),
lexical AS (SELECT *,HASHBYTES('SHA2_256',CONCAT(id,N'|',payload)) fingerprint FROM fixture),
dedup AS (SELECT *,ROW_NUMBER() OVER(PARTITION BY fingerprint ORDER BY _raw_row_id) _duplicate_rank FROM lexical),
keyed AS (SELECT *,SUM(CASE WHEN _duplicate_rank=1 THEN 1 ELSE 0 END) OVER(PARTITION BY id) _key_versions FROM dedup),
classified AS (SELECT n.*,{{ v31_disposition(['id']) }} actual FROM keyed n)
SELECT * FROM classified WHERE actual<>expected''')
    write('tests/t09_area_name_unicode.sql', '''WITH samples AS (
SELECT N' tÊn  kHU vỰc 1 ' raw_value,N'Tên Khu Vực 1' expected
UNION ALL SELECT N'Khu Vực 2',N'Khu Vực 2'
UNION ALL SELECT NULL,NULL), parsed AS (
SELECT *,{{ v31_area_name('raw_value') }} actual FROM samples)
SELECT * FROM parsed WHERE actual<>expected COLLATE Latin1_General_100_BIN2
OR (actual IS NULL AND expected IS NOT NULL) OR (actual IS NOT NULL AND expected IS NULL)''')
    write('tests/t09_impact_scope.sql',f'''SELECT i.source_table,i._raw_row_id,i.error_code FROM {ref('dq_impact')} i
WHERE i.scope_from_local>=i.scope_to_exclusive_local
OR (i.field_name IN ('employee_id','shift_id','standard_tasks_per_hour','actual_start_at','actual_end_at') AND i.affected_questions<>N'Q6')
OR (i.source_table='employee_shifts' AND i.field_name='employee_id' AND DATEDIFF(DAY,i.scope_from_local,i.scope_to_exclusive_local)<>1)
UNION ALL
SELECT i.source_table,i._raw_row_id,i.error_code FROM {ref('dq_impact')} i JOIN {ref('dq_visit_context')} v ON v.visit_id=i.visit_id
WHERE i.source_table='hub_events' AND i.error_code='VISIT_CHRONOLOGY' AND v.in_count=1 AND v.in_at IS NOT NULL AND i.scope_from_local<>v.in_at''')
    print('Generated independent T09 dbt tests')

if __name__=='__main__':main()
