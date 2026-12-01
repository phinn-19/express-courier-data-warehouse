SELECT [hub_id], COUNT_BIG(*) n FROM {{ ref('p_dim_hub') }} GROUP BY [hub_id] HAVING COUNT_BIG(*)<>1 OR NOT ([hub_id] IS NOT NULL)
