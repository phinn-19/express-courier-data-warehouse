SELECT shipment_id FROM {{ ref('p_fact_shipment_lifecycle') }} GROUP BY shipment_id HAVING COUNT_BIG(*)<>1 OR shipment_id IS NULL
