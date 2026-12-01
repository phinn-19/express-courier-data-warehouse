CREATE OR ALTER VIEW mart_delivery.v_delivery_attempt_cohort_daily AS
WITH a AS (SELECT f.order_date_key,f.sender_area_key,f.receiver_area_key,f.service_key,f.task_state_key, SUM(f.[delivery_request_count]) AS [delivery_request_count],
 SUM(f.[delivery_attempt_count]) AS [delivery_attempt_count],
 SUM(f.[success_attempt_count]) AS [success_attempt_count],
 SUM(f.[failed_attempt_count]) AS [failed_attempt_count] FROM dw.fact_task f JOIN dw.dim_date d ON d.date_key=f.order_date_key AND d.is_observed_day=1 WHERE f.task_type='DELIVERY' GROUP BY f.order_date_key,f.sender_area_key,f.receiver_area_key,f.service_key,f.task_state_key)
 SELECT f.*,d.full_date, d.iso_year,d.iso_week,d.is_full_observed_week, sa.area_id sender_area_id,sa.area_name sender_area_name,sa.city_id sender_city_id,sa.city_name sender_city_name, ra.area_id receiver_area_id,ra.area_name receiver_area_name,ra.city_id receiver_city_id,ra.city_name receiver_city_name,sv.service_name, ts.task_status, ts.delivery_outcome, ts.failure_reason
 FROM a f JOIN dw.dim_date d ON d.date_key=f.order_date_key JOIN dw.dim_area sa ON sa.area_key=f.sender_area_key JOIN dw.dim_area ra ON ra.area_key=f.receiver_area_key JOIN dw.dim_service sv ON sv.service_key=f.service_key JOIN dw.dim_task_state ts ON ts.task_state_key=f.task_state_key;
