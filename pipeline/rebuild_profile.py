"""Central configuration and SELECT-only isolation assessment. No writer adapter.

The accepted ETL/dbt/SQL guards are intentionally unchanged. Passing this
assessment does not authorize, enable or claim a working rebuild pipeline.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil

ROOT=Path(__file__).resolve().parents[1]
TEST_DATABASE='ExpressCourierDW_V3_1_TEST'
PROTECTED=('ExpressCourierDW','ExpressCourierDW_Demo','ExpressCourierDW_V3_1')
SERVER_ROLES=('sysadmin','serveradmin','securityadmin','processadmin','setupadmin','bulkadmin','diskadmin','dbcreator')
DANGEROUS_PERMISSIONS=('CONTROL SERVER','ALTER ANY DATABASE','CREATE ANY DATABASE','ALTER ANY LOGIN','IMPERSONATE ANY LOGIN','CONNECT ANY DATABASE')
KEYS={'version','server','expected_server_identity','database','authentication','login','password_env','driver','encrypt','trust_server_certificate','archive','capacity_path','min_free_gib','stop_data_used_mib','marker_name','marker_value'}

class IsolationRefused(RuntimeError):pass

def require(ok,reason):
    if not ok:raise IsolationRefused(reason)

def option(value):
    require(isinstance(value,str) and value==value.strip() and 0<len(value)<=128,'INVALID_CONNECTION_IDENTIFIER')
    require(not any(c in value for c in ';{}\r\n\x00'),'CONNECTION_OPTION_INJECTION_REFUSED')
    return '{'+value+'}'

def load_profile(path):
    x=json.loads(Path(path).read_text(encoding='utf-8-sig'))
    require(set(x)==KEYS,'UNKNOWN_OR_MISSING_CONFIGURATION_KEYS')
    require(x['version']==1,'PROFILE_VERSION_REFUSED')
    for key in ('server','expected_server_identity','database','login','driver'):option(x[key])
    require(x['server'].casefold()==x['expected_server_identity'].casefold(),'SERVER_ALIAS_REFUSED')
    # Immutable allowlist. Configuration cannot redefine production as a test DB.
    require(x['database']==TEST_DATABASE,'ONLY_EXPLICIT_TEST_DATABASE_ALLOWED')
    require(x['authentication'] in ('sql_password_env','windows'),'AUTHENTICATION_REFUSED')
    require(re.fullmatch(r'[A-Z][A-Z0-9_]{2,80}',x['password_env']) is not None,'PASSWORD_ENV_NAME_REFUSED')
    require(x['driver']=='ODBC Driver 18 for SQL Server' and x['encrypt'] is True,'ENCRYPTED_ODBC18_REQUIRED')
    require(type(x['trust_server_certificate']) is bool,'CERTIFICATE_OPTION_REFUSED')
    require(x['marker_name']=='ExpressCourierDW.IsolatedRebuild' and x['marker_value']=='v3.1:TEST_ONLY','TEST_MARKER_REFUSED')
    require(type(x['min_free_gib']) in (int,float) and x['min_free_gib']>=10,'CAPACITY_RESERVE_REFUSED')
    require(type(x['stop_data_used_mib']) is int and 0<x['stop_data_used_mib']<=9216,'CAPACITY_LIMIT_REFUSED')
    for key in ('archive','capacity_path'):
        p=Path(x[key]);x[key]=str((ROOT/p).resolve() if not p.is_absolute() else p.resolve())
    require(Path(x['archive']).is_file() and Path(x['capacity_path']).is_dir(),'INPUT_PATH_MISSING')
    return x

def connection_string(x):
    cs='DRIVER='+option(x['driver'])+';SERVER='+option(x['server'])+';DATABASE='+option(x['database'])+';Encrypt=yes;TrustServerCertificate='+('yes' if x['trust_server_certificate'] else 'no')+';APP=ExpressCourierIsolatedPreflight;'
    if x['authentication']=='windows':return cs+'Trusted_Connection=yes;'
    password=os.environ.get(x['password_env'])
    require(bool(password),'TEST_PASSWORD_ENV_MISSING')
    # ODBC braces escape closing braces without interpolation into SQL or a shell.
    escaped='{'+password.replace('}','}}')+'}'
    return cs+'UID='+option(x['login'])+';PWD='+escaped+';'

def inspect_connection(c,x):
    """Every statement below is SELECT. No USE, EXEC, lock, DDL or DML."""
    cur=c.cursor()
    actual=cur.execute("SELECT CONVERT(nvarchar(128),SERVERPROPERTY('ServerName')),DB_NAME(),ORIGINAL_LOGIN(),DB_ID()").fetchone()
    require(str(actual[0]).casefold()==x['expected_server_identity'].casefold(),'ACTUAL_SERVER_MISMATCH')
    require(actual[1]==TEST_DATABASE==x['database'],'ACTUAL_DATABASE_MISMATCH')
    require(str(actual[2]).casefold()==x['login'].casefold(),'ACTUAL_LOGIN_MISMATCH')
    for role in SERVER_ROLES:
        require(cur.execute('SELECT IS_SRVROLEMEMBER(?)',role).fetchval()==0,'SERVER_ROLE_REFUSED:'+role)
    for permission in DANGEROUS_PERMISSIONS:
        require(cur.execute("SELECT HAS_PERMS_BY_NAME(NULL,'SERVER',?)",permission).fetchval()==0,'SERVER_PERMISSION_REFUSED:'+permission)
    # Include grants inherited through the login token, including specific-login
    # IMPERSONATE grants that a global permission check alone would miss.
    grants=cur.execute("""SELECT COUNT_BIG(*) FROM sys.server_permissions p
WHERE p.grantee_principal_id IN (SELECT principal_id FROM sys.login_token)
AND p.state IN ('G','W')
AND NOT (p.class=100 AND p.permission_name IN ('CONNECT SQL','VIEW ANY DATABASE'))
AND NOT (p.class=105 AND p.permission_name='CONNECT')""").fetchval()
    require(grants==0,'UNEXPECTED_SERVER_TOKEN_GRANT_REFUSED')
    require(cur.execute("SELECT CONVERT(int,value_in_use) FROM sys.configurations WHERE name='cross db ownership chaining'").fetchval()==0,'INSTANCE_CROSS_DATABASE_CHAINING_REFUSED')
    for db in PROTECTED:
        require(cur.execute('SELECT HAS_DBACCESS(?)',db).fetchval()==0,'PROTECTED_DATABASE_ACCESS_REFUSED:'+db)
    props=cur.execute('SELECT state_desc,is_read_only,is_trustworthy_on,is_db_chaining_on,compatibility_level FROM sys.databases WHERE database_id=DB_ID()').fetchone()
    require(props is not None and tuple(props)==('ONLINE',False,False,False,160),'TEST_DATABASE_STATE_REFUSED')
    require(cur.execute("SELECT CONVERT(nvarchar(128),value) FROM sys.extended_properties WHERE class=0 AND name=?",x['marker_name']).fetchval()==x['marker_value'],'TEST_MARKER_MISSING')
    require(cur.execute("SELECT IS_MEMBER('db_owner')").fetchval()==1,'TEST_DB_OWNER_REQUIRED')
    used=float(cur.execute("SELECT SUM(CONVERT(bigint,FILEPROPERTY(name,'SpaceUsed')))*8.0/1024 FROM sys.database_files WHERE type=0").fetchval())
    require(used<x['stop_data_used_mib'],'TEST_DATABASE_CAPACITY_STOP')
    return dict(server_identity_verified=True,database_verified=actual[1],login_verified=True,server_roles_rejected=list(SERVER_ROLES),protected_database_access={db:False for db in PROTECTED},marker_verified=True,data_used_mib=used)

def assess(x,probe=False,connector=None):
    canonical=json.loads((ROOT/'data/ARCHIVE_PROVENANCE.json').read_text(encoding='utf-8'))['sha256']
    h=hashlib.sha256()
    with Path(x['archive']).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    require(h.hexdigest()==canonical,'CANONICAL_ARCHIVE_MISMATCH')
    free=shutil.disk_usage(x['capacity_path']).free/1024**3
    require(free>=x['min_free_gib'],'WORKSPACE_FREE_SPACE_STOP')
    report=dict(status='CONFIG_VALID_NO_DATABASE_CONNECTION',database=x['database'],archive_sha256=canonical,workspace_free_gib=round(free,2),writers_enabled=False,
                layers={'python':'SELECT-only preflight implemented','dbt':'Existing production guard unchanged; portable writer not implemented','sql':'Existing production guard unchanged; portable writer not implemented'},scope='Configuration/isolation assessment, never end-to-end rebuild acceptance')
    if probe:
        if connector is None:
            import pyodbc
            connector=pyodbc.connect
        with connector(connection_string(x),timeout=5,autocommit=True) as c:
            c.timeout=15;report['connection']=inspect_connection(c,x)
        report['status']='TARGET_PRECHECK_PASSED_WRITERS_STILL_BLOCKED'
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True);p.add_argument('--probe',action='store_true');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    code=1
    try:
        report=assess(load_profile(a.config),probe=a.probe);code=0
    except IsolationRefused as e:report=dict(status='REFUSED',reason=str(e),writers_enabled=False)
    except Exception as e:
        # Do not emit driver messages, password, connection strings or environment.
        report=dict(status='UNAVAILABLE',error_type=type(e).__name__,writers_enabled=False)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(report,ensure_ascii=False,indent=2));return code

if __name__=='__main__':raise SystemExit(main())
