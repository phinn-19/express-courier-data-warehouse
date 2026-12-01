SELECT visit_id FROM {{ ref('p_fact_hub_visit') }} GROUP BY visit_id HAVING COUNT_BIG(*)<>1 OR visit_id IS NULL
