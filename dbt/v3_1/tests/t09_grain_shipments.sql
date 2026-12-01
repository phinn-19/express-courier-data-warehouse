SELECT [shipment_id],COUNT_BIG(*) n FROM {{ ref('stg_shipments') }} GROUP BY [shipment_id] HAVING COUNT_BIG(*)>1 OR [shipment_id] IS NULL
