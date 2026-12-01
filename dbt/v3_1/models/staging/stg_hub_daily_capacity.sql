{{ config(materialized='table', schema='stg', pre_hook=v31_transform_guard(), post_hook='CREATE UNIQUE CLUSTERED INDEX IX_stg_hub_daily_capacity_key ON {{ this }} ([hub_id],[work_date]);', as_columnstore=false) }}
WITH q AS (
SELECT i._raw_row_id,COUNT_BIG(*) _issue_count,
SUM(CASE WHEN i.action IN ('NULL_FIELD','FLAG_ONLY') THEN 1 ELSE 0 END) _invalid_count,
STRING_AGG(CONVERT(NVARCHAR(MAX),i.error_code+':'+i.field_name),N';') WITHIN GROUP (ORDER BY i.error_code,i.field_name) _issue_codes,
MAX(CASE WHEN i.field_name=N'hub_id' AND i.action IN ('NULL_FIELD','FLAG_ONLY') THEN 1 ELSE 0 END) AS [bad_hub_id],MAX(CASE WHEN i.field_name=N'hub_id' AND i.action='NULL_FIELD' THEN 1 ELSE 0 END) AS [null_hub_id],MAX(CASE WHEN i.field_name=N'work_date' AND i.action IN ('NULL_FIELD','FLAG_ONLY') THEN 1 ELSE 0 END) AS [bad_work_date],MAX(CASE WHEN i.field_name=N'work_date' AND i.action='NULL_FIELD' THEN 1 ELSE 0 END) AS [null_work_date],MAX(CASE WHEN i.field_name=N'max_sort_parcels' AND i.action IN ('NULL_FIELD','FLAG_ONLY') THEN 1 ELSE 0 END) AS [bad_max_sort_parcels],MAX(CASE WHEN i.field_name=N'max_sort_parcels' AND i.action='NULL_FIELD' THEN 1 ELSE 0 END) AS [null_max_sort_parcels] FROM {{ ref('dq_issue') }} i WHERE i.source_table=N'hub_daily_capacity' GROUP BY i._raw_row_id
)
SELECT CASE WHEN q.[null_hub_id]=1 THEN CONVERT(NVARCHAR(64),NULL) ELSE n.[hub_id] END [hub_id],CONVERT(VARCHAR(16),CASE WHEN q.[bad_hub_id]=1 THEN 'ERROR' WHEN n.[hub_id] IS NULL THEN ('VALID') ELSE 'VALID' END) [_q_hub_id],CASE WHEN q.[null_work_date]=1 THEN CONVERT(DATE,NULL) ELSE n.[work_date] END [work_date],CONVERT(VARCHAR(16),CASE WHEN q.[bad_work_date]=1 THEN 'ERROR' WHEN n.[work_date] IS NULL THEN ('VALID') ELSE 'VALID' END) [_q_work_date],CASE WHEN q.[null_max_sort_parcels]=1 THEN CONVERT(INT,NULL) ELSE n.[max_sort_parcels] END [max_sort_parcels],CONVERT(VARCHAR(16),CASE WHEN q.[bad_max_sort_parcels]=1 THEN 'ERROR' WHEN n.[max_sort_parcels] IS NULL THEN ('VALID') ELSE 'VALID' END) [_q_max_sort_parcels],n._raw_row_id,n._snapshot_id,n._source_file_id,n._source_record_number,n._source_row_number,n._batch_id,n._loaded_at_utc,
CONVERT(UNIQUEIDENTIFIER,'{{ var("t09_run_id") }}') _run_id,
CONVERT(CHAR(64),'{{ var("t09_processing_version") }}') _processing_version,
CONVERT(CHAR(64),'{{ var("t09_dataset_version") }}') _dataset_version,
CONVERT(VARCHAR(24),CASE WHEN COALESCE(q._invalid_count,0)>0 THEN 'RETAINED_INVALID' WHEN n._normalized=1 THEN 'NORMALIZED' ELSE 'VALID' END) _quality_status,
COALESCE(q._issue_count,0) _issue_count,q._issue_codes
FROM {{ ref('nrm_hub_daily_capacity') }} n LEFT JOIN q ON n._raw_row_id=q._raw_row_id
WHERE n._base_disposition='KEEP'

