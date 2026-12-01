SELECT [pickup_task_id],COUNT_BIG(*) n FROM {{ ref('stg_pickup_tasks') }} GROUP BY [pickup_task_id] HAVING COUNT_BIG(*)>1 OR [pickup_task_id] IS NULL
