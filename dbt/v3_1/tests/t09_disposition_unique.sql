SELECT source_table,_raw_row_id FROM {{ ref('dq_issue') }} GROUP BY source_table,_raw_row_id HAVING COUNT(DISTINCT final_disposition)>1
