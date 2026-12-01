{% macro v31_t10_binding() %}
  {{ v31_write_guard() }}
  {% for v in ['t10_run_id','t10_snapshot_id'] %}
    {% if not modules.re.match('^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$', var(v)) %}
      {{ exceptions.raise_compiler_error('T10_UUID_REQUIRED') }}
    {% endif %}
  {% endfor %}
  {% for v in ['t10_dataset_version','t10_processing_version'] %}
    {% if not modules.re.match('^[0-9a-f]{64}$', var(v)) %}
      {{ exceptions.raise_compiler_error('T10_VERSION_REQUIRED') }}
    {% endif %}
  {% endfor %}
  IF NOT EXISTS(SELECT 1 FROM audit.TransformPublication p
    JOIN audit.TransformRun r ON r.run_id=p.run_id AND r.status='SUCCESS'
    JOIN audit.RawSnapshot s ON s.snapshot_id=p.snapshot_id AND s.status='READY'
    WHERE p.channel='T09' AND p.run_id='{{ var("t10_run_id") }}'
      AND p.snapshot_id='{{ var("t10_snapshot_id") }}'
      AND r.snapshot_id=p.snapshot_id AND r.processing_version=p.processing_version
      AND p.processing_version='{{ var("t10_processing_version") }}'
      AND r.dataset_version=s.dataset_version AND s.dataset_version='{{ var("t10_dataset_version") }}'
      AND s.dataset_key=N'ExpressCourierDW_v3_1_dirty_source' AND s.verified_files=16)
    THROW 51039,N'T10_T09_PUBLICATION_REQUIRED',1;
  IF EXISTS(SELECT 1 FROM audit.TransformRun WHERE status='RUNNING')
    THROW 51039,N'T10_T09_IN_PROGRESS',1;
{% endmacro %}

{% macro v31_task_state_value(col, alias='t') %}
  CASE WHEN {{ alias }}._q_{{ col }}='VALID' AND {{ alias }}.{{ col }} IS NOT NULL THEN {{ alias }}.{{ col }}
       WHEN {{ alias }}._q_{{ col }} IN ('NOT_APPLICABLE','NOT_OCCURRED') THEN N'N/A'
       ELSE N'UNKNOWN' END
{% endmacro %}
