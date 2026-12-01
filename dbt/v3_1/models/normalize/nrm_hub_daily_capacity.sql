{{ config(materialized='table', schema='transform', pre_hook=v31_transform_guard(), post_hook='CREATE UNIQUE CLUSTERED INDEX IX_nrm_hub_daily_capacity_row ON {{ this }} (_raw_row_id); CREATE INDEX IX_nrm_hub_daily_capacity_key ON {{ this }} ([hub_id],[work_date]);', as_columnstore=false) }}
WITH lexical AS (
SELECT r.*, {{ v31_text('r.[hub_id]') }} AS [_src_hub_id],{{ v31_text('r.[work_date]') }} AS [_src_work_date],{{ v31_text('r.[max_sort_parcels]') }} AS [_src_max_sort_parcels], ROW_NUMBER() OVER(PARTITION BY r._row_sha256 ORDER BY r._source_record_number) AS _duplicate_rank
FROM {{ v31_snapshot_source('hub_daily_capacity') }} r
), typed AS (
SELECT x.[_raw_row_id],x.[_snapshot_id],x.[_source_file_id],x.[_source_record_number],x.[_source_row_number],x.[_batch_id],x.[_row_sha256],x.[_loaded_at_utc],x.[_duplicate_rank],
 x.[_src_hub_id],x.[_src_work_date],x.[_src_max_sort_parcels], UPPER(x.[_src_hub_id]) AS [hub_id],{{ v31_local_datetime('x.[_src_work_date]', true) }} AS [work_date],TRY_CONVERT(INT,x.[_src_max_sort_parcels]) AS [max_sort_parcels] FROM lexical x
), keyed AS (
SELECT n.*, SUM(CASE WHEN _duplicate_rank=1 THEN 1 ELSE 0 END) OVER(PARTITION BY [hub_id],[work_date]) AS _key_versions FROM typed n
)
SELECT n.*, {{ v31_disposition(['hub_id', 'work_date']) }} _base_disposition,
CONVERT(BIT,CASE WHEN (r.[hub_id]<>COALESCE(CONVERT(NVARCHAR(256),n.[hub_id]),N'') COLLATE Latin1_General_100_BIN2 OR DATALENGTH(r.[hub_id])<>DATALENGTH(COALESCE(CONVERT(NVARCHAR(256),n.[hub_id]),N''))) OR (r.[work_date]<>COALESCE(CONVERT(NVARCHAR(256),CONVERT(NVARCHAR(64),n.[work_date],23)),N'') COLLATE Latin1_General_100_BIN2 OR DATALENGTH(r.[work_date])<>DATALENGTH(COALESCE(CONVERT(NVARCHAR(256),CONVERT(NVARCHAR(64),n.[work_date],23)),N''))) OR (r.[max_sort_parcels]<>COALESCE(CONVERT(NVARCHAR(256),n.[_src_max_sort_parcels]),N'') COLLATE Latin1_General_100_BIN2 OR DATALENGTH(r.[max_sort_parcels])<>DATALENGTH(COALESCE(CONVERT(NVARCHAR(256),n.[_src_max_sort_parcels]),N''))) THEN 1 ELSE 0 END) _normalized
FROM keyed n JOIN {{ v31_snapshot_source('hub_daily_capacity') }} r ON r._raw_row_id=n._raw_row_id

