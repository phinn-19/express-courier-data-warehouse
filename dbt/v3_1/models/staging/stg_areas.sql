{{ config(materialized='table', schema='stg', pre_hook=v31_transform_guard(), post_hook='CREATE UNIQUE CLUSTERED INDEX IX_stg_areas_key ON {{ this }} ([area_id]);', as_columnstore=false) }}
WITH q AS (
SELECT i._raw_row_id,COUNT_BIG(*) _issue_count,
SUM(CASE WHEN i.action IN ('NULL_FIELD','FLAG_ONLY') THEN 1 ELSE 0 END) _invalid_count,
STRING_AGG(CONVERT(NVARCHAR(MAX),i.error_code+':'+i.field_name),N';') WITHIN GROUP (ORDER BY i.error_code,i.field_name) _issue_codes,
MAX(CASE WHEN i.field_name=N'area_id' AND i.action IN ('NULL_FIELD','FLAG_ONLY') THEN 1 ELSE 0 END) AS [bad_area_id],MAX(CASE WHEN i.field_name=N'area_id' AND i.action='NULL_FIELD' THEN 1 ELSE 0 END) AS [null_area_id],MAX(CASE WHEN i.field_name=N'area_name' AND i.action IN ('NULL_FIELD','FLAG_ONLY') THEN 1 ELSE 0 END) AS [bad_area_name],MAX(CASE WHEN i.field_name=N'area_name' AND i.action='NULL_FIELD' THEN 1 ELSE 0 END) AS [null_area_name],MAX(CASE WHEN i.field_name=N'city_id' AND i.action IN ('NULL_FIELD','FLAG_ONLY') THEN 1 ELSE 0 END) AS [bad_city_id],MAX(CASE WHEN i.field_name=N'city_id' AND i.action='NULL_FIELD' THEN 1 ELSE 0 END) AS [null_city_id],MAX(CASE WHEN i.field_name=N'hub_id' AND i.action IN ('NULL_FIELD','FLAG_ONLY') THEN 1 ELSE 0 END) AS [bad_hub_id],MAX(CASE WHEN i.field_name=N'hub_id' AND i.action='NULL_FIELD' THEN 1 ELSE 0 END) AS [null_hub_id] FROM {{ ref('dq_issue') }} i WHERE i.source_table=N'areas' GROUP BY i._raw_row_id
)
SELECT CASE WHEN q.[null_area_id]=1 THEN CONVERT(NVARCHAR(64),NULL) ELSE n.[area_id] END [area_id],CONVERT(VARCHAR(16),CASE WHEN q.[bad_area_id]=1 THEN 'ERROR' WHEN n.[area_id] IS NULL THEN ('VALID') ELSE 'VALID' END) [_q_area_id],CASE WHEN q.[null_area_name]=1 THEN CONVERT(NVARCHAR(256),NULL) ELSE n.[area_name] END [area_name],CONVERT(VARCHAR(16),CASE WHEN q.[bad_area_name]=1 THEN 'ERROR' WHEN n.[area_name] IS NULL THEN ('VALID') ELSE 'VALID' END) [_q_area_name],CASE WHEN q.[null_city_id]=1 THEN CONVERT(NVARCHAR(64),NULL) ELSE n.[city_id] END [city_id],CONVERT(VARCHAR(16),CASE WHEN q.[bad_city_id]=1 THEN 'ERROR' WHEN n.[city_id] IS NULL THEN ('VALID') ELSE 'VALID' END) [_q_city_id],CASE WHEN q.[null_hub_id]=1 THEN CONVERT(NVARCHAR(64),NULL) ELSE n.[hub_id] END [hub_id],CONVERT(VARCHAR(16),CASE WHEN q.[bad_hub_id]=1 THEN 'ERROR' WHEN n.[hub_id] IS NULL THEN ('VALID') ELSE 'VALID' END) [_q_hub_id],n._raw_row_id,n._snapshot_id,n._source_file_id,n._source_record_number,n._source_row_number,n._batch_id,n._loaded_at_utc,
CONVERT(UNIQUEIDENTIFIER,'{{ var("t09_run_id") }}') _run_id,
CONVERT(CHAR(64),'{{ var("t09_processing_version") }}') _processing_version,
CONVERT(CHAR(64),'{{ var("t09_dataset_version") }}') _dataset_version,
CONVERT(VARCHAR(24),CASE WHEN COALESCE(q._invalid_count,0)>0 THEN 'RETAINED_INVALID' WHEN n._normalized=1 THEN 'NORMALIZED' ELSE 'VALID' END) _quality_status,
COALESCE(q._issue_count,0) _issue_count,q._issue_codes
FROM {{ ref('nrm_areas') }} n LEFT JOIN q ON n._raw_row_id=q._raw_row_id
WHERE n._base_disposition='KEEP'

