SELECT shift_id record_id FROM {{ ref('stg_employee_shifts') }} WHERE
(shift_status='OFF' AND (_q_actual_start_at<>'NOT_APPLICABLE' OR _q_planned_start_at<>'NOT_APPLICABLE'))
OR (shift_status='ABSENT' AND _q_actual_start_at<>'NOT_APPLICABLE')
UNION ALL SELECT delivery_task_id FROM {{ ref('stg_delivery_tasks') }} WHERE
(task_status='PENDING' AND outcome_at IS NULL AND _q_outcome_at<>'NOT_OCCURRED')
OR (task_status='COMPLETED' AND outcome_at IS NULL AND _q_outcome_at<>'ERROR')
