SELECT [status_code], COUNT_BIG(*) n FROM {{ ref('p_dim_shipment_status') }} GROUP BY [status_code] HAVING COUNT_BIG(*)<>1 OR NOT ([status_code] IS NOT NULL)
