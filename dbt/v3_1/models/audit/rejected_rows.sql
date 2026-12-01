{{ config(materialized='table', schema='quarantine', pre_hook=v31_transform_guard(), as_columnstore=false) }}
SELECT N'cities' source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,n._base_disposition final_disposition,
(SELECT r.[city_id],r.[city_name] FOR JSON PATH,WITHOUT_ARRAY_WRAPPER) source_payload,
CONVERT(CHAR(64),'{{ var("t09_processing_version") }}') processing_version,
CONVERT(UNIQUEIDENTIFIER,'{{ var("t09_run_id") }}') run_id,SYSUTCDATETIME() checked_at_utc
FROM {{ ref('nrm_cities') }} n JOIN {{ v31_snapshot_source('cities') }} r ON r._raw_row_id=n._raw_row_id WHERE n._base_disposition='QUARANTINED' 
UNION ALL
SELECT N'hubs' source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,n._base_disposition final_disposition,
(SELECT r.[hub_id],r.[hub_name],r.[city_id] FOR JSON PATH,WITHOUT_ARRAY_WRAPPER) source_payload,
CONVERT(CHAR(64),'{{ var("t09_processing_version") }}') processing_version,
CONVERT(UNIQUEIDENTIFIER,'{{ var("t09_run_id") }}') run_id,SYSUTCDATETIME() checked_at_utc
FROM {{ ref('nrm_hubs') }} n JOIN {{ v31_snapshot_source('hubs') }} r ON r._raw_row_id=n._raw_row_id WHERE n._base_disposition='QUARANTINED' 
UNION ALL
SELECT N'areas' source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,n._base_disposition final_disposition,
(SELECT r.[area_id],r.[area_name],r.[city_id],r.[hub_id] FOR JSON PATH,WITHOUT_ARRAY_WRAPPER) source_payload,
CONVERT(CHAR(64),'{{ var("t09_processing_version") }}') processing_version,
CONVERT(UNIQUEIDENTIFIER,'{{ var("t09_run_id") }}') run_id,SYSUTCDATETIME() checked_at_utc
FROM {{ ref('nrm_areas') }} n JOIN {{ v31_snapshot_source('areas') }} r ON r._raw_row_id=n._raw_row_id WHERE n._base_disposition='QUARANTINED' 
UNION ALL
SELECT N'services' source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,n._base_disposition final_disposition,
(SELECT r.[service_id],r.[service_name],r.[sla_hours],r.[pickup_target_hours] FOR JSON PATH,WITHOUT_ARRAY_WRAPPER) source_payload,
CONVERT(CHAR(64),'{{ var("t09_processing_version") }}') processing_version,
CONVERT(UNIQUEIDENTIFIER,'{{ var("t09_run_id") }}') run_id,SYSUTCDATETIME() checked_at_utc
FROM {{ ref('nrm_services') }} n JOIN {{ v31_snapshot_source('services') }} r ON r._raw_row_id=n._raw_row_id WHERE n._base_disposition='QUARANTINED' 
UNION ALL
SELECT N'employees' source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,n._base_disposition final_disposition,
(SELECT r.[employee_id],r.[hub_id],r.[role],r.[contract_type],r.[hire_date] FOR JSON PATH,WITHOUT_ARRAY_WRAPPER) source_payload,
CONVERT(CHAR(64),'{{ var("t09_processing_version") }}') processing_version,
CONVERT(UNIQUEIDENTIFIER,'{{ var("t09_run_id") }}') run_id,SYSUTCDATETIME() checked_at_utc
FROM {{ ref('nrm_employees') }} n JOIN {{ v31_snapshot_source('employees') }} r ON r._raw_row_id=n._raw_row_id WHERE n._base_disposition='QUARANTINED' 
UNION ALL
SELECT N'employee_shifts' source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,n._base_disposition final_disposition,
(SELECT r.[shift_id],r.[employee_id],r.[hub_id],r.[role],r.[work_date],r.[shift_status],r.[planned_start_at],r.[planned_end_at],r.[actual_start_at],r.[actual_end_at],r.[standard_tasks_per_hour] FOR JSON PATH,WITHOUT_ARRAY_WRAPPER) source_payload,
CONVERT(CHAR(64),'{{ var("t09_processing_version") }}') processing_version,
CONVERT(UNIQUEIDENTIFIER,'{{ var("t09_run_id") }}') run_id,SYSUTCDATETIME() checked_at_utc
FROM {{ ref('nrm_employee_shifts') }} n JOIN {{ v31_snapshot_source('employee_shifts') }} r ON r._raw_row_id=n._raw_row_id WHERE n._base_disposition='QUARANTINED' 
UNION ALL
SELECT N'hub_daily_capacity' source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,n._base_disposition final_disposition,
(SELECT r.[hub_id],r.[work_date],r.[max_sort_parcels] FOR JSON PATH,WITHOUT_ARRAY_WRAPPER) source_payload,
CONVERT(CHAR(64),'{{ var("t09_processing_version") }}') processing_version,
CONVERT(UNIQUEIDENTIFIER,'{{ var("t09_run_id") }}') run_id,SYSUTCDATETIME() checked_at_utc
FROM {{ ref('nrm_hub_daily_capacity') }} n JOIN {{ v31_snapshot_source('hub_daily_capacity') }} r ON r._raw_row_id=n._raw_row_id WHERE n._base_disposition='QUARANTINED' 
UNION ALL
SELECT N'shipments' source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,n._base_disposition final_disposition,
(SELECT r.[shipment_id],r.[created_at],r.[sender_area_id],r.[receiver_area_id],r.[sender_stop_code],r.[receiver_stop_code],r.[origin_hub_id],r.[destination_hub_id],r.[service_id],r.[promised_delivery_at],r.[weight_kg],r.[shipping_fee_vnd],r.[cod_amount_vnd] FOR JSON PATH,WITHOUT_ARRAY_WRAPPER) source_payload,
CONVERT(CHAR(64),'{{ var("t09_processing_version") }}') processing_version,
CONVERT(UNIQUEIDENTIFIER,'{{ var("t09_run_id") }}') run_id,SYSUTCDATETIME() checked_at_utc
FROM {{ ref('nrm_shipments') }} n JOIN {{ v31_snapshot_source('shipments') }} r ON r._raw_row_id=n._raw_row_id WHERE n._base_disposition='QUARANTINED' 
UNION ALL
SELECT N'courier_trips' source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,n._base_disposition final_disposition,
(SELECT r.[trip_id],r.[trip_type],r.[base_hub_id],r.[employee_id],r.[shift_id],r.[area_id],r.[destination_hub_id],r.[parcel_limit],r.[start_at],r.[end_at] FOR JSON PATH,WITHOUT_ARRAY_WRAPPER) source_payload,
CONVERT(CHAR(64),'{{ var("t09_processing_version") }}') processing_version,
CONVERT(UNIQUEIDENTIFIER,'{{ var("t09_run_id") }}') run_id,SYSUTCDATETIME() checked_at_utc
FROM {{ ref('nrm_courier_trips') }} n JOIN {{ v31_snapshot_source('courier_trips') }} r ON r._raw_row_id=n._raw_row_id WHERE n._base_disposition='QUARANTINED' 
UNION ALL
SELECT N'trip_stops' source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,n._base_disposition final_disposition,
(SELECT r.[stop_id],r.[trip_id],r.[stop_sequence],r.[location_type],r.[area_id],r.[stop_code],r.[hub_id],r.[arrived_at],r.[departed_at] FOR JSON PATH,WITHOUT_ARRAY_WRAPPER) source_payload,
CONVERT(CHAR(64),'{{ var("t09_processing_version") }}') processing_version,
CONVERT(UNIQUEIDENTIFIER,'{{ var("t09_run_id") }}') run_id,SYSUTCDATETIME() checked_at_utc
FROM {{ ref('nrm_trip_stops') }} n JOIN {{ v31_snapshot_source('trip_stops') }} r ON r._raw_row_id=n._raw_row_id WHERE n._base_disposition='QUARANTINED' 
UNION ALL
SELECT N'pickup_tasks' source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,n._base_disposition final_disposition,
(SELECT r.[pickup_task_id],r.[shipment_id],r.[hub_id],r.[requested_at],r.[trip_id],r.[stop_id],r.[service_start_at],r.[picked_at],r.[task_status] FOR JSON PATH,WITHOUT_ARRAY_WRAPPER) source_payload,
CONVERT(CHAR(64),'{{ var("t09_processing_version") }}') processing_version,
CONVERT(UNIQUEIDENTIFIER,'{{ var("t09_run_id") }}') run_id,SYSUTCDATETIME() checked_at_utc
FROM {{ ref('nrm_pickup_tasks') }} n JOIN {{ v31_snapshot_source('pickup_tasks') }} r ON r._raw_row_id=n._raw_row_id WHERE n._base_disposition='QUARANTINED' 
UNION ALL
SELECT N'hub_events' source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,n._base_disposition final_disposition,
(SELECT r.[event_id],r.[shipment_id],r.[visit_id],r.[hub_id],r.[event_type],r.[event_at],r.[visit_type],r.[sort_task_id] FOR JSON PATH,WITHOUT_ARRAY_WRAPPER) source_payload,
CONVERT(CHAR(64),'{{ var("t09_processing_version") }}') processing_version,
CONVERT(UNIQUEIDENTIFIER,'{{ var("t09_run_id") }}') run_id,SYSUTCDATETIME() checked_at_utc
FROM {{ ref('nrm_hub_events') }} n JOIN {{ v31_snapshot_source('hub_events') }} r ON r._raw_row_id=n._raw_row_id WHERE n._base_disposition='QUARANTINED' 
UNION ALL
SELECT N'sort_tasks' source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,n._base_disposition final_disposition,
(SELECT r.[sort_task_id],r.[shipment_id],r.[visit_id],r.[hub_id],r.[requested_at],r.[employee_id],r.[shift_id],r.[start_at],r.[end_at],r.[task_status] FOR JSON PATH,WITHOUT_ARRAY_WRAPPER) source_payload,
CONVERT(CHAR(64),'{{ var("t09_processing_version") }}') processing_version,
CONVERT(UNIQUEIDENTIFIER,'{{ var("t09_run_id") }}') run_id,SYSUTCDATETIME() checked_at_utc
FROM {{ ref('nrm_sort_tasks') }} n JOIN {{ v31_snapshot_source('sort_tasks') }} r ON r._raw_row_id=n._raw_row_id WHERE n._base_disposition='QUARANTINED' 
UNION ALL
SELECT N'transfer_tasks' source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,n._base_disposition final_disposition,
(SELECT r.[transfer_task_id],r.[shipment_id],r.[from_visit_id],r.[to_visit_id],r.[from_hub_id],r.[to_hub_id],r.[direction],r.[requested_at],r.[ready_at],r.[trip_id],r.[stop_id],r.[departed_at],r.[arrived_at],r.[task_status] FOR JSON PATH,WITHOUT_ARRAY_WRAPPER) source_payload,
CONVERT(CHAR(64),'{{ var("t09_processing_version") }}') processing_version,
CONVERT(UNIQUEIDENTIFIER,'{{ var("t09_run_id") }}') run_id,SYSUTCDATETIME() checked_at_utc
FROM {{ ref('nrm_transfer_tasks') }} n JOIN {{ v31_snapshot_source('transfer_tasks') }} r ON r._raw_row_id=n._raw_row_id WHERE n._base_disposition='QUARANTINED' 
UNION ALL
SELECT N'delivery_tasks' source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,n._base_disposition final_disposition,
(SELECT r.[delivery_task_id],r.[shipment_id],r.[visit_id],r.[hub_id],r.[attempt_no],r.[requested_at],r.[ready_at],r.[trip_id],r.[stop_id],r.[service_start_at],r.[outcome_at],r.[task_status],r.[outcome],r.[failure_reason],r.[cod_collected_vnd] FOR JSON PATH,WITHOUT_ARRAY_WRAPPER) source_payload,
CONVERT(CHAR(64),'{{ var("t09_processing_version") }}') processing_version,
CONVERT(UNIQUEIDENTIFIER,'{{ var("t09_run_id") }}') run_id,SYSUTCDATETIME() checked_at_utc
FROM {{ ref('nrm_delivery_tasks') }} n JOIN {{ v31_snapshot_source('delivery_tasks') }} r ON r._raw_row_id=n._raw_row_id WHERE n._base_disposition='QUARANTINED' 
UNION ALL
SELECT N'return_tasks' source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,n._base_disposition final_disposition,
(SELECT r.[return_task_id],r.[shipment_id],r.[visit_id],r.[hub_id],r.[requested_at],r.[ready_at],r.[trip_id],r.[stop_id],r.[service_start_at],r.[returned_at],r.[task_status],r.[return_reason] FOR JSON PATH,WITHOUT_ARRAY_WRAPPER) source_payload,
CONVERT(CHAR(64),'{{ var("t09_processing_version") }}') processing_version,
CONVERT(UNIQUEIDENTIFIER,'{{ var("t09_run_id") }}') run_id,SYSUTCDATETIME() checked_at_utc
FROM {{ ref('nrm_return_tasks') }} n JOIN {{ v31_snapshot_source('return_tasks') }} r ON r._raw_row_id=n._raw_row_id WHERE n._base_disposition='QUARANTINED' 
