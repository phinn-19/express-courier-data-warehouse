CREATE OR ALTER VIEW mart_delivery.v_shipment_cohort_daily AS
WITH a AS (SELECT f.order_date_key,f.sender_area_key,f.receiver_area_key,f.service_key, SUM(f.[shipment_count]) AS [shipment_count],
 SUM(f.[delivered_count]) AS [delivered_count],
 SUM(f.[returned_count]) AS [returned_count],
 SUM(f.[closed_shipment_count]) AS [closed_shipment_count],
 SUM(f.[sla_eligible_count]) AS [sla_eligible_count],
 SUM(f.[on_time_count]) AS [on_time_count],
 SUM(f.[late_delivery_count]) AS [late_delivery_count],
 SUM(f.[sla_unknown_count]) AS [sla_unknown_count],
 SUM(f.[attempted_shipment_count]) AS [attempted_shipment_count],
 SUM(f.[retried_shipment_count]) AS [retried_shipment_count],
 SUM(f.[delivery_lead_time_minutes]) AS [delivery_lead_time_minutes],
 SUM(f.[delivery_lead_time_valid_count]) AS [delivery_lead_time_valid_count],
 SUM(f.[total_dwell_minutes]) AS [total_dwell_minutes],
 SUM(f.[total_dwell_valid_shipment_count]) AS [total_dwell_valid_shipment_count] FROM dw.fact_shipment_lifecycle f JOIN dw.dim_date d ON d.date_key=f.order_date_key AND d.is_observed_day=1  GROUP BY f.order_date_key,f.sender_area_key,f.receiver_area_key,f.service_key)
 SELECT f.*,d.full_date, d.iso_year,d.iso_week,d.is_full_observed_week, sa.area_id sender_area_id,sa.area_name sender_area_name,sa.city_id sender_city_id,sa.city_name sender_city_name, ra.area_id receiver_area_id,ra.area_name receiver_area_name,ra.city_id receiver_city_id,ra.city_name receiver_city_name,sv.service_name
 FROM a f JOIN dw.dim_date d ON d.date_key=f.order_date_key JOIN dw.dim_area sa ON sa.area_key=f.sender_area_key JOIN dw.dim_area ra ON ra.area_key=f.receiver_area_key JOIN dw.dim_service sv ON sv.service_key=f.service_key;
