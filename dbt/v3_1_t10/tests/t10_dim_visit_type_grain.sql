SELECT [visit_type_code], COUNT_BIG(*) n FROM {{ ref('p_dim_visit_type') }} GROUP BY [visit_type_code] HAVING COUNT_BIG(*)<>1 OR NOT ([visit_type_code] IS NOT NULL)
