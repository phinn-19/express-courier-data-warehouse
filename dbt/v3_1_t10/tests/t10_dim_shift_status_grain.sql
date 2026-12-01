SELECT [shift_status_code], COUNT_BIG(*) n FROM {{ ref('p_dim_shift_status') }} GROUP BY [shift_status_code] HAVING COUNT_BIG(*)<>1 OR NOT ([shift_status_code] IS NOT NULL)
