SELECT * FROM {{ ref('p_dim_service') }} WHERE ([service_id]=N'UNKNOWN') OR ([service_id]=N'N/A')
