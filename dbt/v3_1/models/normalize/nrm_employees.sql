{{ config(materialized='table', schema='transform', pre_hook=v31_transform_guard(), post_hook='CREATE UNIQUE CLUSTERED INDEX IX_nrm_employees_row ON {{ this }} (_raw_row_id); CREATE INDEX IX_nrm_employees_key ON {{ this }} ([employee_id]);', as_columnstore=false) }}
WITH lexical AS (
SELECT r.*, {{ v31_text('r.[employee_id]') }} AS [_src_employee_id],{{ v31_text('r.[hub_id]') }} AS [_src_hub_id],{{ v31_text('r.[role]') }} AS [_src_role],{{ v31_text('r.[contract_type]') }} AS [_src_contract_type],{{ v31_text('r.[hire_date]') }} AS [_src_hire_date], ROW_NUMBER() OVER(PARTITION BY r._row_sha256 ORDER BY r._source_record_number) AS _duplicate_rank
FROM {{ v31_snapshot_source('employees') }} r
), typed AS (
SELECT x.[_raw_row_id],x.[_snapshot_id],x.[_source_file_id],x.[_source_record_number],x.[_source_row_number],x.[_batch_id],x.[_row_sha256],x.[_loaded_at_utc],x.[_duplicate_rank],
 x.[_src_employee_id],x.[_src_hub_id],x.[_src_role],x.[_src_contract_type],x.[_src_hire_date], UPPER(x.[_src_employee_id]) AS [employee_id],UPPER(x.[_src_hub_id]) AS [hub_id],UPPER(x.[_src_role]) AS [role],UPPER(x.[_src_contract_type]) AS [contract_type],{{ v31_local_datetime('x.[_src_hire_date]', true) }} AS [hire_date] FROM lexical x
), keyed AS (
SELECT n.*, SUM(CASE WHEN _duplicate_rank=1 THEN 1 ELSE 0 END) OVER(PARTITION BY [employee_id]) AS _key_versions FROM typed n
)
SELECT n.*, {{ v31_disposition(['employee_id']) }} _base_disposition,
CONVERT(BIT,CASE WHEN (r.[employee_id]<>COALESCE(CONVERT(NVARCHAR(256),n.[employee_id]),N'') COLLATE Latin1_General_100_BIN2 OR DATALENGTH(r.[employee_id])<>DATALENGTH(COALESCE(CONVERT(NVARCHAR(256),n.[employee_id]),N''))) OR (r.[hub_id]<>COALESCE(CONVERT(NVARCHAR(256),n.[hub_id]),N'') COLLATE Latin1_General_100_BIN2 OR DATALENGTH(r.[hub_id])<>DATALENGTH(COALESCE(CONVERT(NVARCHAR(256),n.[hub_id]),N''))) OR (r.[role]<>COALESCE(CONVERT(NVARCHAR(256),n.[role]),N'') COLLATE Latin1_General_100_BIN2 OR DATALENGTH(r.[role])<>DATALENGTH(COALESCE(CONVERT(NVARCHAR(256),n.[role]),N''))) OR (r.[contract_type]<>COALESCE(CONVERT(NVARCHAR(256),n.[contract_type]),N'') COLLATE Latin1_General_100_BIN2 OR DATALENGTH(r.[contract_type])<>DATALENGTH(COALESCE(CONVERT(NVARCHAR(256),n.[contract_type]),N''))) OR (r.[hire_date]<>COALESCE(CONVERT(NVARCHAR(256),CONVERT(NVARCHAR(64),n.[hire_date],23)),N'') COLLATE Latin1_General_100_BIN2 OR DATALENGTH(r.[hire_date])<>DATALENGTH(COALESCE(CONVERT(NVARCHAR(256),CONVERT(NVARCHAR(64),n.[hire_date],23)),N''))) THEN 1 ELSE 0 END) _normalized
FROM keyed n JOIN {{ v31_snapshot_source('employees') }} r ON r._raw_row_id=n._raw_row_id

