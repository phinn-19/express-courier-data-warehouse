SELECT [service_id], COUNT_BIG(*) n FROM {{ ref('p_dim_service') }} GROUP BY [service_id] HAVING COUNT_BIG(*)<>1 OR NOT ([service_id] IS NOT NULL)
