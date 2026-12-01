CREATE OR ALTER VIEW mart_staff.v_workload_daily AS
WITH grid AS (
 SELECT d.date_key,d.full_date,d.iso_year,d.iso_week,d.is_full_observed_week,h.hub_key,h.hub_id,h.hub_name,h.city_id,h.city_name,r.role_key,r.role_code
 FROM dw.dim_date d CROSS JOIN dw.dim_hub h CROSS JOIN dw.dim_role r WHERE d.is_observed_day=1 AND h.hub_key>0 AND r.role_key>0
), ready AS (
 SELECT ready_date_key date_key,operational_hub_key hub_key,role_key,COUNT_BIG(*) n FROM dw.fact_task WHERE ready_valid_count=1 GROUP BY ready_date_key,operational_hub_key,role_key
), done AS (
 SELECT completed_date_key date_key,operational_hub_key hub_key,role_key,COUNT_BIG(*) n FROM dw.fact_task WHERE completed_task_count=1 AND completion_time_valid_count=1 AND ready_valid_count=1 GROUP BY completed_date_key,operational_hub_key,role_key
), bad AS (
 SELECT DISTINCT operational_hub_key hub_key,role_key FROM dw.fact_task WHERE ready_valid_count<>1 OR ready_valid_count IS NULL OR (completed_task_count=1 AND ISNULL(completion_time_valid_count,0)<>1) OR completed_task_count IS NULL OR (completed_task_count=1 AND completed_at<ready_at_effective) OR operational_hub_key<=0 OR role_key<=0 OR (ready_date_key>0 AND ready_date_key<20240101)
), series AS (
 SELECT g.*,COALESCE(n.n,0) new_ready_task_count,COALESCE(c.n,0) completed_task_count,
 CASE WHEN EXISTS(SELECT 1 FROM bad b WHERE (b.hub_key=g.hub_key OR b.hub_key<=0) AND (b.role_key=g.role_key OR b.role_key<=0)) THEN 0 ELSE 1 END valid_group
 FROM grid g LEFT JOIN ready n ON n.date_key=g.date_key AND n.hub_key=g.hub_key AND n.role_key=g.role_key LEFT JOIN done c ON c.date_key=g.date_key AND c.hub_key=g.hub_key AND c.role_key=g.role_key
), balances AS (
 SELECT *,SUM(new_ready_task_count-completed_task_count) OVER(PARTITION BY hub_key,role_key ORDER BY date_key ROWS UNBOUNDED PRECEDING) closing FROM series
)
SELECT date_key,full_date,iso_year,iso_week,is_full_observed_week,hub_key,hub_id,hub_name,city_id,city_name,role_key,role_code,new_ready_task_count,completed_task_count,
 CASE WHEN valid_group=1 AND closing-new_ready_task_count+completed_task_count>=0 THEN closing-new_ready_task_count+completed_task_count END opening_backlog_count,
 CASE WHEN valid_group=1 AND closing>=0 THEN closing END closing_backlog_count,
 CASE WHEN valid_group=1 AND closing>=0 AND closing-new_ready_task_count+completed_task_count>=0 THEN 1 ELSE 0 END workload_balance_valid_flag
FROM balances;
