SELECT * FROM {{ ref('p_dim_shipment_status') }} WHERE ([status_code]=N'UNKNOWN') OR ([status_code]=N'N/A')
