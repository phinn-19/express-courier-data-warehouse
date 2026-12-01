{{ config(materialized='table', schema='transform', pre_hook=v31_t10_binding(), as_columnstore=false) }}
WITH grid AS (
 SELECT h.hub_key,d.date_key,d.full_date,h.hub_id FROM dw.dim_hub h CROSS JOIN dw.dim_date d WHERE h.hub_key>0 AND d.is_observed_day=1
), ev AS (
 SELECT hub_key,CONVERT(date,in_at) d,1 inbound,0 outbound,1 inventory_delta,0 sorted_delta,CASE WHEN requires_sorting=0 THEN 1 ELSE 0 END no_sort_delta,CASE WHEN requires_sorting IS NULL THEN 1 ELSE 0 END state_delta,0 uncertainty
 FROM dw.fact_hub_visit WHERE in_at IS NOT NULL AND hub_key>0 AND state_at_cutoff IN ('CLOSED','OPEN')
 UNION ALL
 SELECT hub_key,CONVERT(date,out_at),0,1,-1,CASE WHEN requires_sorting=1 AND sort_end_at IS NOT NULL AND valid_sorting_count=1 AND sort_end_at<=out_at THEN -1 ELSE 0 END,CASE WHEN requires_sorting=0 THEN -1 ELSE 0 END,CASE WHEN requires_sorting IS NULL THEN -1 WHEN requires_sorting=1 AND sort_end_at IS NULL THEN -1 ELSE 0 END,0
 FROM dw.fact_hub_visit WHERE state_at_cutoff='CLOSED' AND hub_key>0
 UNION ALL
 SELECT hub_key,CONVERT(date,sort_end_at),0,0,0,1,0,0,0 FROM dw.fact_hub_visit WHERE state_at_cutoff IN ('CLOSED','OPEN') AND hub_key>0 AND requires_sorting=1 AND valid_sorting_count=1 AND sort_end_at>=in_at AND (out_at IS NULL OR sort_end_at<=out_at)
 UNION ALL
 SELECT hub_key,CONVERT(date,in_at),0,0,0,0,0,1,0 FROM dw.fact_hub_visit WHERE state_at_cutoff='CLOSED' AND requires_sorting=1 AND sort_end_at IS NULL AND hub_key>0 AND in_at IS NOT NULL
 UNION ALL
 SELECT g.hub_key,CONVERT(date,COALESCE(v.in_at,CONVERT(datetime2(0),'20240101',112))),CASE WHEN v.in_at IS NOT NULL AND v.hub_key>0 THEN 1 ELSE 0 END,0,0,0,0,0,1
 FROM dw.fact_hub_visit v JOIN dw.dim_hub g ON (v.hub_key=g.hub_key OR v.hub_key<0) AND g.hub_key>0 WHERE v.state_at_cutoff='UNKNOWN' OR v.hub_key<0
), ed AS (
 SELECT hub_key,d,SUM(inbound) inbound,SUM(outbound) outbound,SUM(inventory_delta) inventory_delta,SUM(sorted_delta) sorted_delta,SUM(no_sort_delta) no_sort_delta,SUM(state_delta) state_delta,SUM(uncertainty) uncertainty FROM ev GROUP BY hub_key,d
), sort_events AS (
 SELECT operational_hub_key hub_key,CONVERT(date,requested_at) d,1 requested,0 ready,0 completed FROM dw.fact_task WHERE task_type='SORT' AND requested_at IS NOT NULL
 UNION ALL SELECT operational_hub_key,CONVERT(date,ready_at_effective),0,1,0 FROM dw.fact_task WHERE task_type='SORT' AND ready_valid_count=1
 UNION ALL SELECT operational_hub_key,CONVERT(date,completed_at),0,0,1 FROM dw.fact_task WHERE task_type='SORT' AND completion_time_valid_count=1
), sd AS (
 SELECT hub_key,d,SUM(requested) requested,SUM(ready) ready,SUM(completed) completed FROM sort_events GROUP BY hub_key,d
), bad_sort AS (
 SELECT g.hub_key,CONVERT(date,COALESCE(t.requested_at,CONVERT(datetime2(0),'20240101',112))) d,
 SUM(CASE WHEN t.requested_at IS NULL OR t.completed_task_count IS NULL OR t.completed_task_count=1 AND t.completion_time_valid_count=0 OR t.operational_hub_key<0 THEN 1 ELSE 0 END) bad_physical,
 SUM(CASE WHEN t.ready_valid_count=0 OR t.completed_task_count IS NULL OR t.completed_task_count=1 AND t.completion_time_valid_count=0 OR t.operational_hub_key<0 THEN 1 ELSE 0 END) bad_ready
 FROM dw.fact_task t JOIN dw.dim_hub g ON (t.operational_hub_key=g.hub_key OR t.operational_hub_key<0) AND g.hub_key>0 WHERE t.task_type='SORT' AND (t.requested_at IS NULL OR t.ready_valid_count=0 OR t.completed_task_count IS NULL OR t.completed_task_count=1 AND t.completion_time_valid_count=0 OR t.operational_hub_key<0)
 GROUP BY g.hub_key,CONVERT(date,COALESCE(t.requested_at,CONVERT(datetime2(0),'20240101',112)))
), b AS (
 SELECT g.hub_key,g.date_key,g.full_date,CASE WHEN cap._q_max_sort_parcels='VALID' AND cap._q_work_date='VALID' AND cap._q_hub_id='VALID' THEN cap.max_sort_parcels END sort_capacity_count,
 COALESCE(e.inbound,0) inbound_count,COALESCE(e.outbound,0) outbound_count,COALESCE(s.requested,0) sort_requested_count,COALESCE(s.ready,0) sort_ready_new_count,COALESCE(s.completed,0) sorted_count,
 COALESCE(e.inventory_delta,0) inv_delta,COALESCE(e.sorted_delta,0) sorted_delta,COALESCE(e.no_sort_delta,0) no_sort_delta,COALESCE(e.state_delta,0) state_delta,COALESCE(e.uncertainty,0) uncertainty,COALESCE(bs.bad_physical,0) bad_physical,COALESCE(bs.bad_ready,0) bad_ready
 FROM grid g LEFT JOIN ed e ON e.hub_key=g.hub_key AND e.d=g.full_date LEFT JOIN sd s ON s.hub_key=g.hub_key AND s.d=g.full_date LEFT JOIN bad_sort bs ON bs.hub_key=g.hub_key AND bs.d=g.full_date
 LEFT JOIN stg.stg_hub_daily_capacity cap ON cap.hub_id COLLATE Latin1_General_100_BIN2=g.hub_id COLLATE Latin1_General_100_BIN2 AND cap.work_date=g.full_date
), accum AS (
 SELECT *,SUM(inv_delta) OVER(PARTITION BY hub_key ORDER BY date_key ROWS UNBOUNDED PRECEDING) known_closing_inventory_count,
 SUM(sorted_delta) OVER(PARTITION BY hub_key ORDER BY date_key ROWS UNBOUNDED PRECEDING) sorted_stock,
 SUM(no_sort_delta) OVER(PARTITION BY hub_key ORDER BY date_key ROWS UNBOUNDED PRECEDING) no_sort_stock,
 SUM(state_delta) OVER(PARTITION BY hub_key ORDER BY date_key ROWS UNBOUNDED PRECEDING) unknown_state_stock,
 SUM(uncertainty) OVER(PARTITION BY hub_key ORDER BY date_key ROWS UNBOUNDED PRECEDING) unknown_presence_count,
 SUM(sort_requested_count-sorted_count) OVER(PARTITION BY hub_key ORDER BY date_key ROWS UNBOUNDED PRECEDING) unsorted_stock,
 SUM(sort_ready_new_count-sorted_count) OVER(PARTITION BY hub_key ORDER BY date_key ROWS UNBOUNDED PRECEDING) ready_stock,
 SUM(bad_physical) OVER(PARTITION BY hub_key ORDER BY date_key ROWS UNBOUNDED PRECEDING) bad_physical_total,
 SUM(bad_ready) OVER(PARTITION BY hub_key ORDER BY date_key ROWS UNBOUNDED PRECEDING) bad_ready_total
 FROM b
), flags AS (
 SELECT *,CASE WHEN unknown_presence_count=0 AND known_closing_inventory_count>=0 AND sorted_stock>=0 AND no_sort_stock>=0 AND unknown_state_stock>=0 AND known_closing_inventory_count>=sorted_stock+no_sort_stock+unknown_state_stock THEN 1 ELSE 0 END inventory_valid_day_count,
 CASE WHEN bad_physical_total=0 AND unsorted_stock>=0 THEN 1 ELSE 0 END sort_balance_valid_day_count,
 CASE WHEN bad_ready_total=0 AND ready_stock>=0 THEN 1 ELSE 0 END sort_ready_balance_valid_day_count,
 CASE WHEN sort_capacity_count>0 AND bad_physical=0 AND sorted_count<=sort_capacity_count THEN 1 ELSE 0 END valid_capacity_day_count
 FROM accum
)
SELECT hub_key AS [hub_key],
 date_key AS [date_key],
 sort_capacity_count AS [sort_capacity_count],
 sort_requested_count AS [sort_requested_count],
 sorted_count AS [sorted_count],
 sort_ready_new_count AS [sort_ready_new_count],
 CASE WHEN sort_ready_balance_valid_day_count=1 THEN ready_stock-sort_ready_new_count+sorted_count END AS [sort_ready_opening_count],
 CASE WHEN sort_ready_balance_valid_day_count=1 THEN ready_stock END AS [sort_ready_eod_count],
 CASE WHEN sort_balance_valid_day_count=1 THEN unsorted_stock-sort_requested_count+sorted_count END AS [unsorted_opening_count],
 CASE WHEN sort_balance_valid_day_count=1 THEN unsorted_stock END AS [unsorted_eod_count],
 CASE WHEN valid_capacity_day_count=1 THEN CASE WHEN sorted_count=sort_capacity_count THEN 1 ELSE 0 END END AS [capacity_reached_flag],
 valid_capacity_day_count AS [valid_capacity_day_count],
 inbound_count AS [inbound_count],
 outbound_count AS [outbound_count],
 CASE WHEN inventory_valid_day_count=1 THEN known_closing_inventory_count-inv_delta END AS [opening_inventory_count],
 CASE WHEN inventory_valid_day_count=1 THEN known_closing_inventory_count END AS [closing_inventory_count],
 CASE WHEN inventory_valid_day_count=1 THEN sorted_stock END AS [sorted_waiting_outbound_count],
 CASE WHEN inventory_valid_day_count=1 THEN no_sort_stock END AS [no_sort_inventory_count],
 CASE WHEN inventory_valid_day_count=1 THEN unknown_state_stock END AS [unknown_inventory_state_count],
 inventory_valid_day_count AS [inventory_valid_day_count],
 sort_balance_valid_day_count AS [sort_balance_valid_day_count],
 sort_ready_balance_valid_day_count AS [sort_ready_balance_valid_day_count],
 known_closing_inventory_count-inv_delta AS [known_opening_inventory_count],
 known_closing_inventory_count AS [known_closing_inventory_count],
 unknown_presence_count AS [unknown_presence_count]
FROM flags
