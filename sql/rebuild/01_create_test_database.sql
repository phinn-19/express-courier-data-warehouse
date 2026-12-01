-- DBA ONLY. Review and run manually in SSMS SQLCMD mode. NOT executed by pipeline.
-- Defaults match the environment supplied by the project owner. Change both
-- ExpectedServer here and the central JSON profile when moving to another host.
:On Error exit
:setvar ExpectedServer "LAPTOP-FEPL79DG\SQLEXPRESS"
USE [master];
IF @@TRANCOUNT <> 0 OR (@@OPTIONS & 2) <> 0
    THROW 51106,N'Run in a fresh session without an explicit or implicit transaction',1;
IF CONVERT(nvarchar(128),SERVERPROPERTY('ServerName')) <> N'$(ExpectedServer)'
    THROW 51100,N'Unexpected server; no provisioning allowed',1;
IF ISNULL(IS_SRVROLEMEMBER('sysadmin'),0) <> 1
    THROW 51101,N'DBA sysadmin session required for manual provisioning',1;
IF ISNULL(TRY_CONVERT(int,SERVERPROPERTY('ProductMajorVersion')),0) < 16
    THROW 51105,N'SQL Server 2022 or later required for compatibility 160',1;
IF ISNULL((SELECT CONVERT(int,value_in_use) FROM sys.configurations WHERE name='cross db ownership chaining'),1) <> 0
    THROW 51104,N'Instance-wide ownership chaining enabled or unverified; use an isolated instance. Do not change shared server settings here.',1;
IF DB_ID(N'ExpressCourierDW_V3_1_TEST') IS NOT NULL
    THROW 51102,N'Test database already exists. Inspect it; never drop or recreate automatically.',1;
-- New name only, default SQL Server data/log locations: no hardcoded drive.
-- A single outer batch also fails to compile before any DDL if SQLCMD mode is
-- accidentally disabled. CREATE DATABASE runs in its own dynamic inner batch.
EXEC(N'CREATE DATABASE [ExpressCourierDW_V3_1_TEST];');
EXEC(N'ALTER DATABASE [ExpressCourierDW_V3_1_TEST] SET RECOVERY SIMPLE;');
EXEC(N'ALTER DATABASE [ExpressCourierDW_V3_1_TEST] SET COMPATIBILITY_LEVEL = 160;');
EXEC(N'ALTER DATABASE [ExpressCourierDW_V3_1_TEST] SET TRUSTWORTHY OFF;');
EXEC(N'ALTER DATABASE [ExpressCourierDW_V3_1_TEST] SET DB_CHAINING OFF;');
EXEC(N'USE [ExpressCourierDW_V3_1_TEST];
IF DB_NAME() <> N''ExpressCourierDW_V3_1_TEST''
    THROW 51103,N''Wrong test database context'',1;
EXEC sys.sp_addextendedproperty @name=N''ExpressCourierDW.IsolatedRebuild'',@value=N''v3.1:TEST_ONLY'';');
-- No application tables, schema, source data, ETL, indexes or production changes.
SELECT name AS created_test_database,state_desc FROM sys.databases WHERE name=N'ExpressCourierDW_V3_1_TEST';
