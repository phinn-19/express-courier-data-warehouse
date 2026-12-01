SELECT i.source_table,i._raw_row_id,i.error_code FROM {{ ref('dq_impact') }} i
WHERE i.scope_from_local>=i.scope_to_exclusive_local
OR (i.field_name IN ('employee_id','shift_id','standard_tasks_per_hour','actual_start_at','actual_end_at') AND i.affected_questions<>N'Q6')
OR (i.source_table='employee_shifts' AND i.field_name='employee_id' AND DATEDIFF(DAY,i.scope_from_local,i.scope_to_exclusive_local)<>1)
UNION ALL
SELECT i.source_table,i._raw_row_id,i.error_code FROM {{ ref('dq_impact') }} i JOIN {{ ref('dq_visit_context') }} v ON v.visit_id=i.visit_id
WHERE i.source_table='hub_events' AND i.error_code='VISIT_CHRONOLOGY' AND v.in_count=1 AND v.in_at IS NOT NULL AND i.scope_from_local<>v.in_at
