{{ config(materialized='table', schema='transform', pre_hook=v31_transform_guard(), as_columnstore=false) }}
SELECT N'pickup_tasks' source_table,_raw_row_id,shipment_id,trip_id trip_id,stop_id stop_id,hub_id hub_id,N'PICKUP' role,task_status,requested_at ready_at,picked_at completed_at FROM (SELECT * FROM {{ ref('nrm_pickup_tasks') }} WHERE _base_disposition='KEEP') n
UNION ALL
SELECT N'sort_tasks' source_table,_raw_row_id,shipment_id,CONVERT(NVARCHAR(64),NULL) trip_id,CONVERT(NVARCHAR(64),NULL) stop_id,hub_id hub_id,N'SORT' role,task_status,requested_at ready_at,end_at completed_at FROM (SELECT * FROM {{ ref('nrm_sort_tasks') }} WHERE _base_disposition='KEEP') n
UNION ALL
SELECT N'delivery_tasks' source_table,_raw_row_id,shipment_id,trip_id trip_id,stop_id stop_id,hub_id hub_id,N'DELIVERY' role,task_status,ready_at ready_at,outcome_at completed_at FROM (SELECT * FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP') n
UNION ALL
SELECT N'return_tasks' source_table,_raw_row_id,shipment_id,trip_id trip_id,stop_id stop_id,hub_id hub_id,N'DELIVERY' role,task_status,ready_at ready_at,returned_at completed_at FROM (SELECT * FROM {{ ref('nrm_return_tasks') }} WHERE _base_disposition='KEEP') n
UNION ALL
SELECT N'transfer_tasks' source_table,_raw_row_id,shipment_id,trip_id trip_id,stop_id stop_id,from_hub_id hub_id,N'TRANSFER' role,task_status,ready_at ready_at,arrived_at completed_at FROM (SELECT * FROM {{ ref('nrm_transfer_tasks') }} WHERE _base_disposition='KEEP') n
