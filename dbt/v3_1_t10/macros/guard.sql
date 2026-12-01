{% macro v31_write_guard() %}
    {% if env_var('EXPRESS_DW_MODE', 'legacy') != 'v3_1' %}
        {{ exceptions.raise_compiler_error('V31_MODE_REFUSED') }}
    {% endif %}
    {% if target.name != 'v3_1' %}
        {{ exceptions.raise_compiler_error('V31_TARGET_REFUSED') }}
    {% endif %}
    {% if target.server | lower != 'laptop-fepl79dg\\sqlexpress' %}
        {{ exceptions.raise_compiler_error('V31_SERVER_REFUSED') }}
    {% endif %}
    {% if target.database != 'ExpressCourierDW_V3_1' %}
        {{ exceptions.raise_compiler_error('V31_DATABASE_REFUSED') }}
    {% endif %}
    {% if target.schema != 'transform' %}
        {{ exceptions.raise_compiler_error('V31_SCHEMA_REFUSED') }}
    {% endif %}
    IF CONVERT(NVARCHAR(128), SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS'
       OR DB_NAME() <> N'ExpressCourierDW_V3_1'
        THROW 51031, N'V31_WRITE_GUARD_REFUSED', 1;
    IF (SELECT SUM(CONVERT(BIGINT, FILEPROPERTY(name, 'SpaceUsed'))) * 8.0 / 1024
        FROM sys.database_files WHERE type = 0) >= 9216
        THROW 51033, N'V31_DATA_CAPACITY_REFUSED', 1;
{% endmacro %}

{% macro v31_check_connection() %}
    {% do run_query(v31_write_guard()) %}
    {% set result = run_query("SELECT CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) AS server_name, DB_NAME() AS database_name") %}
    {% if execute %}
        {{ log('V31_CONNECTION_GUARD_PASS ' ~ result.rows[0][0] ~ ' / ' ~ result.rows[0][1], info=True) }}
    {% endif %}
{% endmacro %}
