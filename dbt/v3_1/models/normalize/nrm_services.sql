{{ config(materialized='table', schema='transform', pre_hook=v31_transform_guard(), post_hook='CREATE UNIQUE CLUSTERED INDEX IX_nrm_services_row ON {{ this }} (_raw_row_id); CREATE INDEX IX_nrm_services_key ON {{ this }} ([service_id]);', as_columnstore=false) }}
WITH lexical AS (
SELECT r.*, {{ v31_text('r.[service_id]') }} AS [_src_service_id],{{ v31_text('r.[service_name]') }} AS [_src_service_name],{{ v31_text('r.[sla_hours]') }} AS [_src_sla_hours],{{ v31_text('r.[pickup_target_hours]') }} AS [_src_pickup_target_hours], ROW_NUMBER() OVER(PARTITION BY r._row_sha256 ORDER BY r._source_record_number) AS _duplicate_rank
FROM {{ v31_snapshot_source('services') }} r
), typed AS (
SELECT x.[_raw_row_id],x.[_snapshot_id],x.[_source_file_id],x.[_source_record_number],x.[_source_row_number],x.[_batch_id],x.[_row_sha256],x.[_loaded_at_utc],x.[_duplicate_rank],
 x.[_src_service_id],x.[_src_service_name],x.[_src_sla_hours],x.[_src_pickup_target_hours], UPPER(x.[_src_service_id]) AS [service_id],x.[_src_service_name] AS [service_name],TRY_CONVERT(INT,x.[_src_sla_hours]) AS [sla_hours],TRY_CONVERT(INT,x.[_src_pickup_target_hours]) AS [pickup_target_hours] FROM lexical x
), keyed AS (
SELECT n.*, SUM(CASE WHEN _duplicate_rank=1 THEN 1 ELSE 0 END) OVER(PARTITION BY [service_id]) AS _key_versions FROM typed n
)
SELECT n.*, {{ v31_disposition(['service_id']) }} _base_disposition,
CONVERT(BIT,CASE WHEN (r.[service_id]<>COALESCE(CONVERT(NVARCHAR(256),n.[service_id]),N'') COLLATE Latin1_General_100_BIN2 OR DATALENGTH(r.[service_id])<>DATALENGTH(COALESCE(CONVERT(NVARCHAR(256),n.[service_id]),N''))) OR (r.[service_name]<>COALESCE(CONVERT(NVARCHAR(256),n.[service_name]),N'') COLLATE Latin1_General_100_BIN2 OR DATALENGTH(r.[service_name])<>DATALENGTH(COALESCE(CONVERT(NVARCHAR(256),n.[service_name]),N''))) OR (r.[sla_hours]<>COALESCE(CONVERT(NVARCHAR(256),n.[_src_sla_hours]),N'') COLLATE Latin1_General_100_BIN2 OR DATALENGTH(r.[sla_hours])<>DATALENGTH(COALESCE(CONVERT(NVARCHAR(256),n.[_src_sla_hours]),N''))) OR (r.[pickup_target_hours]<>COALESCE(CONVERT(NVARCHAR(256),n.[_src_pickup_target_hours]),N'') COLLATE Latin1_General_100_BIN2 OR DATALENGTH(r.[pickup_target_hours])<>DATALENGTH(COALESCE(CONVERT(NVARCHAR(256),n.[_src_pickup_target_hours]),N''))) THEN 1 ELSE 0 END) _normalized
FROM keyed n JOIN {{ v31_snapshot_source('services') }} r ON r._raw_row_id=n._raw_row_id

