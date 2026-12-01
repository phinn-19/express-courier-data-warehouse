SELECT [role_code], COUNT_BIG(*) n FROM {{ ref('p_dim_role') }} GROUP BY [role_code] HAVING COUNT_BIG(*)<>1 OR NOT ([role_code] IS NOT NULL)
