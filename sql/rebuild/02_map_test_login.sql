-- DBA ONLY. Run manually in SSMS SQLCMD mode AFTER 01 and creating a NEW
-- dedicated SQL login or Windows login through SSMS Security > Logins.
-- Enter any SQL-login password in the SSMS dialog, never in source/SQLCMD args.
-- Do not enable mixed-mode authentication or restart the service for this task.
:On Error exit
:setvar ExpectedServer "LAPTOP-FEPL79DG\SQLEXPRESS"
:setvar TestLogin "ecdw_v31_test"
USE [master];
IF @@TRANCOUNT <> 0 OR (@@OPTIONS & 2) <> 0
    THROW 51121,N'Run in a fresh session without an explicit or implicit transaction',1;
IF CONVERT(nvarchar(128),SERVERPROPERTY('ServerName')) <> N'$(ExpectedServer)'
    THROW 51110,N'Unexpected server',1;
IF ISNULL(IS_SRVROLEMEMBER('sysadmin'),0) <> 1
    THROW 51111,N'DBA session required',1;
IF ISNULL((SELECT CONVERT(int,value_in_use) FROM sys.configurations WHERE name='cross db ownership chaining'),1) <> 0
    THROW 51119,N'Instance-wide ownership chaining enabled or unverified; stop without changing shared settings',1;
IF DB_ID(N'ExpressCourierDW_V3_1_TEST') IS NULL
    THROW 51112,N'Test database must exist first',1;
IF SUSER_ID(N'$(TestLogin)') IS NULL
    THROW 51113,N'Create a dedicated login first; do not reuse your admin account',1;
IF EXISTS (SELECT 1 FROM sys.server_role_members WHERE member_principal_id=SUSER_ID(N'$(TestLogin)'))
    THROW 51114,N'Test login must not belong to server roles',1;
IF EXISTS (SELECT 1 FROM sys.server_permissions WHERE grantee_principal_id=SUSER_ID(N'$(TestLogin)')
           AND state IN ('G','W') AND permission_name <> N'CONNECT SQL')
    THROW 51115,N'Test login has server permissions; use a fresh login',1;
-- Refuse a reused production identity BEFORE changing even metadata permission.
DECLARE @CoreAccess int,@DemoAccess int,@ProductionAccess int,@AdminRole int;
EXECUTE AS LOGIN = '$(TestLogin)';
SELECT @CoreAccess=HAS_DBACCESS(N'ExpressCourierDW'),
       @DemoAccess=HAS_DBACCESS(N'ExpressCourierDW_Demo'),
       @ProductionAccess=HAS_DBACCESS(N'ExpressCourierDW_V3_1'),
       @AdminRole=IS_SRVROLEMEMBER('sysadmin');
REVERT;
IF ISNULL(@CoreAccess,1)<>0 OR ISNULL(@DemoAccess,1)<>0
   OR ISNULL(@ProductionAccess,1)<>0 OR ISNULL(@AdminRole,1)<>0
    THROW 51120,N'Login already reaches a protected database or is admin; no permission changes allowed',1;
USE [ExpressCourierDW_V3_1_TEST];
IF DB_NAME() <> N'ExpressCourierDW_V3_1_TEST'
    THROW 51116,N'Wrong database context',1;
IF ISNULL(CONVERT(nvarchar(128),(SELECT value FROM sys.extended_properties WHERE class=0 AND name=N'ExpressCourierDW.IsolatedRebuild')),N'') <> N'v3.1:TEST_ONLY'
    THROW 51117,N'Test isolation marker missing',1;
IF USER_ID(N'$(TestLogin)') IS NOT NULL
    THROW 51118,N'User already exists; inspect instead of overwriting permissions',1;
-- Single outer batch: disabled SQLCMD mode fails compilation before any grant.
-- Metadata visibility only; no user/permission is created in production DBs.
DENY VIEW ANY DATABASE TO [$(TestLogin)];
CREATE USER [$(TestLogin)] FOR LOGIN [$(TestLogin)];
ALTER ROLE [db_owner] ADD MEMBER [$(TestLogin)];
-- Test login is db_owner in TEST only; no server role and no production mapping.
-- Verify effective rights as that login, not merely grants observed by a DBA.
EXECUTE AS LOGIN = '$(TestLogin)';
SELECT DB_NAME() AS database_name, ORIGINAL_LOGIN() AS provisioning_session,
       SUSER_SNAME() AS test_login, IS_SRVROLEMEMBER('sysadmin') AS must_be_zero,
       HAS_DBACCESS('ExpressCourierDW') AS core_must_be_zero,
       HAS_DBACCESS('ExpressCourierDW_Demo') AS demo_must_be_zero,
       HAS_DBACCESS('ExpressCourierDW_V3_1') AS production_must_be_zero;
REVERT;
-- Independently reconnect with the test login and run pipeline/rebuild_profile.py
-- --probe. Stop if any protected DB is accessible. Do not fix this by changing
-- permissions in production; replace the test identity or use another instance.
