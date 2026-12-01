SELECT * FROM {{ ref('p_dim_employee') }} WHERE ([employee_id]=N'UNKNOWN') OR ([employee_id]=N'N/A')
