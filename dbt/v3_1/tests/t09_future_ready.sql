WITH expected AS (
SELECT N'delivery_tasks' t,delivery_task_id id,ready_at FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='KEEP' AND ready_at>=CONVERT(DATETIME2(0),'2026-01-01',23)
UNION ALL SELECT N'return_tasks',return_task_id,ready_at FROM {{ ref('nrm_return_tasks') }} WHERE _base_disposition='KEEP' AND ready_at>=CONVERT(DATETIME2(0),'2026-01-01',23)
UNION ALL SELECT N'transfer_tasks',transfer_task_id,ready_at FROM {{ ref('nrm_transfer_tasks') }} WHERE _base_disposition='KEEP' AND ready_at>=CONVERT(DATETIME2(0),'2026-01-01',23)), actual AS (
SELECT N'delivery_tasks' t,delivery_task_id id,ready_at FROM {{ ref('stg_delivery_tasks') }}
UNION ALL SELECT N'return_tasks',return_task_id,ready_at FROM {{ ref('stg_return_tasks') }}
UNION ALL SELECT N'transfer_tasks',transfer_task_id,ready_at FROM {{ ref('stg_transfer_tasks') }})
SELECT e.* FROM expected e LEFT JOIN actual a ON a.t=e.t AND a.id=e.id AND a.ready_at=e.ready_at WHERE a.id IS NULL
