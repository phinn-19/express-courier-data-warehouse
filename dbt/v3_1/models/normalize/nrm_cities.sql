{{ config(materialized='table', schema='transform', pre_hook=v31_transform_guard(), post_hook='CREATE UNIQUE CLUSTERED INDEX IX_nrm_cities_row ON {{ this }} (_raw_row_id); CREATE INDEX IX_nrm_cities_key ON {{ this }} ([city_id]);', as_columnstore=false) }}
WITH lexical AS (
SELECT r.*, {{ v31_text('r.[city_id]') }} AS [_src_city_id],{{ v31_text('r.[city_name]') }} AS [_src_city_name], ROW_NUMBER() OVER(PARTITION BY r._row_sha256 ORDER BY r._source_record_number) AS _duplicate_rank
FROM {{ v31_snapshot_source('cities') }} r
), typed AS (
SELECT x.[_raw_row_id],x.[_snapshot_id],x.[_source_file_id],x.[_source_record_number],x.[_source_row_number],x.[_batch_id],x.[_row_sha256],x.[_loaded_at_utc],x.[_duplicate_rank],
 x.[_src_city_id],x.[_src_city_name], UPPER(x.[_src_city_id]) AS [city_id],x.[_src_city_name] AS [city_name] FROM lexical x
), keyed AS (
SELECT n.*, SUM(CASE WHEN _duplicate_rank=1 THEN 1 ELSE 0 END) OVER(PARTITION BY [city_id]) AS _key_versions FROM typed n
)
SELECT n.*, {{ v31_disposition(['city_id']) }} _base_disposition,
CONVERT(BIT,CASE WHEN (r.[city_id]<>COALESCE(CONVERT(NVARCHAR(256),n.[city_id]),N'') COLLATE Latin1_General_100_BIN2 OR DATALENGTH(r.[city_id])<>DATALENGTH(COALESCE(CONVERT(NVARCHAR(256),n.[city_id]),N''))) OR (r.[city_name]<>COALESCE(CONVERT(NVARCHAR(256),n.[city_name]),N'') COLLATE Latin1_General_100_BIN2 OR DATALENGTH(r.[city_name])<>DATALENGTH(COALESCE(CONVERT(NVARCHAR(256),n.[city_name]),N''))) THEN 1 ELSE 0 END) _normalized
FROM keyed n JOIN {{ v31_snapshot_source('cities') }} r ON r._raw_row_id=n._raw_row_id

