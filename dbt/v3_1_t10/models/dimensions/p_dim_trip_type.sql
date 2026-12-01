{{ config(materialized='table', schema='transform', pre_hook=v31_t10_binding(), as_columnstore=false) }}
SELECT trip_type_code FROM (VALUES (N'PICKUP'),(N'DELIVERY'),(N'TRANSFER')) v(trip_type_code)
