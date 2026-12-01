SELECT * FROM {{ ref('p_dim_visit_type') }} WHERE ([visit_type_code]=N'UNKNOWN') OR ([visit_type_code]=N'N/A')
