{{ config(materialized='table', schema='transform', pre_hook=v31_transform_guard(), as_columnstore=false) }}
SELECT CONVERT(NVARCHAR(64),N'shipments') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'CHRONOLOGY_CREATED_AT') error_code,CONVERT(NVARCHAR(64),N'promised_delivery_at') field_name,
CONVERT(NVARCHAR(256),r.[promised_delivery_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'created_at <= promised_delivery_at; do not reorder or invent timestamps') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_shipments') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('shipments') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[promised_delivery_at]<n.[created_at]
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'employee_shifts') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'CHRONOLOGY_PLANNED_START_AT') error_code,CONVERT(NVARCHAR(64),N'planned_end_at') field_name,
CONVERT(NVARCHAR(256),r.[planned_end_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'planned_start_at <= planned_end_at; do not reorder or invent timestamps') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_employee_shifts') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('employee_shifts') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[planned_end_at]<n.[planned_start_at]
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'employee_shifts') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'CHRONOLOGY_ACTUAL_START_AT') error_code,CONVERT(NVARCHAR(64),N'actual_end_at') field_name,
CONVERT(NVARCHAR(256),r.[actual_end_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'actual_start_at <= actual_end_at; do not reorder or invent timestamps') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_employee_shifts') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('employee_shifts') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[actual_end_at]<n.[actual_start_at]
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'courier_trips') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'CHRONOLOGY_START_AT') error_code,CONVERT(NVARCHAR(64),N'end_at') field_name,
CONVERT(NVARCHAR(256),r.[end_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'start_at <= end_at; do not reorder or invent timestamps') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('courier_trips') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[end_at]<n.[start_at]
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'trip_stops') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'CHRONOLOGY_ARRIVED_AT') error_code,CONVERT(NVARCHAR(64),N'departed_at') field_name,
CONVERT(NVARCHAR(256),r.[departed_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'arrived_at <= departed_at; do not reorder or invent timestamps') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_trip_stops') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('trip_stops') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[departed_at]<n.[arrived_at]
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'pickup_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'CHRONOLOGY_REQUESTED_AT') error_code,CONVERT(NVARCHAR(64),N'service_start_at') field_name,
CONVERT(NVARCHAR(256),r.[service_start_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'requested_at <= service_start_at; do not reorder or invent timestamps') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_pickup_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('pickup_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[service_start_at]<n.[requested_at]
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'pickup_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'CHRONOLOGY_SERVICE_START_AT') error_code,CONVERT(NVARCHAR(64),N'picked_at') field_name,
CONVERT(NVARCHAR(256),r.[picked_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'service_start_at <= picked_at; do not reorder or invent timestamps') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_pickup_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('pickup_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[picked_at]<n.[service_start_at]
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'sort_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'CHRONOLOGY_REQUESTED_AT') error_code,CONVERT(NVARCHAR(64),N'start_at') field_name,
CONVERT(NVARCHAR(256),r.[start_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'requested_at <= start_at; do not reorder or invent timestamps') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_sort_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('sort_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[start_at]<n.[requested_at]
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'sort_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'CHRONOLOGY_START_AT') error_code,CONVERT(NVARCHAR(64),N'end_at') field_name,
CONVERT(NVARCHAR(256),r.[end_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'start_at <= end_at; do not reorder or invent timestamps') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_sort_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('sort_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[end_at]<n.[start_at]
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'delivery_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'CHRONOLOGY_REQUESTED_AT') error_code,CONVERT(NVARCHAR(64),N'ready_at') field_name,
CONVERT(NVARCHAR(256),r.[ready_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'requested_at <= ready_at; do not reorder or invent timestamps') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('delivery_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[ready_at]<n.[requested_at]
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'delivery_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'CHRONOLOGY_READY_AT') error_code,CONVERT(NVARCHAR(64),N'service_start_at') field_name,
CONVERT(NVARCHAR(256),r.[service_start_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'ready_at <= service_start_at; do not reorder or invent timestamps') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('delivery_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[service_start_at]<n.[ready_at]
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'delivery_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'CHRONOLOGY_SERVICE_START_AT') error_code,CONVERT(NVARCHAR(64),N'outcome_at') field_name,
CONVERT(NVARCHAR(256),r.[outcome_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'service_start_at <= outcome_at; do not reorder or invent timestamps') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('delivery_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[outcome_at]<n.[service_start_at]
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'return_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'CHRONOLOGY_REQUESTED_AT') error_code,CONVERT(NVARCHAR(64),N'ready_at') field_name,
CONVERT(NVARCHAR(256),r.[ready_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'requested_at <= ready_at; do not reorder or invent timestamps') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_return_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('return_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[ready_at]<n.[requested_at]
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'return_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'CHRONOLOGY_READY_AT') error_code,CONVERT(NVARCHAR(64),N'service_start_at') field_name,
CONVERT(NVARCHAR(256),r.[service_start_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'ready_at <= service_start_at; do not reorder or invent timestamps') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_return_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('return_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[service_start_at]<n.[ready_at]
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'return_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'CHRONOLOGY_SERVICE_START_AT') error_code,CONVERT(NVARCHAR(64),N'returned_at') field_name,
CONVERT(NVARCHAR(256),r.[returned_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'service_start_at <= returned_at; do not reorder or invent timestamps') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_return_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('return_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[returned_at]<n.[service_start_at]
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'transfer_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'CHRONOLOGY_REQUESTED_AT') error_code,CONVERT(NVARCHAR(64),N'ready_at') field_name,
CONVERT(NVARCHAR(256),r.[ready_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'requested_at <= ready_at; do not reorder or invent timestamps') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_transfer_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('transfer_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[ready_at]<n.[requested_at]
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'transfer_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'CHRONOLOGY_READY_AT') error_code,CONVERT(NVARCHAR(64),N'departed_at') field_name,
CONVERT(NVARCHAR(256),r.[departed_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'ready_at <= departed_at; do not reorder or invent timestamps') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_transfer_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('transfer_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[departed_at]<n.[ready_at]
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'transfer_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'CHRONOLOGY_DEPARTED_AT') error_code,CONVERT(NVARCHAR(64),N'arrived_at') field_name,
CONVERT(NVARCHAR(256),r.[arrived_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'departed_at <= arrived_at; do not reorder or invent timestamps') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_transfer_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('transfer_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[arrived_at]<n.[departed_at]
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'employee_shifts') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'ALTERNATE_GRAIN_CONFLICT') error_code,CONVERT(NVARCHAR(64),N'_relationship') field_name,
CONVERT(NVARCHAR(256),CONVERT(NVARCHAR(256),n._raw_row_id)) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'ambiguous natural grain: employee_id,work_date') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_employee_shifts') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('employee_shifts') }} r ON r._raw_row_id=n._raw_row_id 
WHERE EXISTS(SELECT 1 FROM (SELECT * FROM {{ ref('nrm_employee_shifts') }} WHERE _base_disposition='KEEP') other WHERE n.[employee_id]=other.[employee_id] AND n.[work_date]=other.[work_date] AND other._raw_row_id<>n._raw_row_id)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'trip_stops') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'ALTERNATE_GRAIN_CONFLICT') error_code,CONVERT(NVARCHAR(64),N'_relationship') field_name,
CONVERT(NVARCHAR(256),CONVERT(NVARCHAR(256),n._raw_row_id)) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'ambiguous natural grain: trip_id,stop_sequence') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_trip_stops') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('trip_stops') }} r ON r._raw_row_id=n._raw_row_id 
WHERE EXISTS(SELECT 1 FROM (SELECT * FROM {{ ref('nrm_trip_stops') }} WHERE _base_disposition='KEEP') other WHERE n.[trip_id]=other.[trip_id] AND n.[stop_sequence]=other.[stop_sequence] AND other._raw_row_id<>n._raw_row_id)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'pickup_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'ALTERNATE_GRAIN_CONFLICT') error_code,CONVERT(NVARCHAR(64),N'_relationship') field_name,
CONVERT(NVARCHAR(256),CONVERT(NVARCHAR(256),n._raw_row_id)) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'ambiguous natural grain: shipment_id') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_pickup_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('pickup_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE EXISTS(SELECT 1 FROM (SELECT * FROM {{ ref('nrm_pickup_tasks') }} WHERE _base_disposition='KEEP') other WHERE n.[shipment_id]=other.[shipment_id] AND other._raw_row_id<>n._raw_row_id)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'hub_events') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'ALTERNATE_GRAIN_CONFLICT') error_code,CONVERT(NVARCHAR(64),N'_relationship') field_name,
CONVERT(NVARCHAR(256),CONVERT(NVARCHAR(256),n._raw_row_id)) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'ambiguous natural grain: visit_id,event_type') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_hub_events') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('hub_events') }} r ON r._raw_row_id=n._raw_row_id 
WHERE EXISTS(SELECT 1 FROM (SELECT * FROM {{ ref('nrm_hub_events') }} WHERE _base_disposition='KEEP') other WHERE n.[visit_id]=other.[visit_id] AND n.[event_type]=other.[event_type] AND other._raw_row_id<>n._raw_row_id)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'sort_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'ALTERNATE_GRAIN_CONFLICT') error_code,CONVERT(NVARCHAR(64),N'_relationship') field_name,
CONVERT(NVARCHAR(256),CONVERT(NVARCHAR(256),n._raw_row_id)) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'ambiguous natural grain: visit_id') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_sort_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('sort_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE EXISTS(SELECT 1 FROM (SELECT * FROM {{ ref('nrm_sort_tasks') }} WHERE _base_disposition='KEEP') other WHERE n.[visit_id]=other.[visit_id] AND other._raw_row_id<>n._raw_row_id)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'delivery_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'ALTERNATE_GRAIN_CONFLICT') error_code,CONVERT(NVARCHAR(64),N'_relationship') field_name,
CONVERT(NVARCHAR(256),CONVERT(NVARCHAR(256),n._raw_row_id)) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'ambiguous natural grain: shipment_id,attempt_no') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('delivery_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE EXISTS(SELECT 1 FROM (SELECT * FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP') other WHERE n.[shipment_id]=other.[shipment_id] AND n.[attempt_no]=other.[attempt_no] AND other._raw_row_id<>n._raw_row_id)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'return_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'ALTERNATE_GRAIN_CONFLICT') error_code,CONVERT(NVARCHAR(64),N'_relationship') field_name,
CONVERT(NVARCHAR(256),CONVERT(NVARCHAR(256),n._raw_row_id)) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'ambiguous natural grain: shipment_id') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_return_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('return_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE EXISTS(SELECT 1 FROM (SELECT * FROM {{ ref('nrm_return_tasks') }} WHERE _base_disposition='KEEP') other WHERE n.[shipment_id]=other.[shipment_id] AND other._raw_row_id<>n._raw_row_id)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'employee_shifts') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'OUTSIDE_OBSERVATION') error_code,CONVERT(NVARCHAR(64),N'actual_start_at') field_name,
CONVERT(NVARCHAR(256),r.[actual_start_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'OUTSIDE_OBSERVATION') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_employee_shifts') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('employee_shifts') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[actual_start_at]<CONVERT(DATETIME2(0),'2024-01-01',23) OR n.[actual_start_at]>=CONVERT(DATETIME2(0),'2026-01-01',23)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'employee_shifts') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'OUTSIDE_OBSERVATION') error_code,CONVERT(NVARCHAR(64),N'actual_end_at') field_name,
CONVERT(NVARCHAR(256),r.[actual_end_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'OUTSIDE_OBSERVATION') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_employee_shifts') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('employee_shifts') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[actual_end_at]<CONVERT(DATETIME2(0),'2024-01-01',23) OR n.[actual_end_at]>=CONVERT(DATETIME2(0),'2026-01-01',23)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'shipments') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'OUTSIDE_OBSERVATION') error_code,CONVERT(NVARCHAR(64),N'created_at') field_name,
CONVERT(NVARCHAR(256),r.[created_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'OUTSIDE_OBSERVATION') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_shipments') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('shipments') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[created_at]<CONVERT(DATETIME2(0),'2024-01-01',23) OR n.[created_at]>=CONVERT(DATETIME2(0),'2026-01-01',23)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'courier_trips') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'OUTSIDE_OBSERVATION') error_code,CONVERT(NVARCHAR(64),N'start_at') field_name,
CONVERT(NVARCHAR(256),r.[start_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'OUTSIDE_OBSERVATION') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('courier_trips') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[start_at]<CONVERT(DATETIME2(0),'2024-01-01',23) OR n.[start_at]>=CONVERT(DATETIME2(0),'2026-01-01',23)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'courier_trips') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'OUTSIDE_OBSERVATION') error_code,CONVERT(NVARCHAR(64),N'end_at') field_name,
CONVERT(NVARCHAR(256),r.[end_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'OUTSIDE_OBSERVATION') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('courier_trips') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[end_at]<CONVERT(DATETIME2(0),'2024-01-01',23) OR n.[end_at]>=CONVERT(DATETIME2(0),'2026-01-01',23)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'trip_stops') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'OUTSIDE_OBSERVATION') error_code,CONVERT(NVARCHAR(64),N'arrived_at') field_name,
CONVERT(NVARCHAR(256),r.[arrived_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'OUTSIDE_OBSERVATION') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_trip_stops') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('trip_stops') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[arrived_at]<CONVERT(DATETIME2(0),'2024-01-01',23) OR n.[arrived_at]>=CONVERT(DATETIME2(0),'2026-01-01',23)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'trip_stops') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'OUTSIDE_OBSERVATION') error_code,CONVERT(NVARCHAR(64),N'departed_at') field_name,
CONVERT(NVARCHAR(256),r.[departed_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'OUTSIDE_OBSERVATION') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_trip_stops') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('trip_stops') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[departed_at]<CONVERT(DATETIME2(0),'2024-01-01',23) OR n.[departed_at]>=CONVERT(DATETIME2(0),'2026-01-01',23)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'pickup_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'OUTSIDE_OBSERVATION') error_code,CONVERT(NVARCHAR(64),N'requested_at') field_name,
CONVERT(NVARCHAR(256),r.[requested_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'OUTSIDE_OBSERVATION') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_pickup_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('pickup_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[requested_at]<CONVERT(DATETIME2(0),'2024-01-01',23) OR n.[requested_at]>=CONVERT(DATETIME2(0),'2026-01-01',23)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'pickup_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'OUTSIDE_OBSERVATION') error_code,CONVERT(NVARCHAR(64),N'service_start_at') field_name,
CONVERT(NVARCHAR(256),r.[service_start_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'OUTSIDE_OBSERVATION') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_pickup_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('pickup_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[service_start_at]<CONVERT(DATETIME2(0),'2024-01-01',23) OR n.[service_start_at]>=CONVERT(DATETIME2(0),'2026-01-01',23)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'pickup_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'OUTSIDE_OBSERVATION') error_code,CONVERT(NVARCHAR(64),N'picked_at') field_name,
CONVERT(NVARCHAR(256),r.[picked_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'OUTSIDE_OBSERVATION') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_pickup_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('pickup_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[picked_at]<CONVERT(DATETIME2(0),'2024-01-01',23) OR n.[picked_at]>=CONVERT(DATETIME2(0),'2026-01-01',23)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'hub_events') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'OUTSIDE_OBSERVATION') error_code,CONVERT(NVARCHAR(64),N'event_at') field_name,
CONVERT(NVARCHAR(256),r.[event_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'OUTSIDE_OBSERVATION') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_hub_events') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('hub_events') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[event_at]<CONVERT(DATETIME2(0),'2024-01-01',23) OR n.[event_at]>=CONVERT(DATETIME2(0),'2026-01-01',23)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'sort_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'OUTSIDE_OBSERVATION') error_code,CONVERT(NVARCHAR(64),N'requested_at') field_name,
CONVERT(NVARCHAR(256),r.[requested_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'OUTSIDE_OBSERVATION') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_sort_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('sort_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[requested_at]<CONVERT(DATETIME2(0),'2024-01-01',23) OR n.[requested_at]>=CONVERT(DATETIME2(0),'2026-01-01',23)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'sort_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'OUTSIDE_OBSERVATION') error_code,CONVERT(NVARCHAR(64),N'start_at') field_name,
CONVERT(NVARCHAR(256),r.[start_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'OUTSIDE_OBSERVATION') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_sort_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('sort_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[start_at]<CONVERT(DATETIME2(0),'2024-01-01',23) OR n.[start_at]>=CONVERT(DATETIME2(0),'2026-01-01',23)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'sort_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'OUTSIDE_OBSERVATION') error_code,CONVERT(NVARCHAR(64),N'end_at') field_name,
CONVERT(NVARCHAR(256),r.[end_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'OUTSIDE_OBSERVATION') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_sort_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('sort_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[end_at]<CONVERT(DATETIME2(0),'2024-01-01',23) OR n.[end_at]>=CONVERT(DATETIME2(0),'2026-01-01',23)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'transfer_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'OUTSIDE_OBSERVATION') error_code,CONVERT(NVARCHAR(64),N'requested_at') field_name,
CONVERT(NVARCHAR(256),r.[requested_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'OUTSIDE_OBSERVATION') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_transfer_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('transfer_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[requested_at]<CONVERT(DATETIME2(0),'2024-01-01',23) OR n.[requested_at]>=CONVERT(DATETIME2(0),'2026-01-01',23)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'transfer_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'OUTSIDE_OBSERVATION') error_code,CONVERT(NVARCHAR(64),N'departed_at') field_name,
CONVERT(NVARCHAR(256),r.[departed_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'OUTSIDE_OBSERVATION') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_transfer_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('transfer_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[departed_at]<CONVERT(DATETIME2(0),'2024-01-01',23) OR n.[departed_at]>=CONVERT(DATETIME2(0),'2026-01-01',23)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'transfer_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'OUTSIDE_OBSERVATION') error_code,CONVERT(NVARCHAR(64),N'arrived_at') field_name,
CONVERT(NVARCHAR(256),r.[arrived_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'OUTSIDE_OBSERVATION') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_transfer_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('transfer_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[arrived_at]<CONVERT(DATETIME2(0),'2024-01-01',23) OR n.[arrived_at]>=CONVERT(DATETIME2(0),'2026-01-01',23)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'delivery_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'OUTSIDE_OBSERVATION') error_code,CONVERT(NVARCHAR(64),N'requested_at') field_name,
CONVERT(NVARCHAR(256),r.[requested_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'OUTSIDE_OBSERVATION') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('delivery_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[requested_at]<CONVERT(DATETIME2(0),'2024-01-01',23) OR n.[requested_at]>=CONVERT(DATETIME2(0),'2026-01-01',23)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'delivery_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'OUTSIDE_OBSERVATION') error_code,CONVERT(NVARCHAR(64),N'service_start_at') field_name,
CONVERT(NVARCHAR(256),r.[service_start_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'OUTSIDE_OBSERVATION') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('delivery_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[service_start_at]<CONVERT(DATETIME2(0),'2024-01-01',23) OR n.[service_start_at]>=CONVERT(DATETIME2(0),'2026-01-01',23)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'delivery_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'OUTSIDE_OBSERVATION') error_code,CONVERT(NVARCHAR(64),N'outcome_at') field_name,
CONVERT(NVARCHAR(256),r.[outcome_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'OUTSIDE_OBSERVATION') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('delivery_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[outcome_at]<CONVERT(DATETIME2(0),'2024-01-01',23) OR n.[outcome_at]>=CONVERT(DATETIME2(0),'2026-01-01',23)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'return_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'OUTSIDE_OBSERVATION') error_code,CONVERT(NVARCHAR(64),N'requested_at') field_name,
CONVERT(NVARCHAR(256),r.[requested_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'OUTSIDE_OBSERVATION') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_return_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('return_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[requested_at]<CONVERT(DATETIME2(0),'2024-01-01',23) OR n.[requested_at]>=CONVERT(DATETIME2(0),'2026-01-01',23)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'return_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'OUTSIDE_OBSERVATION') error_code,CONVERT(NVARCHAR(64),N'service_start_at') field_name,
CONVERT(NVARCHAR(256),r.[service_start_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'OUTSIDE_OBSERVATION') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_return_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('return_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[service_start_at]<CONVERT(DATETIME2(0),'2024-01-01',23) OR n.[service_start_at]>=CONVERT(DATETIME2(0),'2026-01-01',23)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'return_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'OUTSIDE_OBSERVATION') error_code,CONVERT(NVARCHAR(64),N'returned_at') field_name,
CONVERT(NVARCHAR(256),r.[returned_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'OUTSIDE_OBSERVATION') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_return_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('return_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.[returned_at]<CONVERT(DATETIME2(0),'2024-01-01',23) OR n.[returned_at]>=CONVERT(DATETIME2(0),'2026-01-01',23)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'areas') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'AREA_HUB_CITY') error_code,CONVERT(NVARCHAR(64),N'hub_id') field_name,
CONVERT(NVARCHAR(256),r.[hub_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'AREA_HUB_CITY') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_areas') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('areas') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_hubs') }} WHERE _base_disposition='KEEP') h ON n.hub_id=h.hub_id
WHERE n.city_id<>h.city_id
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'shipments') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'SHIPMENT_SENDER_HUB') error_code,CONVERT(NVARCHAR(64),N'origin_hub_id') field_name,
CONVERT(NVARCHAR(256),r.[origin_hub_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'SHIPMENT_SENDER_HUB') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_shipments') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('shipments') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_areas') }} WHERE _base_disposition='KEEP') a ON a.area_id=n.sender_area_id
WHERE n.origin_hub_id<>a.hub_id
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'shipments') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'SHIPMENT_RECEIVER_HUB') error_code,CONVERT(NVARCHAR(64),N'destination_hub_id') field_name,
CONVERT(NVARCHAR(256),r.[destination_hub_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'SHIPMENT_RECEIVER_HUB') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_shipments') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('shipments') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_areas') }} WHERE _base_disposition='KEEP') a ON a.area_id=n.receiver_area_id
WHERE n.destination_hub_id<>a.hub_id
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'shipments') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'CROSS_CITY') error_code,CONVERT(NVARCHAR(64),N'destination_hub_id') field_name,
CONVERT(NVARCHAR(256),r.[destination_hub_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'CROSS_CITY') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_shipments') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('shipments') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_hubs') }} WHERE _base_disposition='KEEP') h ON h.hub_id=n.origin_hub_id JOIN (SELECT * FROM {{ ref('nrm_hubs') }} WHERE _base_disposition='KEEP') d ON d.hub_id=n.destination_hub_id
WHERE h.city_id<>d.city_id
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'employee_shifts') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'EMPLOYEE_ASSIGNMENT') error_code,CONVERT(NVARCHAR(64),N'employee_id') field_name,
CONVERT(NVARCHAR(256),r.[employee_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'EMPLOYEE_ASSIGNMENT') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_employee_shifts') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('employee_shifts') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_employees') }} WHERE _base_disposition='KEEP') e ON e.employee_id=n.employee_id
WHERE n.hub_id<>e.hub_id OR n.role<>e.role
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'employee_shifts') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'SHIFT_DATE') error_code,CONVERT(NVARCHAR(64),N'work_date') field_name,
CONVERT(NVARCHAR(256),r.[work_date]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'SHIFT_DATE') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_employee_shifts') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('employee_shifts') }} r ON r._raw_row_id=n._raw_row_id 
WHERE (n.planned_start_at IS NOT NULL AND CONVERT(DATE,n.planned_start_at)<>n.work_date) OR (n.actual_start_at IS NOT NULL AND CONVERT(DATE,n.actual_start_at)<>n.work_date)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'employee_shifts') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'WORKED_ZERO_DURATION') error_code,CONVERT(NVARCHAR(64),N'actual_end_at') field_name,
CONVERT(NVARCHAR(256),r.[actual_end_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'WORKED_ZERO_DURATION') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_employee_shifts') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('employee_shifts') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.shift_status='WORKED' AND n.actual_end_at=n.actual_start_at
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'employee_shifts') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'SHIFT_HIRE_DATE') error_code,CONVERT(NVARCHAR(64),N'work_date') field_name,
CONVERT(NVARCHAR(256),r.[work_date]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'SHIFT_HIRE_DATE') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_employee_shifts') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('employee_shifts') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_employees') }} WHERE _base_disposition='KEEP') e ON e.employee_id=n.employee_id
WHERE n.work_date<e.hire_date
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'courier_trips') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'PARCEL_LIMIT') error_code,CONVERT(NVARCHAR(64),N'parcel_limit') field_name,
CONVERT(NVARCHAR(256),r.[parcel_limit]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'PARCEL_LIMIT') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('courier_trips') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.parcel_limit<>CASE n.trip_type WHEN 'PICKUP' THEN 10 WHEN 'DELIVERY' THEN 12 WHEN 'TRANSFER' THEN 40 END
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'courier_trips') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'TRIP_SHIFT') error_code,CONVERT(NVARCHAR(64),N'shift_id') field_name,
CONVERT(NVARCHAR(256),r.[shift_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'same known employee/hub/role, WORKED, complete valid positive shift; operation within shift') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('courier_trips') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_employee_shifts') }} WHERE _base_disposition='KEEP') s ON n.shift_id=s.shift_id
WHERE n.employee_id IS NULL OR s.employee_id IS NULL OR n.employee_id<>s.employee_id OR n.base_hub_id<>s.hub_id OR n.trip_type<>s.role OR s.shift_status<>'WORKED' OR n.start_at<s.actual_start_at OR n.end_at>s.actual_end_at OR s.actual_start_at IS NULL OR s.actual_end_at IS NULL OR s.actual_end_at<=s.actual_start_at
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'courier_trips') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'TRIP_ROUTE') error_code,CONVERT(NVARCHAR(64),N'destination_hub_id') field_name,
CONVERT(NVARCHAR(256),r.[destination_hub_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'TRIP_ROUTE') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('courier_trips') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_hubs') }} WHERE _base_disposition='KEEP') a ON a.hub_id=n.base_hub_id JOIN (SELECT * FROM {{ ref('nrm_hubs') }} WHERE _base_disposition='KEEP') b ON b.hub_id=n.destination_hub_id
WHERE n.base_hub_id=n.destination_hub_id OR a.city_id<>b.city_id
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'trip_stops') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'STOP_ROUTE') error_code,CONVERT(NVARCHAR(64),N'area_id') field_name,
CONVERT(NVARCHAR(256),r.[area_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'STOP_ROUTE') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_trip_stops') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('trip_stops') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') t ON t.trip_id=n.trip_id
WHERE (n.location_type='AREA' AND (t.trip_type='TRANSFER' OR n.area_id<>t.area_id)) OR (n.location_type='HUB' AND (t.trip_type<>'TRANSFER' OR n.hub_id<>t.destination_hub_id))
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'trip_stops') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'STOP_TRIP_TIME') error_code,CONVERT(NVARCHAR(64),N'arrived_at') field_name,
CONVERT(NVARCHAR(256),r.[arrived_at]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'STOP_TRIP_TIME') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_trip_stops') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('trip_stops') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') t ON t.trip_id=n.trip_id
WHERE n.arrived_at<t.start_at OR n.departed_at>t.end_at
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'trip_stops') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'STOP_SEQUENCE') error_code,CONVERT(NVARCHAR(64),N'stop_sequence') field_name,
CONVERT(NVARCHAR(256),r.[stop_sequence]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'STOP_SEQUENCE') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_trip_stops') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('trip_stops') }} r ON r._raw_row_id=n._raw_row_id 
WHERE EXISTS(SELECT 1 FROM (SELECT * FROM {{ ref('nrm_trip_stops') }} WHERE _base_disposition='KEEP') p WHERE p.trip_id=n.trip_id AND p.stop_sequence=n.stop_sequence-1 AND p.departed_at>n.arrived_at)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'pickup_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'BEFORE_ORDER') error_code,CONVERT(NVARCHAR(64),N'picked_at') field_name,
CONVERT(NVARCHAR(256),r.[picked_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'BEFORE_ORDER') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_pickup_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('pickup_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_shipments') }} WHERE _base_disposition='KEEP') s ON s.shipment_id=n.shipment_id
WHERE n.[picked_at]<s.created_at
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'pickup_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'TASK_TRIP_LINK') error_code,CONVERT(NVARCHAR(64),N'trip_id') field_name,
CONVERT(NVARCHAR(256),r.[trip_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'TASK_TRIP_LINK') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_pickup_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('pickup_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') t ON t.trip_id=n.trip_id
WHERE t.trip_type<>'PICKUP' OR n.hub_id<>t.base_hub_id
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'pickup_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'TASK_STOP_LINK') error_code,CONVERT(NVARCHAR(64),N'stop_id') field_name,
CONVERT(NVARCHAR(256),r.[stop_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'TASK_STOP_LINK') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_pickup_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('pickup_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_trip_stops') }} WHERE _base_disposition='KEEP') p ON p.stop_id=n.stop_id
WHERE p.trip_id<>n.trip_id
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'pickup_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'TASK_STOP_GEOGRAPHY') error_code,CONVERT(NVARCHAR(64),N'stop_id') field_name,
CONVERT(NVARCHAR(256),r.[stop_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'TASK_STOP_GEOGRAPHY') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_pickup_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('pickup_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_trip_stops') }} WHERE _base_disposition='KEEP') p ON p.stop_id=n.stop_id JOIN (SELECT * FROM {{ ref('nrm_shipments') }} WHERE _base_disposition='KEEP') s ON s.shipment_id=n.shipment_id
WHERE p.location_type<>'AREA' OR p.area_id<>s.sender_area_id OR p.stop_code<>s.sender_stop_code
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'pickup_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'TASK_SERVICE_TIME') error_code,CONVERT(NVARCHAR(64),N'picked_at') field_name,
CONVERT(NVARCHAR(256),r.[picked_at]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'TASK_SERVICE_TIME') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_pickup_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('pickup_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_trip_stops') }} WHERE _base_disposition='KEEP') p ON p.stop_id=n.stop_id
WHERE n.service_start_at<p.arrived_at OR n.[picked_at]>p.departed_at
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'pickup_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'TASK_DEPARTURE_READY') error_code,CONVERT(NVARCHAR(64),N'requested_at') field_name,
CONVERT(NVARCHAR(256),r.[requested_at]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'TASK_DEPARTURE_READY') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_pickup_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('pickup_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') t ON t.trip_id=n.trip_id
WHERE n.requested_at>t.start_at
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'pickup_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'COMPLETION_UNKNOWN') error_code,CONVERT(NVARCHAR(64),N'picked_at') field_name,
CONVERT(NVARCHAR(256),r.[picked_at]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'completed status with missing/invalid completion is UNKNOWN timing, never pending') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_pickup_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('pickup_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.task_status='COMPLETED' AND n.[picked_at] IS NULL
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'sort_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'BEFORE_ORDER') error_code,CONVERT(NVARCHAR(64),N'end_at') field_name,
CONVERT(NVARCHAR(256),r.[end_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'BEFORE_ORDER') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_sort_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('sort_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_shipments') }} WHERE _base_disposition='KEEP') s ON s.shipment_id=n.shipment_id
WHERE n.[end_at]<s.created_at
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'delivery_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'BEFORE_ORDER') error_code,CONVERT(NVARCHAR(64),N'outcome_at') field_name,
CONVERT(NVARCHAR(256),r.[outcome_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'BEFORE_ORDER') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('delivery_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_shipments') }} WHERE _base_disposition='KEEP') s ON s.shipment_id=n.shipment_id
WHERE n.[outcome_at]<s.created_at
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'delivery_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'TASK_TRIP_LINK') error_code,CONVERT(NVARCHAR(64),N'trip_id') field_name,
CONVERT(NVARCHAR(256),r.[trip_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'TASK_TRIP_LINK') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('delivery_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') t ON t.trip_id=n.trip_id
WHERE t.trip_type<>'DELIVERY' OR n.hub_id<>t.base_hub_id
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'delivery_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'TASK_STOP_LINK') error_code,CONVERT(NVARCHAR(64),N'stop_id') field_name,
CONVERT(NVARCHAR(256),r.[stop_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'TASK_STOP_LINK') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('delivery_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_trip_stops') }} WHERE _base_disposition='KEEP') p ON p.stop_id=n.stop_id
WHERE p.trip_id<>n.trip_id
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'delivery_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'TASK_STOP_GEOGRAPHY') error_code,CONVERT(NVARCHAR(64),N'stop_id') field_name,
CONVERT(NVARCHAR(256),r.[stop_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'TASK_STOP_GEOGRAPHY') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('delivery_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_trip_stops') }} WHERE _base_disposition='KEEP') p ON p.stop_id=n.stop_id JOIN (SELECT * FROM {{ ref('nrm_shipments') }} WHERE _base_disposition='KEEP') s ON s.shipment_id=n.shipment_id
WHERE p.location_type<>'AREA' OR p.area_id<>s.receiver_area_id OR p.stop_code<>s.receiver_stop_code
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'delivery_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'TASK_SERVICE_TIME') error_code,CONVERT(NVARCHAR(64),N'outcome_at') field_name,
CONVERT(NVARCHAR(256),r.[outcome_at]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'TASK_SERVICE_TIME') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('delivery_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_trip_stops') }} WHERE _base_disposition='KEEP') p ON p.stop_id=n.stop_id
WHERE n.service_start_at<p.arrived_at OR n.[outcome_at]>p.departed_at
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'delivery_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'TASK_DEPARTURE_READY') error_code,CONVERT(NVARCHAR(64),N'ready_at') field_name,
CONVERT(NVARCHAR(256),r.[ready_at]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'TASK_DEPARTURE_READY') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('delivery_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') t ON t.trip_id=n.trip_id
WHERE n.ready_at>t.start_at
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'delivery_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'COMPLETION_UNKNOWN') error_code,CONVERT(NVARCHAR(64),N'outcome_at') field_name,
CONVERT(NVARCHAR(256),r.[outcome_at]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'completed status with missing/invalid completion is UNKNOWN timing, never pending') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('delivery_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.task_status='COMPLETED' AND n.[outcome_at] IS NULL
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'return_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'BEFORE_ORDER') error_code,CONVERT(NVARCHAR(64),N'returned_at') field_name,
CONVERT(NVARCHAR(256),r.[returned_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'BEFORE_ORDER') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_return_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('return_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_shipments') }} WHERE _base_disposition='KEEP') s ON s.shipment_id=n.shipment_id
WHERE n.[returned_at]<s.created_at
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'return_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'TASK_TRIP_LINK') error_code,CONVERT(NVARCHAR(64),N'trip_id') field_name,
CONVERT(NVARCHAR(256),r.[trip_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'TASK_TRIP_LINK') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_return_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('return_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') t ON t.trip_id=n.trip_id
WHERE t.trip_type<>'DELIVERY' OR n.hub_id<>t.base_hub_id
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'return_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'TASK_STOP_LINK') error_code,CONVERT(NVARCHAR(64),N'stop_id') field_name,
CONVERT(NVARCHAR(256),r.[stop_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'TASK_STOP_LINK') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_return_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('return_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_trip_stops') }} WHERE _base_disposition='KEEP') p ON p.stop_id=n.stop_id
WHERE p.trip_id<>n.trip_id
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'return_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'TASK_STOP_GEOGRAPHY') error_code,CONVERT(NVARCHAR(64),N'stop_id') field_name,
CONVERT(NVARCHAR(256),r.[stop_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'TASK_STOP_GEOGRAPHY') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_return_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('return_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_trip_stops') }} WHERE _base_disposition='KEEP') p ON p.stop_id=n.stop_id JOIN (SELECT * FROM {{ ref('nrm_shipments') }} WHERE _base_disposition='KEEP') s ON s.shipment_id=n.shipment_id
WHERE p.location_type<>'AREA' OR p.area_id<>s.sender_area_id OR p.stop_code<>s.sender_stop_code
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'return_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'TASK_SERVICE_TIME') error_code,CONVERT(NVARCHAR(64),N'returned_at') field_name,
CONVERT(NVARCHAR(256),r.[returned_at]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'TASK_SERVICE_TIME') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_return_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('return_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_trip_stops') }} WHERE _base_disposition='KEEP') p ON p.stop_id=n.stop_id
WHERE n.service_start_at<p.arrived_at OR n.[returned_at]>p.departed_at
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'return_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'TASK_DEPARTURE_READY') error_code,CONVERT(NVARCHAR(64),N'ready_at') field_name,
CONVERT(NVARCHAR(256),r.[ready_at]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'TASK_DEPARTURE_READY') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_return_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('return_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') t ON t.trip_id=n.trip_id
WHERE n.ready_at>t.start_at
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'return_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'COMPLETION_UNKNOWN') error_code,CONVERT(NVARCHAR(64),N'returned_at') field_name,
CONVERT(NVARCHAR(256),r.[returned_at]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'completed status with missing/invalid completion is UNKNOWN timing, never pending') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_return_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('return_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.task_status='COMPLETED' AND n.[returned_at] IS NULL
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'transfer_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'BEFORE_ORDER') error_code,CONVERT(NVARCHAR(64),N'arrived_at') field_name,
CONVERT(NVARCHAR(256),r.[arrived_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'BEFORE_ORDER') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_transfer_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('transfer_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_shipments') }} WHERE _base_disposition='KEEP') s ON s.shipment_id=n.shipment_id
WHERE n.[arrived_at]<s.created_at
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'transfer_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'TASK_TRIP_LINK') error_code,CONVERT(NVARCHAR(64),N'trip_id') field_name,
CONVERT(NVARCHAR(256),r.[trip_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'TASK_TRIP_LINK') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_transfer_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('transfer_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') t ON t.trip_id=n.trip_id
WHERE t.trip_type<>'TRANSFER' OR n.from_hub_id<>t.base_hub_id
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'transfer_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'TASK_STOP_LINK') error_code,CONVERT(NVARCHAR(64),N'stop_id') field_name,
CONVERT(NVARCHAR(256),r.[stop_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'TASK_STOP_LINK') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_transfer_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('transfer_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_trip_stops') }} WHERE _base_disposition='KEEP') p ON p.stop_id=n.stop_id
WHERE p.trip_id<>n.trip_id
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'transfer_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'TRANSFER_TRIP_TIMES') error_code,CONVERT(NVARCHAR(64),N'arrived_at') field_name,
CONVERT(NVARCHAR(256),r.[arrived_at]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'TRANSFER_TRIP_TIMES') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_transfer_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('transfer_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') t ON t.trip_id=n.trip_id JOIN (SELECT * FROM {{ ref('nrm_trip_stops') }} WHERE _base_disposition='KEEP') p ON p.stop_id=n.stop_id
WHERE n.departed_at<>t.start_at OR n.arrived_at<>p.departed_at OR n.to_hub_id<>t.destination_hub_id
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'transfer_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'COMPLETION_UNKNOWN') error_code,CONVERT(NVARCHAR(64),N'arrived_at') field_name,
CONVERT(NVARCHAR(256),r.[arrived_at]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'completed status with missing/invalid completion is UNKNOWN timing, never pending') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_transfer_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('transfer_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.task_status='COMPLETED' AND n.[arrived_at] IS NULL
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'delivery_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'VISIT_LINK') error_code,CONVERT(NVARCHAR(64),N'visit_id') field_name,
CONVERT(NVARCHAR(256),r.[visit_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'VISIT_LINK') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('delivery_tasks') }} r ON r._raw_row_id=n._raw_row_id LEFT JOIN {{ ref('dq_visit_context') }} v ON v.visit_id=n.visit_id
WHERE v.visit_id IS NULL OR v.shipment_id<>n.shipment_id OR v.hub_id<>n.hub_id OR v.shipment_versions<>1 OR v.hub_versions<>1
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'return_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'VISIT_LINK') error_code,CONVERT(NVARCHAR(64),N'visit_id') field_name,
CONVERT(NVARCHAR(256),r.[visit_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'VISIT_LINK') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_return_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('return_tasks') }} r ON r._raw_row_id=n._raw_row_id LEFT JOIN {{ ref('dq_visit_context') }} v ON v.visit_id=n.visit_id
WHERE v.visit_id IS NULL OR v.shipment_id<>n.shipment_id OR v.hub_id<>n.hub_id OR v.shipment_versions<>1 OR v.hub_versions<>1
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'sort_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'VISIT_LINK') error_code,CONVERT(NVARCHAR(64),N'visit_id') field_name,
CONVERT(NVARCHAR(256),r.[visit_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'VISIT_LINK') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_sort_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('sort_tasks') }} r ON r._raw_row_id=n._raw_row_id LEFT JOIN {{ ref('dq_visit_context') }} v ON v.visit_id=n.visit_id
WHERE v.visit_id IS NULL OR v.shipment_id<>n.shipment_id OR v.hub_id<>n.hub_id OR v.shipment_versions<>1 OR v.hub_versions<>1
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'transfer_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'TRANSFER_VISIT_FROM') error_code,CONVERT(NVARCHAR(64),N'from_visit_id') field_name,
CONVERT(NVARCHAR(256),r.[from_visit_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'TRANSFER_VISIT_FROM') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_transfer_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('transfer_tasks') }} r ON r._raw_row_id=n._raw_row_id LEFT JOIN {{ ref('dq_visit_context') }} v ON v.visit_id=n.from_visit_id
WHERE n.from_visit_id IS NOT NULL AND (v.visit_id IS NULL OR v.shipment_id<>n.shipment_id OR v.hub_id<>n.from_hub_id)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'transfer_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'TRANSFER_VISIT_TO') error_code,CONVERT(NVARCHAR(64),N'to_visit_id') field_name,
CONVERT(NVARCHAR(256),r.[to_visit_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'TRANSFER_VISIT_TO') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_transfer_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('transfer_tasks') }} r ON r._raw_row_id=n._raw_row_id LEFT JOIN {{ ref('dq_visit_context') }} v ON v.visit_id=n.to_visit_id
WHERE n.to_visit_id IS NOT NULL AND (v.visit_id IS NULL OR v.shipment_id<>n.shipment_id OR v.hub_id<>n.to_hub_id)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'transfer_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'TRANSFER_DIRECTION') error_code,CONVERT(NVARCHAR(64),N'to_hub_id') field_name,
CONVERT(NVARCHAR(256),r.[to_hub_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'TRANSFER_DIRECTION') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_transfer_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('transfer_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_shipments') }} WHERE _base_disposition='KEEP') s ON s.shipment_id=n.shipment_id
WHERE (n.direction='FORWARD' AND (n.from_hub_id<>s.origin_hub_id OR n.to_hub_id<>s.destination_hub_id)) OR (n.direction='RETURN' AND (n.from_hub_id<>s.destination_hub_id OR n.to_hub_id<>s.origin_hub_id)) OR n.from_hub_id=n.to_hub_id
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'hub_events') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'VISIT_IDENTITY') error_code,CONVERT(NVARCHAR(64),N'visit_id') field_name,
CONVERT(NVARCHAR(256),r.[visit_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'VISIT_IDENTITY') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_hub_events') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('hub_events') }} r ON r._raw_row_id=n._raw_row_id JOIN {{ ref('dq_visit_context') }} v ON v.visit_id=n.visit_id
WHERE v.shipment_versions<>1 OR v.hub_versions<>1 OR v.type_versions<>1
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'hub_events') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'VISIT_EVENT_MULTIPLICITY') error_code,CONVERT(NVARCHAR(64),N'event_type') field_name,
CONVERT(NVARCHAR(256),r.[event_type]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'VISIT_EVENT_MULTIPLICITY') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_hub_events') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('hub_events') }} r ON r._raw_row_id=n._raw_row_id JOIN {{ ref('dq_visit_context') }} v ON v.visit_id=n.visit_id
WHERE v.in_count<>1 OR v.out_count>1 OR v.start_count>1 OR v.end_count>1
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'hub_events') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'VISIT_CHRONOLOGY') error_code,CONVERT(NVARCHAR(64),N'event_at') field_name,
CONVERT(NVARCHAR(256),r.[event_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'IN <= SORT_START <= SORT_END <= OUT in the same visit; invalid endpoint remains UNKNOWN') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_hub_events') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('hub_events') }} r ON r._raw_row_id=n._raw_row_id JOIN {{ ref('dq_visit_context') }} v ON v.visit_id=n.visit_id
WHERE (n.event_type='OUT' AND (n.event_at<v.in_at OR n.event_at<v.sort_end_at)) OR (n.event_type='SORT_START' AND n.event_at<v.in_at) OR (n.event_type='SORT_END' AND n.event_at<v.sort_start_at)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'hub_events') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'NO_SORT_VISIT') error_code,CONVERT(NVARCHAR(64),N'sort_task_id') field_name,
CONVERT(NVARCHAR(256),r.[sort_task_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'NO_SORT_VISIT') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_hub_events') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('hub_events') }} r ON r._raw_row_id=n._raw_row_id JOIN {{ ref('dq_visit_context') }} v ON v.visit_id=n.visit_id
WHERE v.visit_type IN ('RETRY','RETURN_STAGING','RETURN_AT_ORIGIN') AND n.event_type IN ('SORT_START','SORT_END')
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'hub_events') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'MISSING_SORT_EVENTS') error_code,CONVERT(NVARCHAR(64),N'visit_id') field_name,
CONVERT(NVARCHAR(256),r.[visit_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'MISSING_SORT_EVENTS') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_hub_events') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('hub_events') }} r ON r._raw_row_id=n._raw_row_id JOIN {{ ref('dq_visit_context') }} v ON v.visit_id=n.visit_id
WHERE v.visit_type IN ('INITIAL','TRANSFER_IN') AND v.out_count=1 AND (v.start_count<>1 OR v.end_count<>1)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'hub_events') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'SORT_EVENT_LINK') error_code,CONVERT(NVARCHAR(64),N'sort_task_id') field_name,
CONVERT(NVARCHAR(256),r.[sort_task_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'SORT_EVENT_LINK') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_hub_events') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('hub_events') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_sort_tasks') }} WHERE _base_disposition='KEEP') s ON s.sort_task_id=n.sort_task_id
WHERE n.event_type IN ('SORT_START','SORT_END') AND (s.visit_id<>n.visit_id OR s.shipment_id<>n.shipment_id OR s.hub_id<>n.hub_id OR (n.event_type='SORT_START' AND n.event_at<>s.start_at) OR (n.event_type='SORT_END' AND n.event_at<>s.end_at))
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'sort_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'SORT_VISIT_TIME') error_code,CONVERT(NVARCHAR(64),N'start_at') field_name,
CONVERT(NVARCHAR(256),r.[start_at]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'SORT_VISIT_TIME') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_sort_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('sort_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN {{ ref('dq_visit_context') }} v ON v.visit_id=n.visit_id
WHERE n.requested_at<>v.in_at OR n.start_at<v.in_at OR (v.visit_type='TRANSFER_IN' AND CONVERT(DATE,n.start_at)<=CONVERT(DATE,v.in_at)) OR v.visit_type NOT IN ('INITIAL','TRANSFER_IN')
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'sort_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'SORT_SHIFT') error_code,CONVERT(NVARCHAR(64),N'shift_id') field_name,
CONVERT(NVARCHAR(256),r.[shift_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'SORT_SHIFT') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_sort_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('sort_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_employee_shifts') }} WHERE _base_disposition='KEEP') s ON n.shift_id=s.shift_id
WHERE n.task_status='COMPLETED' AND (n.employee_id IS NULL OR s.employee_id IS NULL OR n.employee_id<>s.employee_id OR n.hub_id<>s.hub_id OR s.role<>'SORT' OR s.shift_status<>'WORKED' OR s.actual_start_at IS NULL OR s.actual_end_at IS NULL OR n.start_at<s.actual_start_at OR n.end_at>s.actual_end_at OR s.actual_end_at<=s.actual_start_at)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'sort_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'HARD_SORT_CAPACITY') error_code,CONVERT(NVARCHAR(64),N'end_at') field_name,
CONVERT(NVARCHAR(256),r.[end_at]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'hard warehouse daily limit; staff standard rate is NOT a limit') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_sort_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('sort_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT hub_id,CONVERT(DATE,end_at) d,COUNT_BIG(*) sorted_count FROM (SELECT * FROM {{ ref('nrm_sort_tasks') }} WHERE _base_disposition='KEEP') s WHERE task_status='COMPLETED' GROUP BY hub_id,CONVERT(DATE,end_at)) q ON q.hub_id=n.hub_id AND q.d=CONVERT(DATE,n.end_at)
LEFT JOIN (SELECT * FROM {{ ref('nrm_hub_daily_capacity') }} WHERE _base_disposition='KEEP') cap ON cap.hub_id=q.hub_id AND cap.work_date=q.d
WHERE n.task_status='COMPLETED' AND (cap.max_sort_parcels IS NULL OR q.sorted_count>cap.max_sort_parcels)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'hub_events') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'OUT_DEPARTURE_MISMATCH') error_code,CONVERT(NVARCHAR(64),N'event_at') field_name,
CONVERT(NVARCHAR(256),r.[event_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'OUT_DEPARTURE_MISMATCH') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_hub_events') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('hub_events') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT a.visit_id visit_id,a.shipment_id,a.trip_id,t.start_at expected_out FROM (SELECT * FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP') a JOIN (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') t ON a.trip_id=t.trip_id WHERE a.task_status='COMPLETED' UNION ALL SELECT a.visit_id visit_id,a.shipment_id,a.trip_id,t.start_at expected_out FROM (SELECT * FROM {{ ref('nrm_return_tasks') }} WHERE _base_disposition='KEEP') a JOIN (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') t ON a.trip_id=t.trip_id WHERE a.task_status='COMPLETED' UNION ALL SELECT a.from_visit_id visit_id,a.shipment_id,a.trip_id,t.start_at expected_out FROM (SELECT * FROM {{ ref('nrm_transfer_tasks') }} WHERE _base_disposition='KEEP') a JOIN (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') t ON a.trip_id=t.trip_id WHERE a.task_status='COMPLETED') d ON d.visit_id=n.visit_id AND d.shipment_id=n.shipment_id
WHERE n.event_type='OUT' AND n.event_at<>d.expected_out
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'delivery_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'OUT_PRESENCE_UNKNOWN') error_code,CONVERT(NVARCHAR(64),N'visit_id') field_name,
CONVERT(NVARCHAR(256),r.[visit_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'position/inventory and full shipment dwell UNKNOWN; do not infer OPEN from missing OUT') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('delivery_tasks') }} r ON r._raw_row_id=n._raw_row_id LEFT JOIN {{ ref('dq_visit_context') }} v ON v.visit_id=n.visit_id LEFT JOIN (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') t ON n.trip_id=t.trip_id
WHERE n.task_status='COMPLETED' AND (v.out_count<>1 OR v.out_at IS NULL OR v.out_at<>t.start_at OR v.in_at IS NULL OR v.out_at<v.in_at)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'return_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'OUT_PRESENCE_UNKNOWN') error_code,CONVERT(NVARCHAR(64),N'visit_id') field_name,
CONVERT(NVARCHAR(256),r.[visit_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'position/inventory and full shipment dwell UNKNOWN; do not infer OPEN from missing OUT') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_return_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('return_tasks') }} r ON r._raw_row_id=n._raw_row_id LEFT JOIN {{ ref('dq_visit_context') }} v ON v.visit_id=n.visit_id LEFT JOIN (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') t ON n.trip_id=t.trip_id
WHERE n.task_status='COMPLETED' AND (v.out_count<>1 OR v.out_at IS NULL OR v.out_at<>t.start_at OR v.in_at IS NULL OR v.out_at<v.in_at)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'transfer_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'OUT_PRESENCE_UNKNOWN') error_code,CONVERT(NVARCHAR(64),N'from_visit_id') field_name,
CONVERT(NVARCHAR(256),r.[from_visit_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'position/inventory and full shipment dwell UNKNOWN; do not infer OPEN from missing OUT') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_transfer_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('transfer_tasks') }} r ON r._raw_row_id=n._raw_row_id LEFT JOIN {{ ref('dq_visit_context') }} v ON v.visit_id=n.from_visit_id LEFT JOIN (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') t ON n.trip_id=t.trip_id
WHERE n.task_status='COMPLETED' AND (v.out_count<>1 OR v.out_at IS NULL OR v.out_at<>t.start_at OR v.in_at IS NULL OR v.out_at<v.in_at)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'hub_events') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'INITIAL_IN_PICKUP') error_code,CONVERT(NVARCHAR(64),N'event_at') field_name,
CONVERT(NVARCHAR(256),r.[event_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'INITIAL_IN_PICKUP') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_hub_events') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('hub_events') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_pickup_tasks') }} WHERE _base_disposition='KEEP') p ON p.shipment_id=n.shipment_id JOIN (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') t ON t.trip_id=p.trip_id
WHERE n.event_type='IN' AND n.visit_type='INITIAL' AND n.event_at<>t.end_at
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'hub_events') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'TRANSFER_IN_TIME') error_code,CONVERT(NVARCHAR(64),N'event_at') field_name,
CONVERT(NVARCHAR(256),r.[event_at]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'TRANSFER_IN_TIME') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_hub_events') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('hub_events') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_transfer_tasks') }} WHERE _base_disposition='KEEP') a ON a.to_visit_id=n.visit_id
WHERE n.event_type='IN' AND n.visit_type IN ('TRANSFER_IN','RETURN_AT_ORIGIN') AND n.event_at<>a.arrived_at
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'hub_events') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'REENTRY_EVIDENCE_UNKNOWN') error_code,CONVERT(NVARCHAR(64),N'visit_id') field_name,
CONVERT(NVARCHAR(256),r.[visit_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'REENTRY_EVIDENCE_UNKNOWN') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_hub_events') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('hub_events') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.event_type='IN' AND n.visit_type IN ('RETRY','RETURN_STAGING') AND NOT EXISTS(SELECT 1 FROM (SELECT * FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP') d JOIN (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') t ON t.trip_id=d.trip_id WHERE d.shipment_id=n.shipment_id AND d.outcome='FAILED' AND t.end_at=n.event_at)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'delivery_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'RETRY_SEQUENCE') error_code,CONVERT(NVARCHAR(64),N'ready_at') field_name,
CONVERT(NVARCHAR(256),r.[ready_at]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'RETRY_SEQUENCE') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('delivery_tasks') }} r ON r._raw_row_id=n._raw_row_id LEFT JOIN (SELECT * FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP') p ON p.shipment_id=n.shipment_id AND p.attempt_no=n.attempt_no-1
WHERE n.attempt_no>1 AND (p.delivery_task_id IS NULL OR p.outcome<>'FAILED' OR CONVERT(DATE,n.ready_at)<=CONVERT(DATE,p.outcome_at))
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'delivery_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'MULTIPLE_DELIVERED') error_code,CONVERT(NVARCHAR(64),N'outcome') field_name,
CONVERT(NVARCHAR(256),r.[outcome]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'MULTIPLE_DELIVERED') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('delivery_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.outcome='DELIVERED' AND EXISTS(SELECT 1 FROM (SELECT * FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP') d WHERE d.shipment_id=n.shipment_id AND d.outcome='DELIVERED' AND d._raw_row_id<>n._raw_row_id)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'delivery_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'DELIVERED_AND_RETURNED') error_code,CONVERT(NVARCHAR(64),N'outcome') field_name,
CONVERT(NVARCHAR(256),r.[outcome]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'DELIVERED_AND_RETURNED') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('delivery_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE n.outcome='DELIVERED' AND EXISTS(SELECT 1 FROM (SELECT * FROM {{ ref('nrm_return_tasks') }} WHERE _base_disposition='KEEP') x WHERE x.shipment_id=n.shipment_id AND x.task_status='COMPLETED')
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'delivery_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'COD_RESULT') error_code,CONVERT(NVARCHAR(64),N'cod_collected_vnd') field_name,
CONVERT(NVARCHAR(256),r.[cod_collected_vnd]) source_value,CONVERT(NVARCHAR(32),N'NULL_FIELD') action,
CONVERT(NVARCHAR(256),N'COD_RESULT') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('delivery_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_shipments') }} WHERE _base_disposition='KEEP') s ON s.shipment_id=n.shipment_id
WHERE (n.outcome='FAILED' AND n.cod_collected_vnd<>0) OR (n.outcome='DELIVERED' AND n.cod_collected_vnd<>s.cod_amount_vnd)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'return_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'RETURN_DESTINATION') error_code,CONVERT(NVARCHAR(64),N'hub_id') field_name,
CONVERT(NVARCHAR(256),r.[hub_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'RETURN_DESTINATION') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_return_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('return_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT * FROM {{ ref('nrm_shipments') }} WHERE _base_disposition='KEEP') s ON s.shipment_id=n.shipment_id
WHERE n.hub_id<>s.origin_hub_id
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'return_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'RETURN_REASON_EVIDENCE') error_code,CONVERT(NVARCHAR(64),N'return_reason') field_name,
CONVERT(NVARCHAR(256),r.[return_reason]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'RETURN_REASON_EVIDENCE') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_return_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('return_tasks') }} r ON r._raw_row_id=n._raw_row_id 
WHERE NOT EXISTS(SELECT 1 FROM (SELECT * FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP') d WHERE d.shipment_id=n.shipment_id AND d.outcome='FAILED' AND ((n.return_reason='REFUSED' AND d.failure_reason='REFUSED') OR (n.return_reason='MAX_ATTEMPTS' AND d.attempt_no=3)))
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'courier_trips') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'TRIP_LOAD_UNKNOWN') error_code,CONVERT(NVARCHAR(64),N'trip_id') field_name,
CONVERT(NVARCHAR(256),r.[trip_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'TRIP_LOAD_UNKNOWN') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('courier_trips') }} r ON r._raw_row_id=n._raw_row_id LEFT JOIN (SELECT DISTINCT trip_id FROM {{ ref('dq_task_links') }} WHERE task_status='COMPLETED') q ON q.trip_id=n.trip_id
WHERE q.trip_id IS NULL
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'courier_trips') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'QUARANTINED_PICKUP_TASKS') error_code,CONVERT(NVARCHAR(64),N'trip_id') field_name,
CONVERT(NVARCHAR(256),r.[trip_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'a linked quarantined task prevents a claim that trip parcel linkage is complete') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('courier_trips') }} r ON r._raw_row_id=n._raw_row_id 
WHERE EXISTS(SELECT 1 FROM {{ ref('nrm_pickup_tasks') }} q WHERE q._base_disposition='QUARANTINED' AND q.trip_id=n.trip_id)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'courier_trips') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'QUARANTINED_DELIVERY_TASKS') error_code,CONVERT(NVARCHAR(64),N'trip_id') field_name,
CONVERT(NVARCHAR(256),r.[trip_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'a linked quarantined task prevents a claim that trip parcel linkage is complete') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('courier_trips') }} r ON r._raw_row_id=n._raw_row_id 
WHERE EXISTS(SELECT 1 FROM {{ ref('nrm_delivery_tasks') }} q WHERE q._base_disposition='QUARANTINED' AND q.trip_id=n.trip_id)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'courier_trips') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'QUARANTINED_RETURN_TASKS') error_code,CONVERT(NVARCHAR(64),N'trip_id') field_name,
CONVERT(NVARCHAR(256),r.[trip_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'a linked quarantined task prevents a claim that trip parcel linkage is complete') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('courier_trips') }} r ON r._raw_row_id=n._raw_row_id 
WHERE EXISTS(SELECT 1 FROM {{ ref('nrm_return_tasks') }} q WHERE q._base_disposition='QUARANTINED' AND q.trip_id=n.trip_id)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'courier_trips') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'QUARANTINED_TRANSFER_TASKS') error_code,CONVERT(NVARCHAR(64),N'trip_id') field_name,
CONVERT(NVARCHAR(256),r.[trip_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'a linked quarantined task prevents a claim that trip parcel linkage is complete') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('courier_trips') }} r ON r._raw_row_id=n._raw_row_id 
WHERE EXISTS(SELECT 1 FROM {{ ref('nrm_transfer_tasks') }} q WHERE q._base_disposition='QUARANTINED' AND q.trip_id=n.trip_id)
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'courier_trips') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'HARD_TRIP_CAPACITY') error_code,CONVERT(NVARCHAR(64),N'parcel_limit') field_name,
CONVERT(NVARCHAR(256),r.[parcel_limit]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'HARD_TRIP_CAPACITY') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('courier_trips') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT trip_id,COUNT_BIG(*) n,COUNT(shipment_id) identified,COUNT(DISTINCT shipment_id) unique_parcels FROM {{ ref('dq_task_links') }} WHERE task_status='COMPLETED' GROUP BY trip_id) q ON q.trip_id=n.trip_id
WHERE q.n>n.parcel_limit
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'courier_trips') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'TRIP_DUPLICATE_PARCEL') error_code,CONVERT(NVARCHAR(64),N'trip_id') field_name,
CONVERT(NVARCHAR(256),r.[trip_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'TRIP_DUPLICATE_PARCEL') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('courier_trips') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT trip_id,COUNT_BIG(*) n,COUNT(shipment_id) identified,COUNT(DISTINCT shipment_id) unique_parcels FROM {{ ref('dq_task_links') }} WHERE task_status='COMPLETED' GROUP BY trip_id) q ON q.trip_id=n.trip_id
WHERE q.identified<>q.unique_parcels
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'courier_trips') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'TRIP_PARCEL_IDENTITY_UNKNOWN') error_code,CONVERT(NVARCHAR(64),N'trip_id') field_name,
CONVERT(NVARCHAR(256),r.[trip_id]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'TRIP_PARCEL_IDENTITY_UNKNOWN') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('courier_trips') }} r ON r._raw_row_id=n._raw_row_id JOIN (SELECT trip_id,COUNT_BIG(*) n,COUNT(shipment_id) identified,COUNT(DISTINCT shipment_id) unique_parcels FROM {{ ref('dq_task_links') }} WHERE task_status='COMPLETED' GROUP BY trip_id) q ON q.trip_id=n.trip_id
WHERE q.identified<>q.n
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'courier_trips') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'EMPLOYEE_OVERLAP') error_code,CONVERT(NVARCHAR(64),N'start_at') field_name,
CONVERT(NVARCHAR(256),r.[start_at]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'EMPLOYEE_OVERLAP') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('courier_trips') }} r ON r._raw_row_id=n._raw_row_id JOIN {{ ref('dq_activity_context') }} a ON a.source_table=N'courier_trips' AND a._raw_row_id=n._raw_row_id
WHERE a.previous_end>n.start_at
UNION ALL
SELECT CONVERT(NVARCHAR(64),N'sort_tasks') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'EMPLOYEE_OVERLAP') error_code,CONVERT(NVARCHAR(64),N'start_at') field_name,
CONVERT(NVARCHAR(256),r.[start_at]) source_value,CONVERT(NVARCHAR(32),N'FLAG_ONLY') action,
CONVERT(NVARCHAR(256),N'EMPLOYEE_OVERLAP') rule_description,n._base_disposition base_disposition
FROM (SELECT * FROM {{ ref('nrm_sort_tasks') }} WHERE _base_disposition='KEEP') n JOIN {{ v31_snapshot_source('sort_tasks') }} r ON r._raw_row_id=n._raw_row_id JOIN {{ ref('dq_activity_context') }} a ON a.source_table=N'sort_tasks' AND a._raw_row_id=n._raw_row_id
WHERE a.previous_end>n.start_at
