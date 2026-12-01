SELECT [trip_id],COUNT_BIG(*) n FROM {{ ref('stg_courier_trips') }} GROUP BY [trip_id] HAVING COUNT_BIG(*)>1 OR [trip_id] IS NULL
