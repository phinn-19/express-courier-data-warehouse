SELECT [employee_id],COUNT_BIG(*) n FROM {{ ref('stg_employees') }} GROUP BY [employee_id] HAVING COUNT_BIG(*)>1 OR [employee_id] IS NULL
