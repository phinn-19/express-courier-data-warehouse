{{ config(materialized='table', schema='transform', pre_hook=v31_t10_binding(), as_columnstore=false) }}
SELECT status_code FROM (VALUES (N'DELIVERED'),(N'RETURNED'),(N'OPEN')) v(status_code)
