SELECT [task_type_code], COUNT_BIG(*) n FROM {{ ref('p_dim_task_type') }} GROUP BY [task_type_code] HAVING COUNT_BIG(*)<>1 OR NOT ([task_type_code] IS NOT NULL)
