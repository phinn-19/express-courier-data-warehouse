SELECT [transfer_task_id],COUNT_BIG(*) n FROM {{ ref('stg_transfer_tasks') }} GROUP BY [transfer_task_id] HAVING COUNT_BIG(*)>1 OR [transfer_task_id] IS NULL
