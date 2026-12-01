SELECT [shift_id],COUNT_BIG(*) n FROM {{ ref('stg_employee_shifts') }} GROUP BY [shift_id] HAVING COUNT_BIG(*)>1 OR [shift_id] IS NULL
