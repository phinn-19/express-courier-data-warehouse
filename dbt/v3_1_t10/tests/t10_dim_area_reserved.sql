SELECT * FROM {{ ref('p_dim_area') }} WHERE ([area_id]=N'UNKNOWN') OR ([area_id]=N'N/A')
