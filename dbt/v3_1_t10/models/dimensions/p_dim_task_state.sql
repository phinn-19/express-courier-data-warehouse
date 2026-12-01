{{ config(materialized='table', schema='transform', pre_hook=v31_t10_binding(), as_columnstore=false) }}
WITH states AS (
SELECT CONVERT(NVARCHAR(64),{{ v31_task_state_value('task_status') }}) task_status,CONVERT(NVARCHAR(64),N'N/A') delivery_outcome,CONVERT(NVARCHAR(64),N'N/A') failure_reason,CONVERT(NVARCHAR(64),N'N/A') return_reason,CONVERT(NVARCHAR(64),N'N/A') transfer_direction FROM {{ source('v31_t10_stg', 'pickup_tasks') }} t
UNION ALL
SELECT CONVERT(NVARCHAR(64),{{ v31_task_state_value('task_status') }}) task_status,CONVERT(NVARCHAR(64),N'N/A') delivery_outcome,CONVERT(NVARCHAR(64),N'N/A') failure_reason,CONVERT(NVARCHAR(64),N'N/A') return_reason,CONVERT(NVARCHAR(64),N'N/A') transfer_direction FROM {{ source('v31_t10_stg', 'sort_tasks') }} t
UNION ALL
SELECT CONVERT(NVARCHAR(64),{{ v31_task_state_value('task_status') }}) task_status,CONVERT(NVARCHAR(64),{{ v31_task_state_value('outcome') }}) delivery_outcome,CONVERT(NVARCHAR(64),{{ v31_task_state_value('failure_reason') }}) failure_reason,CONVERT(NVARCHAR(64),N'N/A') return_reason,CONVERT(NVARCHAR(64),N'N/A') transfer_direction FROM {{ source('v31_t10_stg', 'delivery_tasks') }} t
UNION ALL
SELECT CONVERT(NVARCHAR(64),{{ v31_task_state_value('task_status') }}) task_status,CONVERT(NVARCHAR(64),N'N/A') delivery_outcome,CONVERT(NVARCHAR(64),N'N/A') failure_reason,CONVERT(NVARCHAR(64),{{ v31_task_state_value('return_reason') }}) return_reason,CONVERT(NVARCHAR(64),N'N/A') transfer_direction FROM {{ source('v31_t10_stg', 'return_tasks') }} t
UNION ALL
SELECT CONVERT(NVARCHAR(64),{{ v31_task_state_value('task_status') }}) task_status,CONVERT(NVARCHAR(64),N'N/A') delivery_outcome,CONVERT(NVARCHAR(64),N'N/A') failure_reason,CONVERT(NVARCHAR(64),N'N/A') return_reason,CONVERT(NVARCHAR(64),{{ v31_task_state_value('direction') }}) transfer_direction FROM {{ source('v31_t10_stg', 'transfer_tasks') }} t
)
SELECT DISTINCT task_status,delivery_outcome,failure_reason,return_reason,transfer_direction FROM states WHERE NOT (task_status=N'UNKNOWN' AND delivery_outcome=N'UNKNOWN' AND failure_reason=N'UNKNOWN' AND return_reason=N'UNKNOWN' AND transfer_direction=N'UNKNOWN') AND NOT (task_status=N'N/A' AND delivery_outcome=N'N/A' AND failure_reason=N'N/A' AND return_reason=N'N/A' AND transfer_direction=N'N/A')
