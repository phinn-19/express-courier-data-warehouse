SELECT [return_task_id],COUNT_BIG(*) n FROM {{ ref('stg_return_tasks') }} GROUP BY [return_task_id] HAVING COUNT_BIG(*)>1 OR [return_task_id] IS NULL
