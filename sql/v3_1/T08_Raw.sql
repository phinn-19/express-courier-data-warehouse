-- T08 only. Execute in ExpressCourierDW_V3_1. No business transformations.

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'audit.RawSnapshot') IS NULL BEGIN CREATE TABLE [audit].[RawSnapshot] (snapshot_id UNIQUEIDENTIFIER NOT NULL CONSTRAINT PK_RawSnapshot PRIMARY KEY,
dataset_key NVARCHAR(128) NOT NULL, dataset_version CHAR(64) NOT NULL,
status VARCHAR(16) NOT NULL CHECK(status IN ('LOADING','READY','FAILED')),
load_batch_id UNIQUEIDENTIFIER NOT NULL, manifest_sha256 CHAR(64) NOT NULL,
expected_rows BIGINT NOT NULL, loaded_rows BIGINT NOT NULL DEFAULT 0,
verified_files INT NOT NULL DEFAULT 0, created_at_utc DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME(),
finished_at_utc DATETIME2(3) NULL,
CONSTRAINT UQ_RawSnapshot_Version UNIQUE(dataset_key,dataset_version)); END;
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'audit.RawBatch') IS NULL BEGIN CREATE TABLE [audit].[RawBatch] (batch_id UNIQUEIDENTIFIER NOT NULL CONSTRAINT PK_RawBatch PRIMARY KEY,
dataset_key NVARCHAR(128) NOT NULL, dataset_version CHAR(64) NULL,
snapshot_id UNIQUEIDENTIFIER NULL, source_ref NVARCHAR(2048) NOT NULL,
status VARCHAR(16) NOT NULL CHECK(status IN ('RUNNING','SUCCESS','REUSED','FAILED')),
started_at_utc DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME(), finished_at_utc DATETIME2(3) NULL,
rows_read BIGINT NOT NULL DEFAULT 0, rows_inserted BIGINT NOT NULL DEFAULT 0,
rows_attempted BIGINT NOT NULL DEFAULT 0,
elapsed_seconds DECIMAL(18,4) NULL, error_message NVARCHAR(MAX) NULL,
loader_version VARCHAR(32) NOT NULL,
CONSTRAINT FK_RawBatch_Snapshot FOREIGN KEY(snapshot_id) REFERENCES audit.RawSnapshot(snapshot_id)); END;
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'audit.RawFile') IS NULL BEGIN CREATE TABLE [audit].[RawFile] (file_id BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_RawFile PRIMARY KEY,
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
CONSTRAINT UQ_RawFile_BatchFile UNIQUE(batch_id,file_name)); END;
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'audit.RawActiveSnapshot') IS NULL BEGIN CREATE TABLE [audit].[RawActiveSnapshot] (dataset_key NVARCHAR(128) NOT NULL CONSTRAINT PK_RawActiveSnapshot PRIMARY KEY,
snapshot_id UNIQUEIDENTIFIER NOT NULL, activated_by_batch_id UNIQUEIDENTIFIER NOT NULL,
activated_at_utc DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME(),
CONSTRAINT FK_RawActive_Snapshot FOREIGN KEY(snapshot_id) REFERENCES audit.RawSnapshot(snapshot_id),
CONSTRAINT FK_RawActive_Batch FOREIGN KEY(activated_by_batch_id) REFERENCES audit.RawBatch(batch_id)); END;
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'audit.RawPublication') IS NULL BEGIN CREATE TABLE [audit].[RawPublication] (publication_id BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_RawPublication PRIMARY KEY,
dataset_key NVARCHAR(128) NOT NULL, previous_snapshot_id UNIQUEIDENTIFIER NULL,
snapshot_id UNIQUEIDENTIFIER NOT NULL, batch_id UNIQUEIDENTIFIER NOT NULL,
action VARCHAR(24) NOT NULL, published_at_utc DATETIME2(3) NOT NULL DEFAULT SYSUTCDATETIME(),
CONSTRAINT FK_RawPublication_Snapshot FOREIGN KEY(snapshot_id) REFERENCES audit.RawSnapshot(snapshot_id),
CONSTRAINT FK_RawPublication_Batch FOREIGN KEY(batch_id) REFERENCES audit.RawBatch(batch_id)); END;
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.cities') IS NULL BEGIN CREATE TABLE [raw].[cities] ([_raw_row_id] BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT [PK_raw_cities] PRIMARY KEY CLUSTERED,
[_snapshot_id] UNIQUEIDENTIFIER NOT NULL, [_source_file_id] BIGINT NOT NULL,
[_source_record_number] BIGINT NOT NULL, [_source_row_number] BIGINT NOT NULL,
[_batch_id] UNIQUEIDENTIFIER NOT NULL, [_row_sha256] BINARY(32) NOT NULL,
[_loaded_at_utc] DATETIME2(3) NOT NULL CONSTRAINT [DF_raw_cities_loaded] DEFAULT SYSUTCDATETIME(),
[city_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[city_name] NVARCHAR(256) COLLATE Latin1_General_100_BIN2 NOT NULL,
CONSTRAINT [UQ_raw_cities_record] UNIQUE NONCLUSTERED ([_snapshot_id],[_source_record_number])); END;
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.v_current_cities') IS NULL EXEC(N'CREATE VIEW [raw].[v_current_cities] AS
SELECT r.[_raw_row_id],r.[_snapshot_id],r.[_source_file_id],r.[_source_record_number],r.[_source_row_number],r.[_batch_id],r.[_row_sha256],r.[_loaded_at_utc],r.[city_id],r.[city_name] FROM [raw].[cities] r
WHERE r._snapshot_id=TRY_CONVERT(UNIQUEIDENTIFIER,SESSION_CONTEXT(N''v31_raw_snapshot''))
AND EXISTS(SELECT 1 FROM audit.RawSnapshot s WHERE s.snapshot_id=r._snapshot_id AND s.status=''READY'');');
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.hubs') IS NULL BEGIN CREATE TABLE [raw].[hubs] ([_raw_row_id] BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT [PK_raw_hubs] PRIMARY KEY CLUSTERED,
[_snapshot_id] UNIQUEIDENTIFIER NOT NULL, [_source_file_id] BIGINT NOT NULL,
[_source_record_number] BIGINT NOT NULL, [_source_row_number] BIGINT NOT NULL,
[_batch_id] UNIQUEIDENTIFIER NOT NULL, [_row_sha256] BINARY(32) NOT NULL,
[_loaded_at_utc] DATETIME2(3) NOT NULL CONSTRAINT [DF_raw_hubs_loaded] DEFAULT SYSUTCDATETIME(),
[hub_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[hub_name] NVARCHAR(256) COLLATE Latin1_General_100_BIN2 NOT NULL,
[city_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
CONSTRAINT [UQ_raw_hubs_record] UNIQUE NONCLUSTERED ([_snapshot_id],[_source_record_number])); END;
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.v_current_hubs') IS NULL EXEC(N'CREATE VIEW [raw].[v_current_hubs] AS
SELECT r.[_raw_row_id],r.[_snapshot_id],r.[_source_file_id],r.[_source_record_number],r.[_source_row_number],r.[_batch_id],r.[_row_sha256],r.[_loaded_at_utc],r.[hub_id],r.[hub_name],r.[city_id] FROM [raw].[hubs] r
WHERE r._snapshot_id=TRY_CONVERT(UNIQUEIDENTIFIER,SESSION_CONTEXT(N''v31_raw_snapshot''))
AND EXISTS(SELECT 1 FROM audit.RawSnapshot s WHERE s.snapshot_id=r._snapshot_id AND s.status=''READY'');');
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.areas') IS NULL BEGIN CREATE TABLE [raw].[areas] ([_raw_row_id] BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT [PK_raw_areas] PRIMARY KEY CLUSTERED,
[_snapshot_id] UNIQUEIDENTIFIER NOT NULL, [_source_file_id] BIGINT NOT NULL,
[_source_record_number] BIGINT NOT NULL, [_source_row_number] BIGINT NOT NULL,
[_batch_id] UNIQUEIDENTIFIER NOT NULL, [_row_sha256] BINARY(32) NOT NULL,
[_loaded_at_utc] DATETIME2(3) NOT NULL CONSTRAINT [DF_raw_areas_loaded] DEFAULT SYSUTCDATETIME(),
[area_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[area_name] NVARCHAR(256) COLLATE Latin1_General_100_BIN2 NOT NULL,
[city_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[hub_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
CONSTRAINT [UQ_raw_areas_record] UNIQUE NONCLUSTERED ([_snapshot_id],[_source_record_number])); END;
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.v_current_areas') IS NULL EXEC(N'CREATE VIEW [raw].[v_current_areas] AS
SELECT r.[_raw_row_id],r.[_snapshot_id],r.[_source_file_id],r.[_source_record_number],r.[_source_row_number],r.[_batch_id],r.[_row_sha256],r.[_loaded_at_utc],r.[area_id],r.[area_name],r.[city_id],r.[hub_id] FROM [raw].[areas] r
WHERE r._snapshot_id=TRY_CONVERT(UNIQUEIDENTIFIER,SESSION_CONTEXT(N''v31_raw_snapshot''))
AND EXISTS(SELECT 1 FROM audit.RawSnapshot s WHERE s.snapshot_id=r._snapshot_id AND s.status=''READY'');');
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.services') IS NULL BEGIN CREATE TABLE [raw].[services] ([_raw_row_id] BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT [PK_raw_services] PRIMARY KEY CLUSTERED,
[_snapshot_id] UNIQUEIDENTIFIER NOT NULL, [_source_file_id] BIGINT NOT NULL,
[_source_record_number] BIGINT NOT NULL, [_source_row_number] BIGINT NOT NULL,
[_batch_id] UNIQUEIDENTIFIER NOT NULL, [_row_sha256] BINARY(32) NOT NULL,
[_loaded_at_utc] DATETIME2(3) NOT NULL CONSTRAINT [DF_raw_services_loaded] DEFAULT SYSUTCDATETIME(),
[service_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[service_name] NVARCHAR(256) COLLATE Latin1_General_100_BIN2 NOT NULL,
[sla_hours] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[pickup_target_hours] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
CONSTRAINT [UQ_raw_services_record] UNIQUE NONCLUSTERED ([_snapshot_id],[_source_record_number])); END;
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.v_current_services') IS NULL EXEC(N'CREATE VIEW [raw].[v_current_services] AS
SELECT r.[_raw_row_id],r.[_snapshot_id],r.[_source_file_id],r.[_source_record_number],r.[_source_row_number],r.[_batch_id],r.[_row_sha256],r.[_loaded_at_utc],r.[service_id],r.[service_name],r.[sla_hours],r.[pickup_target_hours] FROM [raw].[services] r
WHERE r._snapshot_id=TRY_CONVERT(UNIQUEIDENTIFIER,SESSION_CONTEXT(N''v31_raw_snapshot''))
AND EXISTS(SELECT 1 FROM audit.RawSnapshot s WHERE s.snapshot_id=r._snapshot_id AND s.status=''READY'');');
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.employees') IS NULL BEGIN CREATE TABLE [raw].[employees] ([_raw_row_id] BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT [PK_raw_employees] PRIMARY KEY CLUSTERED,
[_snapshot_id] UNIQUEIDENTIFIER NOT NULL, [_source_file_id] BIGINT NOT NULL,
[_source_record_number] BIGINT NOT NULL, [_source_row_number] BIGINT NOT NULL,
[_batch_id] UNIQUEIDENTIFIER NOT NULL, [_row_sha256] BINARY(32) NOT NULL,
[_loaded_at_utc] DATETIME2(3) NOT NULL CONSTRAINT [DF_raw_employees_loaded] DEFAULT SYSUTCDATETIME(),
[employee_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[hub_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[role] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[contract_type] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[hire_date] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
CONSTRAINT [UQ_raw_employees_record] UNIQUE NONCLUSTERED ([_snapshot_id],[_source_record_number])); END;
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.v_current_employees') IS NULL EXEC(N'CREATE VIEW [raw].[v_current_employees] AS
SELECT r.[_raw_row_id],r.[_snapshot_id],r.[_source_file_id],r.[_source_record_number],r.[_source_row_number],r.[_batch_id],r.[_row_sha256],r.[_loaded_at_utc],r.[employee_id],r.[hub_id],r.[role],r.[contract_type],r.[hire_date] FROM [raw].[employees] r
WHERE r._snapshot_id=TRY_CONVERT(UNIQUEIDENTIFIER,SESSION_CONTEXT(N''v31_raw_snapshot''))
AND EXISTS(SELECT 1 FROM audit.RawSnapshot s WHERE s.snapshot_id=r._snapshot_id AND s.status=''READY'');');
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.employee_shifts') IS NULL BEGIN CREATE TABLE [raw].[employee_shifts] ([_raw_row_id] BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT [PK_raw_employee_shifts] PRIMARY KEY CLUSTERED,
[_snapshot_id] UNIQUEIDENTIFIER NOT NULL, [_source_file_id] BIGINT NOT NULL,
[_source_record_number] BIGINT NOT NULL, [_source_row_number] BIGINT NOT NULL,
[_batch_id] UNIQUEIDENTIFIER NOT NULL, [_row_sha256] BINARY(32) NOT NULL,
[_loaded_at_utc] DATETIME2(3) NOT NULL CONSTRAINT [DF_raw_employee_shifts_loaded] DEFAULT SYSUTCDATETIME(),
[shift_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[employee_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[hub_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[role] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[work_date] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[shift_status] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[planned_start_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[planned_end_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[actual_start_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[actual_end_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[standard_tasks_per_hour] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
CONSTRAINT [UQ_raw_employee_shifts_record] UNIQUE NONCLUSTERED ([_snapshot_id],[_source_record_number])); END;
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.v_current_employee_shifts') IS NULL EXEC(N'CREATE VIEW [raw].[v_current_employee_shifts] AS
SELECT r.[_raw_row_id],r.[_snapshot_id],r.[_source_file_id],r.[_source_record_number],r.[_source_row_number],r.[_batch_id],r.[_row_sha256],r.[_loaded_at_utc],r.[shift_id],r.[employee_id],r.[hub_id],r.[role],r.[work_date],r.[shift_status],r.[planned_start_at],r.[planned_end_at],r.[actual_start_at],r.[actual_end_at],r.[standard_tasks_per_hour] FROM [raw].[employee_shifts] r
WHERE r._snapshot_id=TRY_CONVERT(UNIQUEIDENTIFIER,SESSION_CONTEXT(N''v31_raw_snapshot''))
AND EXISTS(SELECT 1 FROM audit.RawSnapshot s WHERE s.snapshot_id=r._snapshot_id AND s.status=''READY'');');
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.hub_daily_capacity') IS NULL BEGIN CREATE TABLE [raw].[hub_daily_capacity] ([_raw_row_id] BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT [PK_raw_hub_daily_capacity] PRIMARY KEY CLUSTERED,
[_snapshot_id] UNIQUEIDENTIFIER NOT NULL, [_source_file_id] BIGINT NOT NULL,
[_source_record_number] BIGINT NOT NULL, [_source_row_number] BIGINT NOT NULL,
[_batch_id] UNIQUEIDENTIFIER NOT NULL, [_row_sha256] BINARY(32) NOT NULL,
[_loaded_at_utc] DATETIME2(3) NOT NULL CONSTRAINT [DF_raw_hub_daily_capacity_loaded] DEFAULT SYSUTCDATETIME(),
[hub_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[work_date] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[max_sort_parcels] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
CONSTRAINT [UQ_raw_hub_daily_capacity_record] UNIQUE NONCLUSTERED ([_snapshot_id],[_source_record_number])); END;
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.v_current_hub_daily_capacity') IS NULL EXEC(N'CREATE VIEW [raw].[v_current_hub_daily_capacity] AS
SELECT r.[_raw_row_id],r.[_snapshot_id],r.[_source_file_id],r.[_source_record_number],r.[_source_row_number],r.[_batch_id],r.[_row_sha256],r.[_loaded_at_utc],r.[hub_id],r.[work_date],r.[max_sort_parcels] FROM [raw].[hub_daily_capacity] r
WHERE r._snapshot_id=TRY_CONVERT(UNIQUEIDENTIFIER,SESSION_CONTEXT(N''v31_raw_snapshot''))
AND EXISTS(SELECT 1 FROM audit.RawSnapshot s WHERE s.snapshot_id=r._snapshot_id AND s.status=''READY'');');
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.shipments') IS NULL BEGIN CREATE TABLE [raw].[shipments] ([_raw_row_id] BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT [PK_raw_shipments] PRIMARY KEY CLUSTERED,
[_snapshot_id] UNIQUEIDENTIFIER NOT NULL, [_source_file_id] BIGINT NOT NULL,
[_source_record_number] BIGINT NOT NULL, [_source_row_number] BIGINT NOT NULL,
[_batch_id] UNIQUEIDENTIFIER NOT NULL, [_row_sha256] BINARY(32) NOT NULL,
[_loaded_at_utc] DATETIME2(3) NOT NULL CONSTRAINT [DF_raw_shipments_loaded] DEFAULT SYSUTCDATETIME(),
[shipment_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[created_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[sender_area_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[receiver_area_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[sender_stop_code] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[receiver_stop_code] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[origin_hub_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[destination_hub_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[service_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[promised_delivery_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[weight_kg] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[shipping_fee_vnd] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[cod_amount_vnd] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
CONSTRAINT [UQ_raw_shipments_record] UNIQUE NONCLUSTERED ([_snapshot_id],[_source_record_number])); END;
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.v_current_shipments') IS NULL EXEC(N'CREATE VIEW [raw].[v_current_shipments] AS
SELECT r.[_raw_row_id],r.[_snapshot_id],r.[_source_file_id],r.[_source_record_number],r.[_source_row_number],r.[_batch_id],r.[_row_sha256],r.[_loaded_at_utc],r.[shipment_id],r.[created_at],r.[sender_area_id],r.[receiver_area_id],r.[sender_stop_code],r.[receiver_stop_code],r.[origin_hub_id],r.[destination_hub_id],r.[service_id],r.[promised_delivery_at],r.[weight_kg],r.[shipping_fee_vnd],r.[cod_amount_vnd] FROM [raw].[shipments] r
WHERE r._snapshot_id=TRY_CONVERT(UNIQUEIDENTIFIER,SESSION_CONTEXT(N''v31_raw_snapshot''))
AND EXISTS(SELECT 1 FROM audit.RawSnapshot s WHERE s.snapshot_id=r._snapshot_id AND s.status=''READY'');');
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.courier_trips') IS NULL BEGIN CREATE TABLE [raw].[courier_trips] ([_raw_row_id] BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT [PK_raw_courier_trips] PRIMARY KEY CLUSTERED,
[_snapshot_id] UNIQUEIDENTIFIER NOT NULL, [_source_file_id] BIGINT NOT NULL,
[_source_record_number] BIGINT NOT NULL, [_source_row_number] BIGINT NOT NULL,
[_batch_id] UNIQUEIDENTIFIER NOT NULL, [_row_sha256] BINARY(32) NOT NULL,
[_loaded_at_utc] DATETIME2(3) NOT NULL CONSTRAINT [DF_raw_courier_trips_loaded] DEFAULT SYSUTCDATETIME(),
[trip_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[trip_type] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[base_hub_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[employee_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[shift_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[area_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[destination_hub_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[parcel_limit] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[start_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[end_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
CONSTRAINT [UQ_raw_courier_trips_record] UNIQUE NONCLUSTERED ([_snapshot_id],[_source_record_number])); END;
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.v_current_courier_trips') IS NULL EXEC(N'CREATE VIEW [raw].[v_current_courier_trips] AS
SELECT r.[_raw_row_id],r.[_snapshot_id],r.[_source_file_id],r.[_source_record_number],r.[_source_row_number],r.[_batch_id],r.[_row_sha256],r.[_loaded_at_utc],r.[trip_id],r.[trip_type],r.[base_hub_id],r.[employee_id],r.[shift_id],r.[area_id],r.[destination_hub_id],r.[parcel_limit],r.[start_at],r.[end_at] FROM [raw].[courier_trips] r
WHERE r._snapshot_id=TRY_CONVERT(UNIQUEIDENTIFIER,SESSION_CONTEXT(N''v31_raw_snapshot''))
AND EXISTS(SELECT 1 FROM audit.RawSnapshot s WHERE s.snapshot_id=r._snapshot_id AND s.status=''READY'');');
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.trip_stops') IS NULL BEGIN CREATE TABLE [raw].[trip_stops] ([_raw_row_id] BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT [PK_raw_trip_stops] PRIMARY KEY CLUSTERED,
[_snapshot_id] UNIQUEIDENTIFIER NOT NULL, [_source_file_id] BIGINT NOT NULL,
[_source_record_number] BIGINT NOT NULL, [_source_row_number] BIGINT NOT NULL,
[_batch_id] UNIQUEIDENTIFIER NOT NULL, [_row_sha256] BINARY(32) NOT NULL,
[_loaded_at_utc] DATETIME2(3) NOT NULL CONSTRAINT [DF_raw_trip_stops_loaded] DEFAULT SYSUTCDATETIME(),
[stop_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[trip_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[stop_sequence] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[location_type] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[area_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[stop_code] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[hub_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[arrived_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[departed_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
CONSTRAINT [UQ_raw_trip_stops_record] UNIQUE NONCLUSTERED ([_snapshot_id],[_source_record_number])); END;
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.v_current_trip_stops') IS NULL EXEC(N'CREATE VIEW [raw].[v_current_trip_stops] AS
SELECT r.[_raw_row_id],r.[_snapshot_id],r.[_source_file_id],r.[_source_record_number],r.[_source_row_number],r.[_batch_id],r.[_row_sha256],r.[_loaded_at_utc],r.[stop_id],r.[trip_id],r.[stop_sequence],r.[location_type],r.[area_id],r.[stop_code],r.[hub_id],r.[arrived_at],r.[departed_at] FROM [raw].[trip_stops] r
WHERE r._snapshot_id=TRY_CONVERT(UNIQUEIDENTIFIER,SESSION_CONTEXT(N''v31_raw_snapshot''))
AND EXISTS(SELECT 1 FROM audit.RawSnapshot s WHERE s.snapshot_id=r._snapshot_id AND s.status=''READY'');');
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.pickup_tasks') IS NULL BEGIN CREATE TABLE [raw].[pickup_tasks] ([_raw_row_id] BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT [PK_raw_pickup_tasks] PRIMARY KEY CLUSTERED,
[_snapshot_id] UNIQUEIDENTIFIER NOT NULL, [_source_file_id] BIGINT NOT NULL,
[_source_record_number] BIGINT NOT NULL, [_source_row_number] BIGINT NOT NULL,
[_batch_id] UNIQUEIDENTIFIER NOT NULL, [_row_sha256] BINARY(32) NOT NULL,
[_loaded_at_utc] DATETIME2(3) NOT NULL CONSTRAINT [DF_raw_pickup_tasks_loaded] DEFAULT SYSUTCDATETIME(),
[pickup_task_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[shipment_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[hub_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[requested_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[trip_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[stop_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[service_start_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[picked_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[task_status] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
CONSTRAINT [UQ_raw_pickup_tasks_record] UNIQUE NONCLUSTERED ([_snapshot_id],[_source_record_number])); END;
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.v_current_pickup_tasks') IS NULL EXEC(N'CREATE VIEW [raw].[v_current_pickup_tasks] AS
SELECT r.[_raw_row_id],r.[_snapshot_id],r.[_source_file_id],r.[_source_record_number],r.[_source_row_number],r.[_batch_id],r.[_row_sha256],r.[_loaded_at_utc],r.[pickup_task_id],r.[shipment_id],r.[hub_id],r.[requested_at],r.[trip_id],r.[stop_id],r.[service_start_at],r.[picked_at],r.[task_status] FROM [raw].[pickup_tasks] r
WHERE r._snapshot_id=TRY_CONVERT(UNIQUEIDENTIFIER,SESSION_CONTEXT(N''v31_raw_snapshot''))
AND EXISTS(SELECT 1 FROM audit.RawSnapshot s WHERE s.snapshot_id=r._snapshot_id AND s.status=''READY'');');
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.hub_events') IS NULL BEGIN CREATE TABLE [raw].[hub_events] ([_raw_row_id] BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT [PK_raw_hub_events] PRIMARY KEY CLUSTERED,
[_snapshot_id] UNIQUEIDENTIFIER NOT NULL, [_source_file_id] BIGINT NOT NULL,
[_source_record_number] BIGINT NOT NULL, [_source_row_number] BIGINT NOT NULL,
[_batch_id] UNIQUEIDENTIFIER NOT NULL, [_row_sha256] BINARY(32) NOT NULL,
[_loaded_at_utc] DATETIME2(3) NOT NULL CONSTRAINT [DF_raw_hub_events_loaded] DEFAULT SYSUTCDATETIME(),
[event_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[shipment_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[visit_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[hub_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[event_type] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[event_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[visit_type] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[sort_task_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
CONSTRAINT [UQ_raw_hub_events_record] UNIQUE NONCLUSTERED ([_snapshot_id],[_source_record_number])); END;
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.v_current_hub_events') IS NULL EXEC(N'CREATE VIEW [raw].[v_current_hub_events] AS
SELECT r.[_raw_row_id],r.[_snapshot_id],r.[_source_file_id],r.[_source_record_number],r.[_source_row_number],r.[_batch_id],r.[_row_sha256],r.[_loaded_at_utc],r.[event_id],r.[shipment_id],r.[visit_id],r.[hub_id],r.[event_type],r.[event_at],r.[visit_type],r.[sort_task_id] FROM [raw].[hub_events] r
WHERE r._snapshot_id=TRY_CONVERT(UNIQUEIDENTIFIER,SESSION_CONTEXT(N''v31_raw_snapshot''))
AND EXISTS(SELECT 1 FROM audit.RawSnapshot s WHERE s.snapshot_id=r._snapshot_id AND s.status=''READY'');');
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.sort_tasks') IS NULL BEGIN CREATE TABLE [raw].[sort_tasks] ([_raw_row_id] BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT [PK_raw_sort_tasks] PRIMARY KEY CLUSTERED,
[_snapshot_id] UNIQUEIDENTIFIER NOT NULL, [_source_file_id] BIGINT NOT NULL,
[_source_record_number] BIGINT NOT NULL, [_source_row_number] BIGINT NOT NULL,
[_batch_id] UNIQUEIDENTIFIER NOT NULL, [_row_sha256] BINARY(32) NOT NULL,
[_loaded_at_utc] DATETIME2(3) NOT NULL CONSTRAINT [DF_raw_sort_tasks_loaded] DEFAULT SYSUTCDATETIME(),
[sort_task_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[shipment_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[visit_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[hub_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[requested_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[employee_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[shift_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[start_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[end_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[task_status] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
CONSTRAINT [UQ_raw_sort_tasks_record] UNIQUE NONCLUSTERED ([_snapshot_id],[_source_record_number])); END;
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.v_current_sort_tasks') IS NULL EXEC(N'CREATE VIEW [raw].[v_current_sort_tasks] AS
SELECT r.[_raw_row_id],r.[_snapshot_id],r.[_source_file_id],r.[_source_record_number],r.[_source_row_number],r.[_batch_id],r.[_row_sha256],r.[_loaded_at_utc],r.[sort_task_id],r.[shipment_id],r.[visit_id],r.[hub_id],r.[requested_at],r.[employee_id],r.[shift_id],r.[start_at],r.[end_at],r.[task_status] FROM [raw].[sort_tasks] r
WHERE r._snapshot_id=TRY_CONVERT(UNIQUEIDENTIFIER,SESSION_CONTEXT(N''v31_raw_snapshot''))
AND EXISTS(SELECT 1 FROM audit.RawSnapshot s WHERE s.snapshot_id=r._snapshot_id AND s.status=''READY'');');
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.transfer_tasks') IS NULL BEGIN CREATE TABLE [raw].[transfer_tasks] ([_raw_row_id] BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT [PK_raw_transfer_tasks] PRIMARY KEY CLUSTERED,
[_snapshot_id] UNIQUEIDENTIFIER NOT NULL, [_source_file_id] BIGINT NOT NULL,
[_source_record_number] BIGINT NOT NULL, [_source_row_number] BIGINT NOT NULL,
[_batch_id] UNIQUEIDENTIFIER NOT NULL, [_row_sha256] BINARY(32) NOT NULL,
[_loaded_at_utc] DATETIME2(3) NOT NULL CONSTRAINT [DF_raw_transfer_tasks_loaded] DEFAULT SYSUTCDATETIME(),
[transfer_task_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[shipment_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[from_visit_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[to_visit_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[from_hub_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[to_hub_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[direction] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[requested_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[ready_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[trip_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[stop_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[departed_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[arrived_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[task_status] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
CONSTRAINT [UQ_raw_transfer_tasks_record] UNIQUE NONCLUSTERED ([_snapshot_id],[_source_record_number])); END;
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.v_current_transfer_tasks') IS NULL EXEC(N'CREATE VIEW [raw].[v_current_transfer_tasks] AS
SELECT r.[_raw_row_id],r.[_snapshot_id],r.[_source_file_id],r.[_source_record_number],r.[_source_row_number],r.[_batch_id],r.[_row_sha256],r.[_loaded_at_utc],r.[transfer_task_id],r.[shipment_id],r.[from_visit_id],r.[to_visit_id],r.[from_hub_id],r.[to_hub_id],r.[direction],r.[requested_at],r.[ready_at],r.[trip_id],r.[stop_id],r.[departed_at],r.[arrived_at],r.[task_status] FROM [raw].[transfer_tasks] r
WHERE r._snapshot_id=TRY_CONVERT(UNIQUEIDENTIFIER,SESSION_CONTEXT(N''v31_raw_snapshot''))
AND EXISTS(SELECT 1 FROM audit.RawSnapshot s WHERE s.snapshot_id=r._snapshot_id AND s.status=''READY'');');
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.delivery_tasks') IS NULL BEGIN CREATE TABLE [raw].[delivery_tasks] ([_raw_row_id] BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT [PK_raw_delivery_tasks] PRIMARY KEY CLUSTERED,
[_snapshot_id] UNIQUEIDENTIFIER NOT NULL, [_source_file_id] BIGINT NOT NULL,
[_source_record_number] BIGINT NOT NULL, [_source_row_number] BIGINT NOT NULL,
[_batch_id] UNIQUEIDENTIFIER NOT NULL, [_row_sha256] BINARY(32) NOT NULL,
[_loaded_at_utc] DATETIME2(3) NOT NULL CONSTRAINT [DF_raw_delivery_tasks_loaded] DEFAULT SYSUTCDATETIME(),
[delivery_task_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[shipment_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[visit_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[hub_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[attempt_no] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[requested_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[ready_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[trip_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[stop_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[service_start_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[outcome_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[task_status] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[outcome] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[failure_reason] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[cod_collected_vnd] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
CONSTRAINT [UQ_raw_delivery_tasks_record] UNIQUE NONCLUSTERED ([_snapshot_id],[_source_record_number])); END;
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.v_current_delivery_tasks') IS NULL EXEC(N'CREATE VIEW [raw].[v_current_delivery_tasks] AS
SELECT r.[_raw_row_id],r.[_snapshot_id],r.[_source_file_id],r.[_source_record_number],r.[_source_row_number],r.[_batch_id],r.[_row_sha256],r.[_loaded_at_utc],r.[delivery_task_id],r.[shipment_id],r.[visit_id],r.[hub_id],r.[attempt_no],r.[requested_at],r.[ready_at],r.[trip_id],r.[stop_id],r.[service_start_at],r.[outcome_at],r.[task_status],r.[outcome],r.[failure_reason],r.[cod_collected_vnd] FROM [raw].[delivery_tasks] r
WHERE r._snapshot_id=TRY_CONVERT(UNIQUEIDENTIFIER,SESSION_CONTEXT(N''v31_raw_snapshot''))
AND EXISTS(SELECT 1 FROM audit.RawSnapshot s WHERE s.snapshot_id=r._snapshot_id AND s.status=''READY'');');
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.return_tasks') IS NULL BEGIN CREATE TABLE [raw].[return_tasks] ([_raw_row_id] BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT [PK_raw_return_tasks] PRIMARY KEY CLUSTERED,
[_snapshot_id] UNIQUEIDENTIFIER NOT NULL, [_source_file_id] BIGINT NOT NULL,
[_source_record_number] BIGINT NOT NULL, [_source_row_number] BIGINT NOT NULL,
[_batch_id] UNIQUEIDENTIFIER NOT NULL, [_row_sha256] BINARY(32) NOT NULL,
[_loaded_at_utc] DATETIME2(3) NOT NULL CONSTRAINT [DF_raw_return_tasks_loaded] DEFAULT SYSUTCDATETIME(),
[return_task_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[shipment_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[visit_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[hub_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[requested_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[ready_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[trip_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[stop_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[service_start_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[returned_at] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[task_status] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
[return_reason] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
CONSTRAINT [UQ_raw_return_tasks_record] UNIQUE NONCLUSTERED ([_snapshot_id],[_source_record_number])); END;
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'raw.v_current_return_tasks') IS NULL EXEC(N'CREATE VIEW [raw].[v_current_return_tasks] AS
SELECT r.[_raw_row_id],r.[_snapshot_id],r.[_source_file_id],r.[_source_record_number],r.[_source_row_number],r.[_batch_id],r.[_row_sha256],r.[_loaded_at_utc],r.[return_task_id],r.[shipment_id],r.[visit_id],r.[hub_id],r.[requested_at],r.[ready_at],r.[trip_id],r.[stop_id],r.[service_start_at],r.[returned_at],r.[task_status],r.[return_reason] FROM [raw].[return_tasks] r
WHERE r._snapshot_id=TRY_CONVERT(UNIQUEIDENTIFIER,SESSION_CONTEXT(N''v31_raw_snapshot''))
AND EXISTS(SELECT 1 FROM audit.RawSnapshot s WHERE s.snapshot_id=r._snapshot_id AND s.status=''READY'');');
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF OBJECT_ID(N'audit.OpenRawSnapshot') IS NULL EXEC(N'CREATE PROCEDURE [audit].[OpenRawSnapshot] @dataset_key NVARCHAR(128)=N''ExpressCourierDW_v3_1_dirty_source''
AS BEGIN
 SET NOCOUNT ON;
 DECLARE @snapshot UNIQUEIDENTIFIER=TRY_CONVERT(UNIQUEIDENTIFIER,SESSION_CONTEXT(N''v31_raw_snapshot''));
 IF @snapshot IS NOT NULL BEGIN
  IF NOT EXISTS(SELECT 1 FROM audit.RawSnapshot WHERE snapshot_id=@snapshot AND dataset_key=@dataset_key AND status=''READY'')
   THROW 51041,N''READER_SESSION_ALREADY_PINNED_TO_ANOTHER_DATASET'',1;
  SELECT @snapshot snapshot_id; RETURN;
 END;
 SELECT @snapshot=a.snapshot_id FROM audit.RawActiveSnapshot a JOIN audit.RawSnapshot s ON s.snapshot_id=a.snapshot_id
 WHERE a.dataset_key=@dataset_key AND s.dataset_key=@dataset_key AND s.status=''READY'' AND s.verified_files=16;
 IF @snapshot IS NULL THROW 51042,N''NO_COMPLETE_ACTIVE_RAW_SNAPSHOT'',1;
 EXEC sys.sp_set_session_context @key=N''v31_raw_snapshot'',@value=@snapshot,@read_only=1;
 SELECT @snapshot snapshot_id;
END;');
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
IF DATABASE_PRINCIPAL_ID(N'v31_raw_reader') IS NULL CREATE ROLE [v31_raw_reader] AUTHORIZATION [dbo];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
GRANT EXECUTE ON OBJECT::audit.OpenRawSnapshot TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
DENY SELECT,INSERT,UPDATE,DELETE ON OBJECT::raw.[cities] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
GRANT SELECT ON OBJECT::raw.[v_current_cities] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
DENY SELECT,INSERT,UPDATE,DELETE ON OBJECT::raw.[hubs] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
GRANT SELECT ON OBJECT::raw.[v_current_hubs] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
DENY SELECT,INSERT,UPDATE,DELETE ON OBJECT::raw.[areas] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
GRANT SELECT ON OBJECT::raw.[v_current_areas] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
DENY SELECT,INSERT,UPDATE,DELETE ON OBJECT::raw.[services] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
GRANT SELECT ON OBJECT::raw.[v_current_services] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
DENY SELECT,INSERT,UPDATE,DELETE ON OBJECT::raw.[employees] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
GRANT SELECT ON OBJECT::raw.[v_current_employees] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
DENY SELECT,INSERT,UPDATE,DELETE ON OBJECT::raw.[employee_shifts] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
GRANT SELECT ON OBJECT::raw.[v_current_employee_shifts] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
DENY SELECT,INSERT,UPDATE,DELETE ON OBJECT::raw.[hub_daily_capacity] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
GRANT SELECT ON OBJECT::raw.[v_current_hub_daily_capacity] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
DENY SELECT,INSERT,UPDATE,DELETE ON OBJECT::raw.[shipments] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
GRANT SELECT ON OBJECT::raw.[v_current_shipments] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
DENY SELECT,INSERT,UPDATE,DELETE ON OBJECT::raw.[courier_trips] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
GRANT SELECT ON OBJECT::raw.[v_current_courier_trips] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
DENY SELECT,INSERT,UPDATE,DELETE ON OBJECT::raw.[trip_stops] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
GRANT SELECT ON OBJECT::raw.[v_current_trip_stops] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
DENY SELECT,INSERT,UPDATE,DELETE ON OBJECT::raw.[pickup_tasks] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
GRANT SELECT ON OBJECT::raw.[v_current_pickup_tasks] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
DENY SELECT,INSERT,UPDATE,DELETE ON OBJECT::raw.[hub_events] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
GRANT SELECT ON OBJECT::raw.[v_current_hub_events] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
DENY SELECT,INSERT,UPDATE,DELETE ON OBJECT::raw.[sort_tasks] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
GRANT SELECT ON OBJECT::raw.[v_current_sort_tasks] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
DENY SELECT,INSERT,UPDATE,DELETE ON OBJECT::raw.[transfer_tasks] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
GRANT SELECT ON OBJECT::raw.[v_current_transfer_tasks] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
DENY SELECT,INSERT,UPDATE,DELETE ON OBJECT::raw.[delivery_tasks] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
GRANT SELECT ON OBJECT::raw.[v_current_delivery_tasks] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
DENY SELECT,INSERT,UPDATE,DELETE ON OBJECT::raw.[return_tasks] TO [v31_raw_reader];
GO

IF CONVERT(NVARCHAR(128),SERVERPROPERTY('ServerName')) <> N'LAPTOP-FEPL79DG\SQLEXPRESS' OR DB_NAME() <> N'ExpressCourierDW_V3_1' THROW 51031,N'V31_WRITE_GUARD_REFUSED',1;
GRANT SELECT ON OBJECT::raw.[v_current_return_tasks] TO [v31_raw_reader];
