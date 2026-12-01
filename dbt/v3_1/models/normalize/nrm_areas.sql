{{ config(materialized='table', schema='transform', pre_hook=v31_transform_guard(), post_hook='CREATE UNIQUE CLUSTERED INDEX IX_nrm_areas_row ON {{ this }} (_raw_row_id); CREATE INDEX IX_nrm_areas_key ON {{ this }} ([area_id]);', as_columnstore=false) }}
WITH lexical AS (
SELECT r.*, {{ v31_text('r.[area_id]') }} AS [_src_area_id],{{ v31_text('r.[area_name]') }} AS [_src_area_name],{{ v31_text('r.[city_id]') }} AS [_src_city_id],{{ v31_text('r.[hub_id]') }} AS [_src_hub_id], ROW_NUMBER() OVER(PARTITION BY r._row_sha256 ORDER BY r._source_record_number) AS _duplicate_rank
FROM {{ v31_snapshot_source('areas') }} r
), typed AS (
SELECT x.[_raw_row_id],x.[_snapshot_id],x.[_source_file_id],x.[_source_record_number],x.[_source_row_number],x.[_batch_id],x.[_row_sha256],x.[_loaded_at_utc],x.[_duplicate_rank],
 x.[_src_area_id],x.[_src_area_name],x.[_src_city_id],x.[_src_hub_id], UPPER(x.[_src_area_id]) AS [area_id],{{ v31_area_name('x.[_src_area_name]') }} AS [area_name],UPPER(x.[_src_city_id]) AS [city_id],UPPER(x.[_src_hub_id]) AS [hub_id] FROM lexical x
), keyed AS (
SELECT n.*, SUM(CASE WHEN _duplicate_rank=1 THEN 1 ELSE 0 END) OVER(PARTITION BY [area_id]) AS _key_versions FROM typed n
)
SELECT n.*, {{ v31_disposition(['area_id']) }} _base_disposition,
CONVERT(BIT,CASE WHEN (r.[area_id]<>COALESCE(CONVERT(NVARCHAR(256),n.[area_id]),N'') COLLATE Latin1_General_100_BIN2 OR DATALENGTH(r.[area_id])<>DATALENGTH(COALESCE(CONVERT(NVARCHAR(256),n.[area_id]),N''))) OR (r.[area_name]<>COALESCE(CONVERT(NVARCHAR(256),n.[area_name]),N'') COLLATE Latin1_General_100_BIN2 OR DATALENGTH(r.[area_name])<>DATALENGTH(COALESCE(CONVERT(NVARCHAR(256),n.[area_name]),N''))) OR (r.[city_id]<>COALESCE(CONVERT(NVARCHAR(256),n.[city_id]),N'') COLLATE Latin1_General_100_BIN2 OR DATALENGTH(r.[city_id])<>DATALENGTH(COALESCE(CONVERT(NVARCHAR(256),n.[city_id]),N''))) OR (r.[hub_id]<>COALESCE(CONVERT(NVARCHAR(256),n.[hub_id]),N'') COLLATE Latin1_General_100_BIN2 OR DATALENGTH(r.[hub_id])<>DATALENGTH(COALESCE(CONVERT(NVARCHAR(256),n.[hub_id]),N''))) THEN 1 ELSE 0 END) _normalized
FROM keyed n JOIN {{ v31_snapshot_source('areas') }} r ON r._raw_row_id=n._raw_row_id

