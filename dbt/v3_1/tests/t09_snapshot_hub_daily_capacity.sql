SELECT _raw_row_id FROM {{ ref('stg_hub_daily_capacity') }} WHERE _snapshot_id<>{{ v31_uuid(var('t09_snapshot_id')) }}
OR _dataset_version<>'{{ var("t09_dataset_version") }}' OR _processing_version<>'{{ var("t09_processing_version") }}'
OR _run_id<>{{ v31_uuid(var('t09_run_id')) }}
