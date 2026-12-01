SELECT [date_key], COUNT_BIG(*) n FROM {{ ref('p_dim_date') }} GROUP BY [date_key] HAVING COUNT_BIG(*)<>1 OR NOT ([date_key] IS NOT NULL)
