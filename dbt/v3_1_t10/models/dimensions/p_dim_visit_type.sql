{{ config(materialized='table', schema='transform', pre_hook=v31_t10_binding(), as_columnstore=false) }}
SELECT visit_type_code,requires_sorting FROM (VALUES (N'INITIAL',1),(N'TRANSFER_IN',1),(N'RETRY',0),(N'RETURN_STAGING',0),(N'RETURN_AT_ORIGIN',0)) v(visit_type_code,requires_sorting)
