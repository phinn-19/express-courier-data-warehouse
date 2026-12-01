{% macro v31_uuid(value) %}
  {% if not modules.re.match('^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$', value) %}
    {{ exceptions.raise_compiler_error('T09_UUID_REQUIRED') }}
  {% endif %}
  {{ return("CONVERT(UNIQUEIDENTIFIER,'" ~ value ~ "')") }}
{% endmacro %}

{% macro v31_disposition(keys, alias='n') %}
  CONVERT(VARCHAR(16),CASE WHEN {{ alias }}._duplicate_rank>1 THEN 'DUPLICATE'
  WHEN {% for key in keys %}{{ alias }}.[{{ key }}] IS NULL OR {% endfor %}
  {{ alias }}._key_versions>1 THEN 'QUARANTINED' ELSE 'KEEP' END)
{% endmacro %}

{% macro v31_snapshot_source(table) %}
  (SELECT r.* FROM {{ source('v31_raw', table) }} r
   WHERE r._snapshot_id = {{ v31_uuid(var('t09_snapshot_id')) }}
   AND EXISTS (SELECT 1 FROM audit.RawSnapshot s WHERE s.snapshot_id=r._snapshot_id
               AND s.status='READY' AND s.dataset_key=N'ExpressCourierDW_v3_1_dirty_source'))
{% endmacro %}

{% macro v31_transform_guard() %}
  {% for key in ['t09_dataset_version', 't09_processing_version'] %}
    {% if not modules.re.match('^[0-9a-f]{64}$', var(key)) %}
      {{ exceptions.raise_compiler_error('T09_VERSION_SHA256_REQUIRED') }}
    {% endif %}
  {% endfor %}
  {{ v31_write_guard() }}
  IF NOT EXISTS (
    SELECT 1 FROM audit.TransformRun t JOIN audit.RawSnapshot s ON s.snapshot_id=t.snapshot_id
    WHERE t.run_id={{ v31_uuid(var('t09_run_id')) }}
      AND t.snapshot_id={{ v31_uuid(var('t09_snapshot_id')) }}
      AND t.status='RUNNING' AND s.status='READY' AND s.verified_files=16
      AND t.dataset_version=s.dataset_version AND s.dataset_version='{{ var("t09_dataset_version") }}'
      AND t.processing_version='{{ var("t09_processing_version") }}'
      AND s.dataset_key=N'ExpressCourierDW_v3_1_dirty_source'
  ) THROW 51039,N'T09_RUN_SNAPSHOT_BINDING_REFUSED',1;
{% endmacro %}

{% macro v31_text(col) %}
  NULLIF(TRIM(REPLACE(REPLACE(REPLACE(REPLACE({{ col }},NCHAR(9),N' '),NCHAR(10),N' '),NCHAR(13),N' '),NCHAR(160),N' ')),N'')
{% endmacro %}

{% macro v31_area_name(col) %}
  {# Vietnamese proper area names use initial capitals per word; no lookup or oracle. #}
  CONVERT(NVARCHAR(256),(SELECT STRING_AGG(UPPER(LEFT(value,1))+LOWER(SUBSTRING(value,2,256)),N' ')
    WITHIN GROUP(ORDER BY ordinal) FROM STRING_SPLIT({{ col }},N' ',1) WHERE value<>N''))
{% endmacro %}

{% macro v31_local_datetime(col, date_only=false) %}
  {# Strict source shapes; never fall through to locale or ambiguous mm/dd. #}
  CASE
  WHEN LEN({{ col }})={{ 10 if date_only else 19 }} AND {{ col }} LIKE N'{{ "[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]" ~ ("" if date_only else " [0-9][0-9]:[0-9][0-9]:[0-9][0-9]") }}'
    THEN TRY_CONVERT({{ 'DATE' if date_only else 'DATETIME2(0)' }},{{ col }},{{ 23 if date_only else 120 }})
  WHEN LEN({{ col }})={{ 10 if date_only else 19 }} AND {{ col }} LIKE N'{{ "[0-9][0-9]/[0-9][0-9]/[0-9][0-9][0-9][0-9]" ~ ("" if date_only else " [0-9][0-9]:[0-9][0-9]:[0-9][0-9]") }}'
    THEN TRY_CONVERT({{ 'DATE' if date_only else 'DATETIME2(0)' }},{{ col }},103)
  END
{% endmacro %}
