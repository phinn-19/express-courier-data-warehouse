SELECT * FROM {{ ref('p_dim_role') }} WHERE ([role_code]=N'UNKNOWN') OR ([role_code]=N'N/A')
