"""DDL for T08 technical audit, 16 lossless raw tables and pinned read views."""
from __future__ import annotations

import re

from environment import ROOT, assert_connection, write_guard_sql
from raw_source import DATASET, TABLES

AUDIT_DDL = {
    'RawSnapshot': '''snapshot_id UNIQUEIDENTIFIER NOT NULL CONSTRAINT PK_RawSnapshot PRIMARY KEY,
dataset_key NVARCHAR(128) NOT NULL, dataset_version CHAR(64) NOT NULL,
status VARCHAR(16) NOT NULL CHECK(status IN ('LOADING','READY','FAILED')),
load_batch_id UNIQUEIDENTIFIER NOT NULL, manifest_sha256 CHAR(64) NOT NULL,
expected_rows BIGINT NOT NULL, loaded_rows BIGINT NOT NULL DEFAULT 0,
verified_files INT NOT NULL DEFAULT 0, created_at_utc DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME(),
finished_at_utc DATETIME2(3) NULL,
CONSTRAINT UQ_RawSnapshot_Version UNIQUE(dataset_key,dataset_version)''',
    'RawBatch': '''batch_id UNIQUEIDENTIFIER NOT NULL CONSTRAINT PK_RawBatch PRIMARY KEY,
dataset_key NVARCHAR(128) NOT NULL, dataset_version CHAR(64) NULL,
snapshot_id UNIQUEIDENTIFIER NULL, source_ref NVARCHAR(2048) NOT NULL,
status VARCHAR(16) NOT NULL CHECK(status IN ('RUNNING','SUCCESS','REUSED','FAILED')),
started_at_utc DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME(), finished_at_utc DATETIME2(3) NULL,
rows_read BIGINT NOT NULL DEFAULT 0, rows_inserted BIGINT NOT NULL DEFAULT 0,
rows_attempted BIGINT NOT NULL DEFAULT 0,
elapsed_seconds DECIMAL(18,4) NULL, error_message NVARCHAR(MAX) NULL,
loader_version VARCHAR(32) NOT NULL,
CONSTRAINT FK_RawBatch_Snapshot FOREIGN KEY(snapshot_id) REFERENCES audit.RawSnapshot(snapshot_id)''',
    'RawFile': '''file_id BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_RawFile PRIMARY KEY,
batch_id UNIQUEIDENTIFIER NOT NULL, snapshot_id UNIQUEIDENTIFIER NULL,
file_name NVARCHAR(128) NOT NULL, expected_sha256 CHAR(64) NOT NULL, actual_sha256 CHAR(64) NULL,
source_bytes BIGINT NULL, expected_rows BIGINT NOT NULL, source_rows BIGINT NOT NULL DEFAULT 0,
loaded_rows BIGINT NOT NULL DEFAULT 0, verified_rows BIGINT NOT NULL DEFAULT 0,
status VARCHAR(20) NOT NULL, header_json NVARCHAR(MAX) NOT NULL,
max_utf16_units_json NVARCHAR(MAX) NULL, source_content_sha256 CHAR(64) NULL,
stored_content_sha256 CHAR(64) NULL, error_message NVARCHAR(MAX) NULL,
started_at_utc DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME(), finished_at_utc DATETIME2(3) NULL,
load_seconds DECIMAL(18,4) NULL, verify_seconds DECIMAL(18,4) NULL,
CONSTRAINT FK_RawFile_Batch FOREIGN KEY(batch_id) REFERENCES audit.RawBatch(batch_id),
CONSTRAINT UQ_RawFile_BatchFile UNIQUE(batch_id,file_name)''',
    'RawActiveSnapshot': '''dataset_key NVARCHAR(128) NOT NULL CONSTRAINT PK_RawActiveSnapshot PRIMARY KEY,
snapshot_id UNIQUEIDENTIFIER NOT NULL, activated_by_batch_id UNIQUEIDENTIFIER NOT NULL,
activated_at_utc DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME(),
CONSTRAINT FK_RawActive_Snapshot FOREIGN KEY(snapshot_id) REFERENCES audit.RawSnapshot(snapshot_id),
CONSTRAINT FK_RawActive_Batch FOREIGN KEY(activated_by_batch_id) REFERENCES audit.RawBatch(batch_id)''',
    'RawPublication': '''publication_id BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_RawPublication PRIMARY KEY,
dataset_key NVARCHAR(128) NOT NULL, previous_snapshot_id UNIQUEIDENTIFIER NULL,
snapshot_id UNIQUEIDENTIFIER NOT NULL, batch_id UNIQUEIDENTIFIER NOT NULL,
action VARCHAR(24) NOT NULL, published_at_utc DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME(),
CONSTRAINT FK_RawPublication_Snapshot FOREIGN KEY(snapshot_id) REFERENCES audit.RawSnapshot(snapshot_id),
CONSTRAINT FK_RawPublication_Batch FOREIGN KEY(batch_id) REFERENCES audit.RawBatch(batch_id)''',
}


def ddl_batches():
    batches = []
    for name, body in AUDIT_DDL.items():
        batches.append(f"IF OBJECT_ID(N'audit.{name}') IS NULL BEGIN CREATE TABLE [audit].[{name}] ({body}); END;")
    for table, spec in TABLES.items():
        business = ',\n'.join(f'[{col}] NVARCHAR({length}) COLLATE Latin1_General_100_BIN2 NOT NULL' for col, length in spec['columns'].items())
        body = f'''[_raw_row_id] BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT [PK_raw_{table}] PRIMARY KEY CLUSTERED,
[_snapshot_id] UNIQUEIDENTIFIER NOT NULL, [_source_file_id] BIGINT NOT NULL,
[_source_record_number] BIGINT NOT NULL, [_source_row_number] BIGINT NOT NULL,
[_batch_id] UNIQUEIDENTIFIER NOT NULL, [_row_sha256] BINARY(32) NOT NULL,
[_loaded_at_utc] DATETIME2(3) NOT NULL CONSTRAINT [DF_raw_{table}_loaded] DEFAULT SYSUTCDATETIME(),
{business},
CONSTRAINT [UQ_raw_{table}_record] UNIQUE NONCLUSTERED ([_snapshot_id],[_source_record_number])'''
        batches.append(f"IF OBJECT_ID(N'raw.{table}') IS NULL BEGIN CREATE TABLE [raw].[{table}] ({body}); END;")
        columns = ','.join('r.[' + col + ']' for col in [
            '_raw_row_id', '_snapshot_id', '_source_file_id', '_source_record_number',
            '_source_row_number', '_batch_id', '_row_sha256', '_loaded_at_utc', *spec['columns'],
        ])
        view = f'''CREATE VIEW [raw].[v_current_{table}] AS
SELECT {columns} FROM [raw].[{table}] r
WHERE r._snapshot_id=TRY_CONVERT(UNIQUEIDENTIFIER,SESSION_CONTEXT(N'v31_raw_snapshot'))
AND EXISTS(SELECT 1 FROM audit.RawSnapshot s WHERE s.snapshot_id=r._snapshot_id AND s.status='READY');'''
        batches.append(f"IF OBJECT_ID(N'raw.v_current_{table}') IS NULL EXEC(N'{view.replace(chr(39), chr(39)*2)}');")
    procedure = f'''CREATE PROCEDURE [audit].[OpenRawSnapshot] @dataset_key NVARCHAR(128)=N'{DATASET}'
AS BEGIN
 SET NOCOUNT ON;
 DECLARE @snapshot UNIQUEIDENTIFIER=TRY_CONVERT(UNIQUEIDENTIFIER,SESSION_CONTEXT(N'v31_raw_snapshot'));
 IF @snapshot IS NOT NULL BEGIN
  IF NOT EXISTS(SELECT 1 FROM audit.RawSnapshot WHERE snapshot_id=@snapshot AND dataset_key=@dataset_key AND status='READY')
   THROW 51041,N'READER_SESSION_ALREADY_PINNED_TO_ANOTHER_DATASET',1;
  SELECT @snapshot snapshot_id; RETURN;
 END;
 SELECT @snapshot=a.snapshot_id FROM audit.RawActiveSnapshot a JOIN audit.RawSnapshot s ON s.snapshot_id=a.snapshot_id
 WHERE a.dataset_key=@dataset_key AND s.dataset_key=@dataset_key AND s.status='READY' AND s.verified_files=16;
 IF @snapshot IS NULL THROW 51042,N'NO_COMPLETE_ACTIVE_RAW_SNAPSHOT',1;
 EXEC sys.sp_set_session_context @key=N'v31_raw_snapshot',@value=@snapshot,@read_only=1;
 SELECT @snapshot snapshot_id;
END;'''
    batches.append("IF OBJECT_ID(N'audit.OpenRawSnapshot') IS NULL EXEC(N'" + procedure.replace("'", "''") + "');")
    batches.append("IF DATABASE_PRINCIPAL_ID(N'v31_raw_reader') IS NULL CREATE ROLE [v31_raw_reader] AUTHORIZATION [dbo];")
    batches.append('GRANT EXECUTE ON OBJECT::audit.OpenRawSnapshot TO [v31_raw_reader];')
    for table in TABLES:
        batches.append(f'DENY SELECT,INSERT,UPDATE,DELETE ON OBJECT::raw.[{table}] TO [v31_raw_reader];')
        batches.append(f'GRANT SELECT ON OBJECT::raw.[v_current_{table}] TO [v31_raw_reader];')
    return batches


def render_sql():
    return '-- T08 only. Execute in ExpressCourierDW_V3_1. No business transformations.\n\n' + '\nGO\n\n'.join(write_guard_sql() + b for b in ddl_batches()) + '\n'


def validate_raw_schema(connection):
    for table, spec in TABLES.items():
        rows = connection.cursor().execute('''SELECT c.name,t.name,c.max_length,c.is_nullable
FROM sys.columns c JOIN sys.types t ON t.user_type_id=c.user_type_id
WHERE c.object_id=OBJECT_ID(?) ORDER BY c.column_id''', 'raw.' + table).fetchall()
        actual = [(r[0], r[1], int(r[2]), bool(r[3])) for r in rows if not r[0].startswith('_')]
        expected = [(col, 'nvarchar', length * 2, False) for col, length in spec['columns'].items()]
        if actual != expected:
            raise RuntimeError('RAW_SCHEMA_MISMATCH: ' + table)
        if [r[0] for r in rows[:8]] != ['_raw_row_id', '_snapshot_id', '_source_file_id', '_source_record_number', '_source_row_number', '_batch_id', '_row_sha256', '_loaded_at_utc']:
            raise RuntimeError('RAW_METADATA_MISMATCH: ' + table)
    return True


def ensure_schema(connection):
    assert_connection(connection)
    sql_path = ROOT / 'sql/v3_1/T08_Raw.sql'
    if sql_path.read_text(encoding='utf-8') != render_sql():
        raise RuntimeError('DDL_ARTIFACT_OUT_OF_SYNC')
    for statement in ddl_batches():
        assert_connection(connection)
        connection.cursor().execute(write_guard_sql() + statement)
    validate_raw_schema(connection)
