SELECT [sort_task_id],COUNT_BIG(*) n FROM {{ ref('stg_sort_tasks') }} GROUP BY [sort_task_id] HAVING COUNT_BIG(*)>1 OR [sort_task_id] IS NULL
