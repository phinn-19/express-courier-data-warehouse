SELECT [event_id],COUNT_BIG(*) n FROM {{ ref('stg_hub_events') }} GROUP BY [event_id] HAVING COUNT_BIG(*)>1 OR [event_id] IS NULL
