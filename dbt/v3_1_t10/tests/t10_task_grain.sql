SELECT task_type_key,source_task_id FROM {{ ref('p_fact_task') }} GROUP BY task_type_key,source_task_id HAVING COUNT_BIG(*)<>1 OR task_type_key IS NULL OR source_task_id IS NULL
