{{ config(materialized='table', schema='transform', pre_hook=v31_t10_binding(), as_columnstore=false) }}
WITH a AS (
 SELECT shipment_id,SUM(CASE WHEN task_type='PICKUP' THEN 1 ELSE 0 END) pickup_requests,SUM(CASE WHEN task_type='PICKUP' AND completed_task_count=1 THEN 1 ELSE 0 END) pickup_done,
 MAX(CASE WHEN task_type='PICKUP' AND completion_time_valid_count=1 THEN completed_at END) picked_at,
 SUM(CASE WHEN task_type='DELIVERY' AND success_attempt_count=1 THEN 1 ELSE 0 END) delivered,
 SUM(CASE WHEN task_type='RETURN' AND completed_task_count=1 THEN 1 ELSE 0 END) returned,
 SUM(CASE WHEN task_type='DELIVERY' AND delivery_attempt_count=1 THEN 1 ELSE 0 END) attempts,
 SUM(CASE WHEN task_type='DELIVERY' AND delivery_attempt_count=1 AND attempt_no>=2 THEN 1 ELSE 0 END) retry_attempts,
 SUM(CASE WHEN task_type='DELIVERY' AND (delivery_attempt_count IS NULL OR delivery_attempt_count=1 AND attempt_no IS NULL) THEN 1 ELSE 0 END) unknown_attempts,
 SUM(CASE WHEN task_type IN ('DELIVERY','RETURN') AND (completed_task_count IS NULL OR task_type='DELIVERY' AND completed_task_count=1 AND success_attempt_count IS NULL) THEN 1 ELSE 0 END) unknown_close,
 MAX(CASE WHEN success_attempt_count=1 AND completion_time_valid_count=1 THEN completed_at END) delivered_at,
 MAX(CASE WHEN task_type='RETURN' AND completion_time_valid_count=1 THEN completed_at END) returned_at,
 SUM(CASE WHEN task_type='TRANSFER' AND completed_task_count=1 THEN 1 ELSE 0 END) transfer_done,
 SUM(CASE WHEN failed_attempt_count=1 THEN 1 ELSE 0 END) failed_attempts
 FROM dw.fact_task WHERE shipment_id IS NOT NULL GROUP BY shipment_id
), ordered_visits AS (
 SELECT v.*,MAX(out_at) OVER(PARTITION BY shipment_id ORDER BY in_at,visit_id ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) previous_out FROM dw.fact_hub_visit v WHERE shipment_id IS NOT NULL
), v AS (
 SELECT shipment_id,COUNT_BIG(*) visit_count,SUM(dwell_minutes) dwell_minutes,
 SUM(CASE WHEN valid_dwell_visit_count=1 AND (previous_out IS NULL OR previous_out<=in_at) THEN 0 ELSE 1 END) invalid_visits,
 SUM(CASE WHEN visit_type_code='INITIAL' THEN 1 ELSE 0 END) initial_count,
 SUM(CASE WHEN visit_type_code IN ('TRANSFER_IN','RETURN_AT_ORIGIN') THEN 1 ELSE 0 END) transfer_in_count,
 SUM(CASE WHEN visit_type_code IN ('RETRY','RETURN_STAGING') THEN 1 ELSE 0 END) reentry_count,
 MAX(out_at) last_out,MIN(in_at) first_in
 FROM ordered_visits o LEFT JOIN dw.dim_visit_type dt ON dt.visit_type_key=o.visit_type_key GROUP BY shipment_id
), base AS (
 SELECT s.shipment_id,CASE WHEN s._q_created_at='VALID' THEN s.created_at END created_at,CASE WHEN s._q_promised_delivery_at='VALID' THEN s.promised_delivery_at END promised_delivery_at,CASE WHEN s._q_sender_area_id='VALID' THEN s.sender_area_id END sender_area_id, CASE WHEN s._q_receiver_area_id='VALID' THEN s.receiver_area_id END receiver_area_id, CASE WHEN s._q_origin_hub_id='VALID' THEN s.origin_hub_id END origin_hub_id, CASE WHEN s._q_destination_hub_id='VALID' THEN s.destination_hub_id END destination_hub_id, CASE WHEN s._q_service_id='VALID' THEN s.service_id END service_id,
 CASE WHEN a.pickup_done=1 THEN a.picked_at END picked_at,a.pickup_done,
 CASE WHEN a.delivered=1 AND a.returned=0 AND a.unknown_close=0 THEN 'DELIVERED' WHEN a.returned=1 AND a.delivered=0 AND a.unknown_close=0 THEN 'RETURNED' WHEN COALESCE(a.delivered,0)=0 AND COALESCE(a.returned,0)=0 AND COALESCE(a.unknown_close,0)=0 THEN 'OPEN' ELSE 'UNKNOWN' END shipment_status,
 CASE WHEN a.delivered=1 AND a.returned=0 AND a.unknown_close=0 THEN a.delivered_at END delivered_at,
 CASE WHEN a.returned=1 AND a.delivered=0 AND a.unknown_close=0 THEN a.returned_at END returned_at,
 CASE WHEN a.attempts>0 THEN 1 WHEN COALESCE(a.unknown_attempts,0)=0 THEN 0 END attempted_shipment_count,
 CASE WHEN a.retry_attempts>0 THEN 1 WHEN COALESCE(a.unknown_attempts,0)=0 THEN 0 END retried_shipment_count,
 CASE WHEN v.invalid_visits=0 AND v.initial_count=1 AND v.transfer_in_count=a.transfer_done AND v.reentry_count=a.failed_attempts AND v.visit_count=1+a.transfer_done+a.failed_attempts AND a.pickup_done=1 AND v.first_in>=a.picked_at AND v.last_out<=COALESCE(a.delivered_at,a.returned_at) THEN CONVERT(decimal(18,4),v.dwell_minutes) END candidate_dwell
 FROM stg.stg_shipments s LEFT JOIN a ON s.shipment_id COLLATE Latin1_General_100_BIN2=a.shipment_id COLLATE Latin1_General_100_BIN2 LEFT JOIN v ON s.shipment_id COLLATE Latin1_General_100_BIN2=v.shipment_id COLLATE Latin1_General_100_BIN2
), b AS (
 SELECT *,COALESCE(delivered_at,returned_at) closed_at,CASE WHEN shipment_status='DELIVERED' AND delivered_at>=created_at AND promised_delivery_at>=created_at THEN 1 ELSE 0 END sla_eligible_count,
 CASE WHEN shipment_status IN ('DELIVERED','RETURNED') THEN candidate_dwell END total_dwell_minutes FROM base
)
SELECT b.shipment_id AS [shipment_id],
 COALESCE(d_order.date_key,-1) AS [order_date_key],
 COALESCE(d_pickup.date_key,CASE WHEN b.pickup_done=0 THEN -2 ELSE -1 END) AS [pickup_date_key],
 COALESCE(d_delivered.date_key,CASE WHEN b.shipment_status IN ('OPEN','RETURNED') THEN -2 ELSE -1 END) AS [delivered_date_key],
 COALESCE(d_returned.date_key,CASE WHEN b.shipment_status IN ('OPEN','DELIVERED') THEN -2 ELSE -1 END) AS [returned_date_key],
 COALESCE(d_closed.date_key,CASE WHEN b.shipment_status='OPEN' THEN -2 ELSE -1 END) AS [closed_date_key],
 COALESCE(d_promised.date_key,-1) AS [promised_date_key],
 COALESCE(sa.area_key,-1) AS [sender_area_key],
 COALESCE(ra.area_key,-1) AS [receiver_area_key],
 COALESCE(oh.hub_key,-1) AS [origin_hub_key],
 COALESCE(dh.hub_key,-1) AS [destination_hub_key],
 COALESCE(sv.service_key,-1) AS [service_key],
 COALESCE(ss.shipment_status_key,-1) AS [shipment_status_key],
 b.created_at AS [created_at],
 b.promised_delivery_at AS [promised_delivery_at],
 b.picked_at AS [picked_at],
 b.delivered_at AS [delivered_at],
 b.returned_at AS [returned_at],
 b.closed_at AS [closed_at],
 CONVERT(datetime2(0),'20260101',112) AS [as_of_cutoff],
 b.shipment_status AS [shipment_status],
 1 AS [shipment_count],
 CASE WHEN b.shipment_status='DELIVERED' THEN 1 WHEN b.shipment_status<>'UNKNOWN' THEN 0 END AS [delivered_count],
 CASE WHEN b.shipment_status='RETURNED' THEN 1 WHEN b.shipment_status<>'UNKNOWN' THEN 0 END AS [returned_count],
 CASE WHEN b.shipment_status IN ('DELIVERED','RETURNED') THEN 1 WHEN b.shipment_status='OPEN' THEN 0 END AS [closed_shipment_count],
 b.sla_eligible_count AS [sla_eligible_count],
 CASE WHEN b.sla_eligible_count=1 AND b.delivered_at<=b.promised_delivery_at THEN 1 ELSE 0 END AS [on_time_count],
 CASE WHEN b.sla_eligible_count=1 AND b.delivered_at>b.promised_delivery_at THEN 1 ELSE 0 END AS [late_delivery_count],
 CASE WHEN b.shipment_status='DELIVERED' AND b.sla_eligible_count=0 THEN 1 ELSE 0 END AS [sla_unknown_count],
 b.attempted_shipment_count AS [attempted_shipment_count],
 b.retried_shipment_count AS [retried_shipment_count],
 CASE WHEN b.shipment_status='DELIVERED' AND b.delivered_at>=b.created_at THEN 1 ELSE 0 END AS [delivery_lead_time_valid_count],
 CASE WHEN b.total_dwell_minutes IS NOT NULL THEN 1 ELSE 0 END AS [total_dwell_valid_shipment_count],
 CASE WHEN b.shipment_status='DELIVERED' AND b.delivered_at>=b.created_at THEN CONVERT(decimal(18,4),DATEDIFF_BIG(second,b.created_at,b.delivered_at)/60.0) END AS [delivery_lead_time_minutes],
 b.total_dwell_minutes AS [total_dwell_minutes]
FROM b
LEFT JOIN dw.dim_area sa ON sa.area_id COLLATE Latin1_General_100_BIN2=b.sender_area_id COLLATE Latin1_General_100_BIN2 AND sa.area_key>0
LEFT JOIN dw.dim_area ra ON ra.area_id COLLATE Latin1_General_100_BIN2=b.receiver_area_id COLLATE Latin1_General_100_BIN2 AND ra.area_key>0
LEFT JOIN dw.dim_hub oh ON oh.hub_id COLLATE Latin1_General_100_BIN2=b.origin_hub_id COLLATE Latin1_General_100_BIN2 AND oh.hub_key>0
LEFT JOIN dw.dim_hub dh ON dh.hub_id COLLATE Latin1_General_100_BIN2=b.destination_hub_id COLLATE Latin1_General_100_BIN2 AND dh.hub_key>0
LEFT JOIN dw.dim_service sv ON sv.service_id COLLATE Latin1_General_100_BIN2=b.service_id COLLATE Latin1_General_100_BIN2 AND sv.service_key>0
LEFT JOIN dw.dim_shipment_status ss ON ss.status_code COLLATE Latin1_General_100_BIN2=b.shipment_status COLLATE Latin1_General_100_BIN2 AND ss.shipment_status_key>0
LEFT JOIN dw.dim_date d_order ON d_order.full_date=CONVERT(date,b.created_at)
LEFT JOIN dw.dim_date d_promised ON d_promised.full_date=CONVERT(date,b.promised_delivery_at)
LEFT JOIN dw.dim_date d_pickup ON d_pickup.full_date=CONVERT(date,b.picked_at)
LEFT JOIN dw.dim_date d_delivered ON d_delivered.full_date=CONVERT(date,b.delivered_at)
LEFT JOIN dw.dim_date d_returned ON d_returned.full_date=CONVERT(date,b.returned_at)
LEFT JOIN dw.dim_date d_closed ON d_closed.full_date=CONVERT(date,b.closed_at)
