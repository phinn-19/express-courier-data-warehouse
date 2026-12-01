{{ config(materialized='table', schema='transform', pre_hook=v31_t10_binding(), as_columnstore=false) }}
SELECT role_code FROM (VALUES (N'PICKUP'),(N'SORT'),(N'DELIVERY'),(N'TRANSFER')) v(role_code)
