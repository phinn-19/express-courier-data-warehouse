SELECT trip_id FROM {{ ref('p_fact_courier_trip') }} GROUP BY trip_id HAVING COUNT_BIG(*)<>1 OR trip_id IS NULL
