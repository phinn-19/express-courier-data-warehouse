{{ config(materialized='table', schema='transform', pre_hook=v31_transform_guard(), as_columnstore=false) }}
SELECT visit_id,
MAX(shipment_id) shipment_id,MAX(hub_id) hub_id,MAX(visit_type) visit_type,
COUNT(DISTINCT shipment_id) shipment_versions,COUNT(DISTINCT hub_id) hub_versions,COUNT(DISTINCT visit_type) type_versions,
SUM(CASE WHEN event_type='IN' THEN 1 ELSE 0 END) in_count,
SUM(CASE WHEN event_type='OUT' THEN 1 ELSE 0 END) out_count,
SUM(CASE WHEN event_type='SORT_START' THEN 1 ELSE 0 END) start_count,
SUM(CASE WHEN event_type='SORT_END' THEN 1 ELSE 0 END) end_count,
MAX(CASE WHEN event_type='IN' THEN event_at END) in_at,
MAX(CASE WHEN event_type='OUT' THEN event_at END) out_at,
MAX(CASE WHEN event_type='SORT_START' THEN event_at END) sort_start_at,
MAX(CASE WHEN event_type='SORT_END' THEN event_at END) sort_end_at
FROM (SELECT * FROM {{ ref('nrm_hub_events') }} WHERE _base_disposition='KEEP') e WHERE visit_id IS NOT NULL GROUP BY visit_id
