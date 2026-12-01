SELECT [area_id], COUNT_BIG(*) n FROM {{ ref('p_dim_area') }} GROUP BY [area_id] HAVING COUNT_BIG(*)<>1 OR NOT ([area_id] IS NOT NULL)
