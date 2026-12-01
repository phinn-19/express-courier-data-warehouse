SELECT [delivery_task_id],COUNT_BIG(*) n FROM {{ ref('stg_delivery_tasks') }} GROUP BY [delivery_task_id] HAVING COUNT_BIG(*)>1 OR [delivery_task_id] IS NULL
