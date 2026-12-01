{{ config(materialized='table', schema='transform', pre_hook=v31_t10_binding(), as_columnstore=false) }}
SELECT shift_status_code FROM (VALUES (N'WORKED'),(N'OFF'),(N'ABSENT')) v(shift_status_code)
