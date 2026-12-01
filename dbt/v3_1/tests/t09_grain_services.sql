SELECT [service_id],COUNT_BIG(*) n FROM {{ ref('stg_services') }} GROUP BY [service_id] HAVING COUNT_BIG(*)>1 OR [service_id] IS NULL
