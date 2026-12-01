{{ config(materialized='table', schema='transform', pre_hook=v31_t10_binding(), as_columnstore=false) }}
WITH activities AS (
 SELECT shift_id,trip_id activity_id,start_at,end_at,trip_duration_minutes minutes,CASE WHEN staff_link_valid_count=1 AND valid_trip_duration_count=1 THEN 1 ELSE 0 END valid FROM dw.fact_courier_trip
 UNION ALL
 SELECT shift_id,source_task_id,service_start_at,completed_at,CASE WHEN completed_at>=service_start_at THEN CONVERT(decimal(18,4),DATEDIFF_BIG(second,service_start_at,completed_at)/60.0) END,CASE WHEN staff_link_valid_count=1 AND completion_time_valid_count=1 AND completed_at>=service_start_at THEN 1 ELSE 0 END FROM dw.fact_task WHERE task_type='SORT' AND completed_task_count=1
), overlaps AS (
 SELECT *,MAX(end_at) OVER(PARTITION BY shift_id ORDER BY start_at,end_at,activity_id ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) prev_end FROM activities WHERE shift_id IS NOT NULL
), ag AS (
 SELECT shift_id,COUNT_BIG(*) n,SUM(minutes) minutes,SUM(CASE WHEN valid=1 AND (prev_end IS NULL OR prev_end<=start_at) THEN 0 ELSE 1 END) bad FROM overlaps GROUP BY shift_id
), task_ag AS (
 SELECT scope_shift_id shift_id,SUM(completed_task_count) completed,SUM(CASE WHEN completed_task_count=1 AND staff_link_valid_count<>1 THEN 1 ELSE 0 END) bad FROM dw.fact_task WHERE scope_shift_id IS NOT NULL GROUP BY scope_shift_id
), base AS (
 SELECT s.shift_id,s.shift_status,s.role role_code,s.hub_id,s.employee_id,
 CASE WHEN s._q_work_date='VALID' THEN s.work_date END work_date,CASE WHEN s._q_planned_start_at='VALID' THEN s.planned_start_at END planned_start_at, CASE WHEN s._q_planned_end_at='VALID' THEN s.planned_end_at END planned_end_at, CASE WHEN s._q_actual_start_at='VALID' THEN s.actual_start_at END actual_start_at, CASE WHEN s._q_actual_end_at='VALID' THEN s.actual_end_at END actual_end_at, CASE WHEN s._q_standard_tasks_per_hour='VALID' THEN s.standard_tasks_per_hour END standard_tasks_per_hour,
 CASE WHEN s._q_shift_status='VALID' AND s._q_work_date='VALID' AND s._q_hub_id='VALID' AND s._q_role='VALID' THEN 1 ELSE 0 END identity_valid,
 CASE WHEN s._q_employee_id='VALID' THEN 1 ELSE 0 END employee_valid,
 COALESCE(ag.n,0) activity_count,COALESCE(ag.bad,0) activity_bad,COALESCE(ag.minutes,0) activity_minutes,COALESCE(t.completed,0) task_completed,COALESCE(t.bad,0) task_bad
 FROM stg.stg_employee_shifts s LEFT JOIN ag ON s.shift_id COLLATE Latin1_General_100_BIN2=ag.shift_id COLLATE Latin1_General_100_BIN2 LEFT JOIN task_ag t ON s.shift_id COLLATE Latin1_General_100_BIN2=t.shift_id COLLATE Latin1_General_100_BIN2
), hours AS (
 SELECT *,CASE WHEN identity_valid=1 AND shift_status='OFF' THEN CONVERT(decimal(18,4),0) WHEN identity_valid=1 AND shift_status IN ('WORKED','ABSENT') AND planned_end_at>planned_start_at THEN CONVERT(decimal(18,4),DATEDIFF_BIG(second,planned_start_at,planned_end_at)/60.0) END planned_work_minutes,
 CASE WHEN identity_valid=1 AND shift_status IN ('OFF','ABSENT') THEN CONVERT(decimal(18,4),0) WHEN identity_valid=1 AND shift_status='WORKED' AND actual_end_at>actual_start_at THEN CONVERT(decimal(18,4),DATEDIFF_BIG(second,actual_start_at,actual_end_at)/60.0) END available_work_minutes FROM base
), metrics AS (
 SELECT *,CASE WHEN available_work_minutes IS NOT NULL AND employee_valid=1 AND activity_bad=0 AND activity_minutes<=available_work_minutes AND (shift_status='WORKED' OR (activity_count=0 AND task_completed=0)) THEN CONVERT(decimal(18,4),activity_minutes) END productive_minutes,
 CASE WHEN available_work_minutes>0 AND employee_valid=1 AND task_bad=0 AND activity_bad=0 AND activity_minutes<=available_work_minutes AND shift_status='WORKED' THEN 1 ELSE 0 END productivity_eligible_count
 FROM hours
)
SELECT b.shift_id AS [shift_id],
 COALESCE(dd.date_key,-1) AS [work_date_key],
 COALESCE(h.hub_key,-1) AS [hub_key],
 COALESCE(e.employee_key,-1) AS [employee_key],
 COALESCE(r.role_key,-1) AS [role_key],
 COALESCE(ss.shift_status_key,-1) AS [shift_status_key],
 b.planned_start_at AS [planned_start_at],
 b.planned_end_at AS [planned_end_at],
 b.actual_start_at AS [actual_start_at],
 b.actual_end_at AS [actual_end_at],
 b.shift_status AS [shift_status],
 b.role_code AS [role_code],
 b.standard_tasks_per_hour AS [standard_tasks_per_hour],
 1 AS [shift_count],
 CASE WHEN b.shift_status='ABSENT' THEN 1 ELSE 0 END AS [absent_shift_count],
 CASE WHEN b.shift_status='WORKED' THEN 1 ELSE 0 END AS [worked_shift_count],
 CASE WHEN b.planned_work_minutes IS NOT NULL THEN 1 ELSE 0 END AS [planned_shift_valid_count],
 CASE WHEN b.available_work_minutes IS NOT NULL THEN 1 ELSE 0 END AS [available_shift_valid_count],
 CASE WHEN b.productive_minutes IS NOT NULL THEN 1 ELSE 0 END AS [productive_shift_valid_count],
 CASE WHEN b.role_code<>'TRANSFER' AND b.standard_tasks_per_hour>0 AND b.available_work_minutes IS NOT NULL THEN 1 ELSE 0 END AS [standard_capacity_valid_count],
 b.productivity_eligible_count AS [productivity_eligible_count],
 CASE WHEN b.productivity_eligible_count=1 THEN b.task_completed END AS [completed_task_count_in_shift],
 CASE WHEN b.productivity_eligible_count=1 THEN 0 ELSE b.task_completed END AS [excluded_completed_task_count],
 b.planned_work_minutes AS [planned_work_minutes],
 b.available_work_minutes AS [available_work_minutes],
 b.productive_minutes AS [productive_minutes],
 CASE WHEN b.role_code<>'TRANSFER' AND b.standard_tasks_per_hour>0 AND b.available_work_minutes IS NOT NULL THEN CONVERT(decimal(18,4),b.available_work_minutes*b.standard_tasks_per_hour/60.0) END AS [standard_capacity_count]
FROM metrics b
LEFT JOIN dw.dim_hub h ON h.hub_id COLLATE Latin1_General_100_BIN2=b.hub_id COLLATE Latin1_General_100_BIN2 AND h.hub_key>0
LEFT JOIN dw.dim_employee e ON e.employee_id COLLATE Latin1_General_100_BIN2=b.employee_id COLLATE Latin1_General_100_BIN2 AND e.employee_key>0
LEFT JOIN dw.dim_role r ON r.role_code COLLATE Latin1_General_100_BIN2=b.role_code COLLATE Latin1_General_100_BIN2 AND r.role_key>0
LEFT JOIN dw.dim_shift_status ss ON ss.shift_status_code COLLATE Latin1_General_100_BIN2=b.shift_status COLLATE Latin1_General_100_BIN2 AND ss.shift_status_key>0
LEFT JOIN dw.dim_date dd ON dd.full_date=CONVERT(date,b.work_date)
