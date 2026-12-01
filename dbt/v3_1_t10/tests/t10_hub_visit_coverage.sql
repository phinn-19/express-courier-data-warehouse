WITH a AS (SELECT DISTINCT visit_id FROM {{ source('v31_t10_visit_stg','hub_events') }} WHERE visit_id IS NOT NULL),
b AS (SELECT visit_id FROM {{ ref('p_fact_hub_visit') }})
SELECT a.visit_id FROM a LEFT JOIN b ON a.visit_id=b.visit_id WHERE b.visit_id IS NULL
UNION ALL SELECT b.visit_id FROM b LEFT JOIN a ON a.visit_id=b.visit_id WHERE a.visit_id IS NULL
