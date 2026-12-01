-- Execute only through run_dimensions.py in a guarded transaction.
IF OBJECT_ID(N'dw.dim_date',N'U') IS NULL
BEGIN
 CREATE TABLE dw.dim_date (
  [date_key] INT NOT NULL,
  [full_date] DATE NULL,
  [day] INT NULL,
  [month] INT NULL,
  [quarter] INT NULL,
  [calendar_year] INT NULL,
  [iso_year] INT NULL,
  [iso_week] INT NULL,
  [week_start] DATE NULL,
  [is_full_observed_week] INT NOT NULL,
  [is_observed_day] INT NOT NULL,
  CONSTRAINT PK_dim_date PRIMARY KEY ([date_key]),
  CONSTRAINT CK_dim_date_key CHECK ([date_key]>0 OR [date_key] IN (-1,-2)),
  CONSTRAINT CK_dim_date_calendar CHECK ((date_key IN (-1,-2) AND [full_date] IS NULL AND [day] IS NULL AND [month] IS NULL AND [quarter] IS NULL AND [calendar_year] IS NULL AND [iso_year] IS NULL AND [iso_week] IS NULL AND [week_start] IS NULL AND is_full_observed_week=0 AND is_observed_day=0) OR (date_key>0 AND [full_date] IS NOT NULL AND [day] IS NOT NULL AND [month] IS NOT NULL AND [quarter] IS NOT NULL AND [calendar_year] IS NOT NULL AND [iso_year] IS NOT NULL AND [iso_week] IS NOT NULL AND [week_start] IS NOT NULL AND [is_full_observed_week] IS NOT NULL AND [is_observed_day] IS NOT NULL AND date_key=CONVERT(int,CONVERT(char(8),full_date,112)) AND is_observed_day IN (0,1) AND is_full_observed_week IN (0,1)))
 );
 CREATE UNIQUE INDEX UX_dim_date_full_date ON dw.dim_date(full_date) WHERE full_date IS NOT NULL;
END;

IF OBJECT_ID(N'dw.dim_hub',N'U') IS NULL
BEGIN
 CREATE TABLE dw.dim_hub (
  [hub_key] INT IDENTITY(1,1) NOT NULL,
  [hub_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
  [hub_name] NVARCHAR(256) COLLATE Latin1_General_100_BIN2 NULL,
  [city_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NULL,
  [city_name] NVARCHAR(256) COLLATE Latin1_General_100_BIN2 NULL,
  CONSTRAINT PK_dim_hub PRIMARY KEY ([hub_key]),
  CONSTRAINT CK_dim_hub_key CHECK ([hub_key]>0 OR [hub_key] IN (-1,-2)),
  CONSTRAINT UQ_dim_hub_business UNIQUE ([hub_id])
 );
END;

IF OBJECT_ID(N'dw.dim_area',N'U') IS NULL
BEGIN
 CREATE TABLE dw.dim_area (
  [area_key] INT IDENTITY(1,1) NOT NULL,
  [area_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
  [area_name] NVARCHAR(256) COLLATE Latin1_General_100_BIN2 NULL,
  [city_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NULL,
  [city_name] NVARCHAR(256) COLLATE Latin1_General_100_BIN2 NULL,
  [assigned_hub_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NULL,
  [assigned_hub_name] NVARCHAR(256) COLLATE Latin1_General_100_BIN2 NULL,
  CONSTRAINT PK_dim_area PRIMARY KEY ([area_key]),
  CONSTRAINT CK_dim_area_key CHECK ([area_key]>0 OR [area_key] IN (-1,-2)),
  CONSTRAINT UQ_dim_area_business UNIQUE ([area_id])
 );
END;

IF OBJECT_ID(N'dw.dim_service',N'U') IS NULL
BEGIN
 CREATE TABLE dw.dim_service (
  [service_key] INT IDENTITY(1,1) NOT NULL,
  [service_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
  [service_name] NVARCHAR(256) COLLATE Latin1_General_100_BIN2 NULL,
  [sla_hours] INT NULL,
  [pickup_target_hours] INT NULL,
  CONSTRAINT PK_dim_service PRIMARY KEY ([service_key]),
  CONSTRAINT CK_dim_service_key CHECK ([service_key]>0 OR [service_key] IN (-1,-2)),
  CONSTRAINT UQ_dim_service_business UNIQUE ([service_id])
 );
END;

IF OBJECT_ID(N'dw.dim_employee',N'U') IS NULL
BEGIN
 CREATE TABLE dw.dim_employee (
  [employee_key] INT IDENTITY(1,1) NOT NULL,
  [employee_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
  [contract_type] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NULL,
  [hire_date] DATE NULL,
  [home_hub_id] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NULL,
  [declared_role] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NULL,
  CONSTRAINT PK_dim_employee PRIMARY KEY ([employee_key]),
  CONSTRAINT CK_dim_employee_key CHECK ([employee_key]>0 OR [employee_key] IN (-1,-2)),
  CONSTRAINT UQ_dim_employee_business UNIQUE ([employee_id])
 );
END;

IF OBJECT_ID(N'dw.dim_role',N'U') IS NULL
BEGIN
 CREATE TABLE dw.dim_role (
  [role_key] INT IDENTITY(1,1) NOT NULL,
  [role_code] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
  CONSTRAINT PK_dim_role PRIMARY KEY ([role_key]),
  CONSTRAINT CK_dim_role_key CHECK ([role_key]>0 OR [role_key] IN (-1,-2)),
  CONSTRAINT UQ_dim_role_business UNIQUE ([role_code])
 );
END;

IF OBJECT_ID(N'dw.dim_task_type',N'U') IS NULL
BEGIN
 CREATE TABLE dw.dim_task_type (
  [task_type_key] INT IDENTITY(1,1) NOT NULL,
  [task_type_code] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
  CONSTRAINT PK_dim_task_type PRIMARY KEY ([task_type_key]),
  CONSTRAINT CK_dim_task_type_key CHECK ([task_type_key]>0 OR [task_type_key] IN (-1,-2)),
  CONSTRAINT UQ_dim_task_type_business UNIQUE ([task_type_code])
 );
END;

IF OBJECT_ID(N'dw.dim_shipment_status',N'U') IS NULL
BEGIN
 CREATE TABLE dw.dim_shipment_status (
  [shipment_status_key] INT IDENTITY(1,1) NOT NULL,
  [status_code] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
  CONSTRAINT PK_dim_shipment_status PRIMARY KEY ([shipment_status_key]),
  CONSTRAINT CK_dim_shipment_status_key CHECK ([shipment_status_key]>0 OR [shipment_status_key] IN (-1,-2)),
  CONSTRAINT UQ_dim_shipment_status_business UNIQUE ([status_code])
 );
END;

IF OBJECT_ID(N'dw.dim_trip_type',N'U') IS NULL
BEGIN
 CREATE TABLE dw.dim_trip_type (
  [trip_type_key] INT IDENTITY(1,1) NOT NULL,
  [trip_type_code] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
  CONSTRAINT PK_dim_trip_type PRIMARY KEY ([trip_type_key]),
  CONSTRAINT CK_dim_trip_type_key CHECK ([trip_type_key]>0 OR [trip_type_key] IN (-1,-2)),
  CONSTRAINT UQ_dim_trip_type_business UNIQUE ([trip_type_code])
 );
END;

IF OBJECT_ID(N'dw.dim_shift_status',N'U') IS NULL
BEGIN
 CREATE TABLE dw.dim_shift_status (
  [shift_status_key] INT IDENTITY(1,1) NOT NULL,
  [shift_status_code] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
  CONSTRAINT PK_dim_shift_status PRIMARY KEY ([shift_status_key]),
  CONSTRAINT CK_dim_shift_status_key CHECK ([shift_status_key]>0 OR [shift_status_key] IN (-1,-2)),
  CONSTRAINT UQ_dim_shift_status_business UNIQUE ([shift_status_code])
 );
END;

IF OBJECT_ID(N'dw.dim_visit_type',N'U') IS NULL
BEGIN
 CREATE TABLE dw.dim_visit_type (
  [visit_type_key] INT IDENTITY(1,1) NOT NULL,
  [visit_type_code] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
  [requires_sorting] INT NULL,
  CONSTRAINT PK_dim_visit_type PRIMARY KEY ([visit_type_key]),
  CONSTRAINT CK_dim_visit_type_key CHECK ([visit_type_key]>0 OR [visit_type_key] IN (-1,-2)),
  CONSTRAINT UQ_dim_visit_type_business UNIQUE ([visit_type_code]),
  CONSTRAINT CK_dim_visit_type_sort CHECK (([visit_type_key]<0 AND requires_sorting IS NULL) OR ([visit_type_key]>0 AND requires_sorting IS NOT NULL AND requires_sorting IN (0,1)))
 );
END;

IF OBJECT_ID(N'dw.dim_task_state',N'U') IS NULL
BEGIN
 CREATE TABLE dw.dim_task_state (
  [task_state_key] INT IDENTITY(1,1) NOT NULL,
  [task_status] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
  [delivery_outcome] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
  [failure_reason] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
  [return_reason] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
  [transfer_direction] NVARCHAR(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
  CONSTRAINT PK_dim_task_state PRIMARY KEY ([task_state_key]),
  CONSTRAINT CK_dim_task_state_key CHECK ([task_state_key]>0 OR [task_state_key] IN (-1,-2)),
  CONSTRAINT UQ_dim_task_state_business UNIQUE ([task_status],[delivery_outcome],[failure_reason],[return_reason],[transfer_direction])
 );
END;
