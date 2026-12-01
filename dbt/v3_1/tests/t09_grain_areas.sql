SELECT [area_id],COUNT_BIG(*) n FROM {{ ref('stg_areas') }} GROUP BY [area_id] HAVING COUNT_BIG(*)>1 OR [area_id] IS NULL
