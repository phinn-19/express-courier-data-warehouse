{{ config(materialized='table', schema='transform', pre_hook=v31_t10_binding(), as_columnstore=false) }}
WITH e AS (
 SELECT visit_id, shipment_id, hub_id, visit_type, event_type,event_at,sort_task_id,
 _q_visit_id,_q_shipment_id,_q_hub_id,_q_visit_type,_q_event_type,_q_event_at,_q_sort_task_id
 FROM {{ source('v31_t10_visit_stg','hub_events') }}
), v AS (
 SELECT visit_id,
 CASE WHEN COUNT(DISTINCT shipment_id)=1 AND SUM(CASE WHEN _q_shipment_id='VALID' AND shipment_id IS NOT NULL THEN 0 ELSE 1 END)=0 THEN MAX(shipment_id) END shipment_id,
 CASE WHEN COUNT(DISTINCT hub_id)=1 AND SUM(CASE WHEN _q_hub_id='VALID' AND hub_id IS NOT NULL THEN 0 ELSE 1 END)=0 THEN MAX(hub_id) END hub_id,
 CASE WHEN COUNT(DISTINCT visit_type)=1 AND SUM(CASE WHEN _q_visit_type='VALID' AND visit_type IS NOT NULL THEN 0 ELSE 1 END)=0 THEN MAX(visit_type) END visit_type,
 SUM(CASE WHEN _q_event_type<>'VALID' OR event_type IS NULL THEN 1 ELSE 0 END) invalid_event_type_count,
 SUM(CASE WHEN event_type='IN' THEN 1 ELSE 0 END) in_event_count,
 SUM(CASE WHEN event_type='OUT' THEN 1 ELSE 0 END) out_event_count,
 SUM(CASE WHEN event_type='SORT_START' THEN 1 ELSE 0 END) sort_start_event_count,
 SUM(CASE WHEN event_type='SORT_END' THEN 1 ELSE 0 END) sort_end_event_count,
 MAX(CASE WHEN event_type='IN' AND _q_event_type='VALID' AND _q_event_at='VALID' THEN event_at END) in_candidate,
 MAX(CASE WHEN event_type='OUT' AND _q_event_type='VALID' AND _q_event_at='VALID' THEN event_at END) out_candidate,
 MAX(CASE WHEN event_type='SORT_START' AND _q_event_type='VALID' AND _q_event_at='VALID' AND _q_sort_task_id='VALID' THEN event_at END) sort_start_candidate,
 MAX(CASE WHEN event_type='SORT_END' AND _q_event_type='VALID' AND _q_event_at='VALID' AND _q_sort_task_id='VALID' THEN event_at END) sort_end_candidate,
 MAX(CASE WHEN event_type='SORT_START' AND _q_sort_task_id='VALID' THEN sort_task_id END) start_sort_task_id,
 MAX(CASE WHEN event_type='SORT_END' AND _q_sort_task_id='VALID' THEN sort_task_id END) end_sort_task_id,
 SUM(CASE WHEN _q_visit_id<>'VALID' THEN 1 ELSE 0 END) visit_link_issue_count
 FROM e WHERE visit_id IS NOT NULL GROUP BY visit_id
), sort_group AS (
 SELECT visit_id,COUNT_BIG(*) sort_task_count, MAX(sort_task_id) sort_task_id,
 MAX(CASE WHEN _q_shipment_id='VALID' THEN shipment_id END) shipment_id,
 MAX(CASE WHEN _q_hub_id='VALID' THEN hub_id END) hub_id,
 MAX(CASE WHEN _q_task_status='VALID' THEN task_status END) task_status,
 MAX(CASE WHEN _q_start_at='VALID' THEN start_at END) start_at,
 MAX(CASE WHEN _q_end_at='VALID' THEN end_at END) end_at
 FROM {{ source('v31_t10_stg','sort_tasks') }} WHERE visit_id IS NOT NULL GROUP BY visit_id
), outgoing AS (
 SELECT visit_id,shipment_id,hub_id,task_status,_q_visit_id link_q,_q_shipment_id shipment_q,_q_hub_id hub_q,_q_task_status status_q,_q_trip_id trip_q,trip_id
 FROM {{ source('v31_t10_stg','delivery_tasks') }}
 UNION ALL
 SELECT visit_id,shipment_id,hub_id,task_status,_q_visit_id,_q_shipment_id,_q_hub_id,_q_task_status,_q_trip_id,trip_id
 FROM {{ source('v31_t10_stg','return_tasks') }}
 UNION ALL
 SELECT from_visit_id,shipment_id,from_hub_id,task_status,_q_from_visit_id,_q_shipment_id,_q_from_hub_id,_q_task_status,_q_trip_id,trip_id
 FROM {{ source('v31_t10_stg','transfer_tasks') }}
), outgoing_group AS (
 SELECT o.visit_id,COUNT_BIG(*) outgoing_count,
 SUM(CASE WHEN o.link_q='VALID' AND o.shipment_q='VALID' AND o.hub_q='VALID' AND o.status_q='VALID' AND o.shipment_id=v.shipment_id AND o.hub_id=v.hub_id AND o.task_status='PENDING' AND o.trip_id IS NULL AND o.trip_q='NOT_OCCURRED' THEN 1 ELSE 0 END) pending_outgoing_count
 FROM outgoing o JOIN v ON v.visit_id=o.visit_id GROUP BY o.visit_id
), linked AS (
 SELECT v.*,COALESCE(s.sort_task_count,0) sort_task_count,
 CASE WHEN s.sort_task_count=1 AND s.shipment_id=v.shipment_id AND s.hub_id=v.hub_id THEN s.sort_task_id END sort_task_id,
 CASE WHEN s.sort_task_count=1 AND s.shipment_id=v.shipment_id AND s.hub_id=v.hub_id AND s.task_status='PENDING' THEN 1 ELSE 0 END pending_sort,
 COALESCE(o.outgoing_count,0) outgoing_count,COALESCE(o.pending_outgoing_count,0) pending_outgoing_count,
 COALESCE(h.hub_key,-1) hub_key,COALESCE(t.visit_type_key,-1) visit_type_key,t.requires_sorting,
 CASE WHEN v.in_event_count=1 AND v.invalid_event_type_count=0 AND v.shipment_id IS NOT NULL AND v.hub_id IS NOT NULL AND v.visit_type IS NOT NULL THEN v.in_candidate END in_at,
 CASE WHEN v.out_event_count=1 AND v.invalid_event_type_count=0 AND v.shipment_id IS NOT NULL AND v.hub_id IS NOT NULL AND v.visit_type IS NOT NULL THEN v.out_candidate END out_at,
 CASE WHEN t.requires_sorting=1 AND v.sort_start_event_count=1 AND v.invalid_event_type_count=0 AND s.sort_task_count=1 AND s.shipment_id=v.shipment_id AND s.hub_id=v.hub_id AND s.sort_task_id=v.start_sort_task_id AND s.start_at=v.sort_start_candidate THEN v.sort_start_candidate END sort_start_at,
 CASE WHEN t.requires_sorting=1 AND v.sort_end_event_count=1 AND v.invalid_event_type_count=0 AND s.sort_task_count=1 AND s.shipment_id=v.shipment_id AND s.hub_id=v.hub_id AND s.sort_task_id=v.end_sort_task_id AND s.end_at=v.sort_end_candidate THEN v.sort_end_candidate END sort_end_at
 FROM v LEFT JOIN sort_group s ON s.visit_id=v.visit_id LEFT JOIN outgoing_group o ON o.visit_id=v.visit_id
 LEFT JOIN dw.dim_hub h ON h.hub_id COLLATE Latin1_General_100_BIN2=v.hub_id COLLATE Latin1_General_100_BIN2 AND h.hub_key>0
 LEFT JOIN dw.dim_visit_type t ON t.visit_type_code COLLATE Latin1_General_100_BIN2=v.visit_type COLLATE Latin1_General_100_BIN2 AND t.visit_type_key>0
), states AS (
 SELECT *,CASE
 WHEN in_at IS NOT NULL AND out_at IS NOT NULL AND out_at>=in_at AND (sort_end_at IS NULL OR out_at>=sort_end_at) THEN 'CLOSED'
 WHEN in_at IS NOT NULL AND out_event_count=0 AND invalid_event_type_count=0 AND visit_link_issue_count=0 AND ((outgoing_count=1 AND pending_outgoing_count=1) OR (outgoing_count=0 AND pending_sort=1 AND requires_sorting=1 AND sort_start_event_count=0 AND sort_end_event_count=0)) THEN 'OPEN'
 ELSE 'UNKNOWN' END state_at_cutoff
 FROM linked
), flags AS (
 SELECT *,CASE WHEN state_at_cutoff='CLOSED' THEN 1 ELSE 0 END valid_dwell_visit_count,
 CASE WHEN requires_sorting=1 AND in_at IS NOT NULL AND sort_start_at>=in_at THEN 1 ELSE 0 END valid_sort_wait_count,
 CASE WHEN requires_sorting=1 AND sort_end_at>=sort_start_at THEN 1 ELSE 0 END valid_sorting_count,
 CASE WHEN requires_sorting=1 AND out_at>=sort_end_at THEN 1 ELSE 0 END valid_outbound_wait_count,
 CASE WHEN requires_sorting=0 AND state_at_cutoff='CLOSED' AND sort_start_event_count=0 AND sort_end_event_count=0 AND sort_task_count=0 THEN 1 ELSE 0 END valid_no_sort_wait_count
 FROM states
)
SELECT visit_id,shipment_id,sort_task_id,hub_key,visit_type_key,
 COALESCE(di.date_key,-1) in_date_key,
 CASE WHEN ds.date_key IS NOT NULL THEN ds.date_key WHEN sort_start_event_count=0 AND invalid_event_type_count=0 AND (requires_sorting=0 OR (state_at_cutoff='OPEN' AND pending_sort=1)) THEN -2 ELSE -1 END sort_start_date_key,
 CASE WHEN de.date_key IS NOT NULL THEN de.date_key WHEN sort_end_event_count=0 AND invalid_event_type_count=0 AND (requires_sorting=0 OR (state_at_cutoff='OPEN' AND pending_sort=1)) THEN -2 ELSE -1 END sort_end_date_key,
 CASE WHEN dout.date_key IS NOT NULL THEN dout.date_key WHEN state_at_cutoff='OPEN' THEN -2 ELSE -1 END out_date_key,
 in_at,sort_start_at,sort_end_at,out_at,CONVERT(datetime2(0),'20260101',112) as_of_cutoff,
 CONVERT(varchar(8),state_at_cutoff) state_at_cutoff,requires_sorting,
 in_event_count,out_event_count,sort_start_event_count,sort_end_event_count,invalid_event_type_count,visit_link_issue_count,
 CONVERT(int,1) visit_count,
 CASE WHEN state_at_cutoff='CLOSED' THEN 1 WHEN state_at_cutoff='OPEN' THEN 0 END closed_visit_count,
 CASE WHEN state_at_cutoff='OPEN' THEN 1 WHEN state_at_cutoff='CLOSED' THEN 0 END open_visit_count,
 CASE WHEN valid_dwell_visit_count=1 THEN CONVERT(decimal(18,4),DATEDIFF_BIG(second,in_at,out_at)/60.0) END dwell_minutes,valid_dwell_visit_count,
 CASE WHEN valid_sort_wait_count=1 THEN CONVERT(decimal(18,4),DATEDIFF_BIG(second,in_at,sort_start_at)/60.0) END sort_wait_minutes,valid_sort_wait_count,
 CASE WHEN valid_sorting_count=1 THEN CONVERT(decimal(18,4),DATEDIFF_BIG(second,sort_start_at,sort_end_at)/60.0) END sorting_minutes,valid_sorting_count,
 CASE WHEN valid_outbound_wait_count=1 THEN CONVERT(decimal(18,4),DATEDIFF_BIG(second,sort_end_at,out_at)/60.0) END outbound_wait_minutes,valid_outbound_wait_count,
 CASE WHEN valid_no_sort_wait_count=1 THEN CONVERT(decimal(18,4),DATEDIFF_BIG(second,in_at,out_at)/60.0) END no_sort_wait_minutes,valid_no_sort_wait_count,
 CASE WHEN valid_dwell_visit_count=1 AND valid_sort_wait_count=1 AND valid_sorting_count=1 AND valid_outbound_wait_count=1 THEN 1 ELSE 0 END full_sort_visit_count,
 CASE WHEN state_at_cutoff='OPEN' THEN CONVERT(decimal(18,4),DATEDIFF_BIG(second,in_at,CONVERT(datetime2(0),'20260101',112))/60.0) END elapsed_open_minutes
FROM flags f
LEFT JOIN dw.dim_date di ON di.full_date=CONVERT(date,f.in_at)
LEFT JOIN dw.dim_date ds ON ds.full_date=CONVERT(date,f.sort_start_at)
LEFT JOIN dw.dim_date de ON de.full_date=CONVERT(date,f.sort_end_at)
LEFT JOIN dw.dim_date dout ON dout.full_date=CONVERT(date,f.out_at)
