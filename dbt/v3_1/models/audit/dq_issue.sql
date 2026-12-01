{{ config(materialized='table', schema='audit', pre_hook=v31_transform_guard(), post_hook='CREATE UNIQUE CLUSTERED INDEX IX_dq_issue ON {{ this }} (source_table,_raw_row_id,error_code,field_name);', as_columnstore=false) }}
WITH all_issues AS (SELECT * FROM {{ ref('dq_cities') }}
UNION ALL
SELECT * FROM {{ ref('dq_hubs') }}
UNION ALL
SELECT * FROM {{ ref('dq_areas') }}
UNION ALL
SELECT * FROM {{ ref('dq_services') }}
UNION ALL
SELECT * FROM {{ ref('dq_employees') }}
UNION ALL
SELECT * FROM {{ ref('dq_employee_shifts') }}
UNION ALL
SELECT * FROM {{ ref('dq_hub_daily_capacity') }}
UNION ALL
SELECT * FROM {{ ref('dq_shipments') }}
UNION ALL
SELECT * FROM {{ ref('dq_courier_trips') }}
UNION ALL
SELECT * FROM {{ ref('dq_trip_stops') }}
UNION ALL
SELECT * FROM {{ ref('dq_pickup_tasks') }}
UNION ALL
SELECT * FROM {{ ref('dq_hub_events') }}
UNION ALL
SELECT * FROM {{ ref('dq_sort_tasks') }}
UNION ALL
SELECT * FROM {{ ref('dq_transfer_tasks') }}
UNION ALL
SELECT * FROM {{ ref('dq_delivery_tasks') }}
UNION ALL
SELECT * FROM {{ ref('dq_return_tasks') }}
UNION ALL
SELECT * FROM {{ ref('dq_business') }}), unique_issues AS (
SELECT *,ROW_NUMBER() OVER(PARTITION BY source_table,_raw_row_id,error_code,field_name ORDER BY rule_description) rn,
MAX(CASE WHEN action IN ('NULL_FIELD','FLAG_ONLY') THEN 1 ELSE 0 END) OVER(PARTITION BY source_table,_raw_row_id) row_invalid FROM all_issues)
SELECT source_table,_snapshot_id,_raw_row_id,_source_file_id,_source_record_number,error_code,field_name,source_value,action,rule_description,
CONVERT(VARCHAR(24),CASE WHEN base_disposition='DUPLICATE' THEN 'DUPLICATE' WHEN base_disposition='QUARANTINED' THEN 'QUARANTINED' WHEN row_invalid=1 THEN 'RETAINED_INVALID' ELSE 'RETAINED' END) final_disposition,
CONVERT(CHAR(64),'{{ var("t09_processing_version") }}') processing_version,
CONVERT(UNIQUEIDENTIFIER,'{{ var("t09_run_id") }}') run_id,
SYSUTCDATETIME() checked_at_utc
FROM unique_issues WHERE rn=1
