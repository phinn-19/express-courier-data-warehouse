SELECT [employee_id], COUNT_BIG(*) n FROM {{ ref('p_dim_employee') }} GROUP BY [employee_id] HAVING COUNT_BIG(*)<>1 OR NOT ([employee_id] IS NOT NULL)
