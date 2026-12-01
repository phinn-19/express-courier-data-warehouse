SELECT [stop_id],COUNT_BIG(*) n FROM {{ ref('stg_trip_stops') }} GROUP BY [stop_id] HAVING COUNT_BIG(*)>1 OR [stop_id] IS NULL
