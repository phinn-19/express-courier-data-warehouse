"""Isolation guard regression; all database objects here are in-memory fakes."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import rebuild_profile as r

class FakeCursor:
    def __init__(self,changes=None):self.changes=changes or {};self.value=None;self.calls=[]
    def execute(self,sql,*params):
        self.calls.append((sql,params));assert sql.startswith('SELECT ')
        if 'ORIGINAL_LOGIN' in sql:self.value=self.changes.get('identity',('TEST_HOST\\TEST_INSTANCE',r.TEST_DATABASE,'ecdw_v31_test',10))
        elif 'IS_SRVROLEMEMBER' in sql:self.value=self.changes.get('role',0)
        elif 'HAS_PERMS_BY_NAME' in sql:self.value=self.changes.get('permission',0)
        elif 'HAS_DBACCESS' in sql:self.value=self.changes.get('protected_access',0)
        elif 'sys.login_token' in sql:self.value=self.changes.get('token_grants',0)
        elif 'sys.configurations' in sql:self.value=self.changes.get('instance_chaining',0)
        elif 'state_desc' in sql:self.value=self.changes.get('state',('ONLINE',False,False,False,160))
        elif 'extended_properties' in sql:self.value=self.changes.get('marker','v3.1:TEST_ONLY')
        elif 'IS_MEMBER' in sql:self.value=self.changes.get('db_owner',1)
        elif 'FILEPROPERTY' in sql:self.value=self.changes.get('used',128)
        else:raise AssertionError(sql)
        return self
    def fetchone(self):return self.value
    def fetchval(self):return self.value

class FakeConnection:
    def __init__(self,changes=None):self.cur=FakeCursor(changes)
    def cursor(self):return self.cur

class IsolationTests(unittest.TestCase):
    def setUp(self):
        self.example=json.loads((r.ROOT/'config/rebuild.example.json').read_text(encoding='utf-8'))
        self.profile=r.load_profile(r.ROOT/'config/rebuild.example.json')
        self.profile['expected_server_identity']='TEST_HOST\\TEST_INSTANCE'
    def load(self,x):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'profile.json';p.write_text(json.dumps(x),encoding='utf-8');return r.load_profile(p)
    def test_config_cannot_retarget_to_production_or_system_db(self):
        for name in [*r.PROTECTED,'master','tempdb','ExpressCourierDW_V3_1_TEST;DATABASE=ExpressCourierDW_V3_1']:
            with self.subTest(name=name),self.assertRaises(r.IsolationRefused):
                x=deepcopy(self.example);x['database']=name;self.load(x)
    def test_unknown_secret_field_refused(self):
        x=deepcopy(self.example);x['password']='never-store-this';self.assertRaises(r.IsolationRefused,self.load,x)
    def test_no_alias_or_driver_downgrade(self):
        for key,value in [('server','localhost'),('driver','SQL Server'),('encrypt',False)]:
            with self.subTest(key=key),self.assertRaises(r.IsolationRefused):
                x=deepcopy(self.example);x[key]=value;self.load(x)
    def test_password_is_required_without_connecting(self):
        with patch.dict('os.environ',{},clear=True):self.assertRaises(r.IsolationRefused,r.connection_string,self.profile)
    def test_odbc_password_delimiter_escaped(self):
        with patch.dict('os.environ',{self.profile['password_env']:'test};DATABASE=other'}):
            cs=r.connection_string(self.profile);self.assertIn('PWD={test}};DATABASE=other};',cs)
    def test_actual_production_context_refused(self):
        c=FakeConnection({'identity':('TEST_HOST\\TEST_INSTANCE',r.PROTECTED[-1],'ecdw_v31_test',7)})
        self.assertRaises(r.IsolationRefused,r.inspect_connection,c,self.profile)
    def test_wrong_server_or_login_refused(self):
        for identity in [('OTHER',r.TEST_DATABASE,'ecdw_v31_test',10),('TEST_HOST\\TEST_INSTANCE',r.TEST_DATABASE,'administrator',10)]:
            with self.subTest(identity=identity):self.assertRaises(r.IsolationRefused,r.inspect_connection,FakeConnection({'identity':identity}),self.profile)
    def test_admin_or_protected_access_refused(self):
        for key in ['role','permission','protected_access','token_grants']:
            for value in [1,None]:
                with self.subTest(key=key,value=value):self.assertRaises(r.IsolationRefused,r.inspect_connection,FakeConnection({key:value}),self.profile)
    def test_marker_trust_and_capacity_refused(self):
        for changes in [{'marker':None},{'instance_chaining':1},{'instance_chaining':None},{'state':('ONLINE',False,True,False,160)},{'state':('ONLINE',False,False,True,160)},{'state':('ONLINE',True,False,False,160)},{'state':('ONLINE',False,False,False,150)},{'used':9216},{'db_owner':0}]:
            with self.subTest(changes=changes):self.assertRaises(r.IsolationRefused,r.inspect_connection,FakeConnection(changes),self.profile)
    def test_verified_identity_still_only_selects(self):
        c=FakeConnection();x=r.inspect_connection(c,self.profile)
        self.assertTrue(x['marker_verified']);self.assertTrue(all(sql.startswith('SELECT ') for sql,_ in c.cur.calls));self.assertEqual(x['database_verified'],r.TEST_DATABASE)

if __name__=='__main__':unittest.main()
