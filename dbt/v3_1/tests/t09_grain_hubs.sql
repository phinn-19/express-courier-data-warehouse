SELECT [hub_id],COUNT_BIG(*) n FROM {{ ref('stg_hubs') }} GROUP BY [hub_id] HAVING COUNT_BIG(*)>1 OR [hub_id] IS NULL
