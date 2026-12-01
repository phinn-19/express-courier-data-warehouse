-- Only T09 run metadata. All DDL/DML entry points prepend T07 write_guard_sql().
IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS'
 OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'audit.TransformRun') IS NULL
CREATE TABLE audit.TransformRun (
 run_id UNIQUEIDENTIFIER NOT NULL CONSTRAINT PK_TransformRun PRIMARY KEY,
 snapshot_id UNIQUEIDENTIFIER NOT NULL,
 dataset_version CHAR(64) NOT NULL,
 processing_version CHAR(64) NOT NULL,
 status VARCHAR(16) NOT NULL CHECK(status IN ('RUNNING','SUCCESS','FAILED')),
 started_at_utc DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME(),
 finished_at_utc DATETIME2(3), elapsed_seconds DECIMAL(18,3), evidence_path NVARCHAR(1024),
 error_message NVARCHAR(MAX),
 CONSTRAINT FK_TransformRun_Snapshot FOREIGN KEY(snapshot_id) REFERENCES audit.RawSnapshot(snapshot_id)
);
IF OBJECT_ID(N'audit.DQIssueHistory') IS NULL
CREATE TABLE audit.DQIssueHistory (
 snapshot_id UNIQUEIDENTIFIER NOT NULL, processing_version CHAR(64) NOT NULL,
 source_table NVARCHAR(64) NOT NULL, raw_row_id BIGINT NOT NULL,
 error_code NVARCHAR(64) NOT NULL, field_name NVARCHAR(64) NOT NULL,
 source_file_id BIGINT NOT NULL, source_record_number BIGINT NOT NULL,
 source_value NVARCHAR(256), action NVARCHAR(32) NOT NULL, rule_description NVARCHAR(256) NOT NULL,
 final_disposition VARCHAR(24) NOT NULL, first_run_id UNIQUEIDENTIFIER NOT NULL,
 checked_at_utc DATETIME2(7) NOT NULL,
 CONSTRAINT PK_DQIssueHistory PRIMARY KEY(snapshot_id,processing_version,source_table,raw_row_id,error_code,field_name)
);
IF OBJECT_ID(N'audit.TransformPublication') IS NULL
CREATE TABLE audit.TransformPublication (
 channel VARCHAR(16) NOT NULL CONSTRAINT PK_TransformPublication PRIMARY KEY CHECK(channel='T09'),
 run_id UNIQUEIDENTIFIER NOT NULL REFERENCES audit.TransformRun(run_id),
 snapshot_id UNIQUEIDENTIFIER NOT NULL, processing_version CHAR(64) NOT NULL,
 published_at_utc DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME()
);
