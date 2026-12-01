SELECT [trip_type_code], COUNT_BIG(*) n FROM {{ ref('p_dim_trip_type') }} GROUP BY [trip_type_code] HAVING COUNT_BIG(*)<>1 OR NOT ([trip_type_code] IS NOT NULL)
