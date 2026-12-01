SELECT source_table,_raw_row_id,error_code,field_name,COUNT_BIG(*) n FROM {{ ref('dq_issue') }}
GROUP BY source_table,_raw_row_id,error_code,field_name HAVING COUNT_BIG(*)<>1
