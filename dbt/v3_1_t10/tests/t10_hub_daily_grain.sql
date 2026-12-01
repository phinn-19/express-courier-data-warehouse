SELECT hub_key,date_key FROM {{ ref('p_fact_hub_daily') }} GROUP BY hub_key,date_key HAVING COUNT_BIG(*)<>1 OR hub_key IS NULL OR date_key IS NULL
