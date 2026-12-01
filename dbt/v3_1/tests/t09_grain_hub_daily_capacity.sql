SELECT [hub_id],[work_date],COUNT_BIG(*) n FROM {{ ref('stg_hub_daily_capacity') }} GROUP BY [hub_id],[work_date] HAVING COUNT_BIG(*)>1 OR [hub_id] IS NULL OR [work_date] IS NULL
