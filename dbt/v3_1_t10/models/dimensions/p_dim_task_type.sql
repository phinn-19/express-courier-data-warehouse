{{ config(materialized='table', schema='transform', pre_hook=v31_t10_binding(), as_columnstore=false) }}
SELECT task_type_code FROM (VALUES (N'PICKUP'),(N'SORT'),(N'DELIVERY'),(N'RETURN'),(N'TRANSFER')) v(task_type_code)
