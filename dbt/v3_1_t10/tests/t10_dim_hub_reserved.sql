SELECT * FROM {{ ref('p_dim_hub') }} WHERE ([hub_id]=N'UNKNOWN') OR ([hub_id]=N'N/A')
