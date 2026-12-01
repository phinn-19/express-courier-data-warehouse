SELECT * FROM {{ ref('p_dim_task_type') }} WHERE ([task_type_code]=N'UNKNOWN') OR ([task_type_code]=N'N/A')
