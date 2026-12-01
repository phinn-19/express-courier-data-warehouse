SELECT shift_id FROM {{ ref('p_fact_employee_shift') }} GROUP BY shift_id HAVING COUNT_BIG(*)<>1 OR shift_id IS NULL
