SELECT [city_id],COUNT_BIG(*) n FROM {{ ref('stg_cities') }} GROUP BY [city_id] HAVING COUNT_BIG(*)>1 OR [city_id] IS NULL
