CREATE OR ALTER VIEW mart_hub.v_hub_visit_daily AS
WITH a AS (SELECT f.out_date_key,f.hub_key,f.visit_type_key,SUM(f.[closed_visit_count]) AS [closed_visit_count],
 SUM(f.[dwell_minutes]) AS [dwell_minutes],
 SUM(f.[valid_dwell_visit_count]) AS [valid_dwell_visit_count],
 SUM(f.[sort_wait_minutes]) AS [sort_wait_minutes],
 SUM(f.[valid_sort_wait_count]) AS [valid_sort_wait_count],
 SUM(f.[sorting_minutes]) AS [sorting_minutes],
 SUM(f.[valid_sorting_count]) AS [valid_sorting_count],
 SUM(f.[outbound_wait_minutes]) AS [outbound_wait_minutes],
 SUM(f.[valid_outbound_wait_count]) AS [valid_outbound_wait_count],
 SUM(f.[no_sort_wait_minutes]) AS [no_sort_wait_minutes],
 SUM(f.[valid_no_sort_wait_count]) AS [valid_no_sort_wait_count],
 SUM(f.[full_sort_visit_count]) AS [full_sort_visit_count],
 SUM(CASE WHEN f.full_sort_visit_count=1 THEN f.dwell_minutes END) AS full_sort_dwell_minutes,SUM(CASE WHEN f.full_sort_visit_count=1 THEN f.sort_wait_minutes END) AS full_sort_wait_minutes,SUM(CASE WHEN f.full_sort_visit_count=1 THEN f.sorting_minutes END) AS full_sorting_minutes,SUM(CASE WHEN f.full_sort_visit_count=1 THEN f.outbound_wait_minutes END) AS full_sort_outbound_wait_minutes
 FROM dw.fact_hub_visit f JOIN dw.dim_date d ON d.date_key=f.out_date_key AND d.is_observed_day=1 WHERE f.state_at_cutoff='CLOSED' GROUP BY f.out_date_key,f.hub_key,f.visit_type_key)
 SELECT a.*,d.full_date,d.iso_year,d.iso_week,d.is_full_observed_week,h.hub_id,h.hub_name,h.city_id,h.city_name,v.visit_type_code,v.requires_sorting FROM a JOIN dw.dim_date d ON d.date_key=a.out_date_key JOIN dw.dim_hub h ON h.hub_key=a.hub_key JOIN dw.dim_visit_type v ON v.visit_type_key=a.visit_type_key;
