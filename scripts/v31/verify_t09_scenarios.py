"""Exercise actual generated predicates on isolated SQL CTE fixtures; no business data writes."""
from __future__ import annotations
import json
from pathlib import Path
from environment import ROOT,connect
from t09_support import rows,dump,EVIDENCE

def predicate(code):
    text=(ROOT/'dbt/v3_1/models/quality/dq_business.sql').read_text(encoding='utf-8')
    return text.split("N'"+code+"') error_code",1)[1].split('\nWHERE ',1)[1].split('\nUNION ALL',1)[0].strip()

def verify():
    checks=[]
    def check(name,ok,detail=None):
        checks.append({'name':name,'status':'PASS' if ok else 'FAIL','detail':detail})
    with connect() as c:
        # Same predicates used by dq_business; fixtures only exist inside this SELECT.
        for code,trip_role in [('TRIP_SHIFT','PICKUP'),('SORT_SHIFT','SORT')]:
            pred=predicate(code)
            sql=f'''WITH numbers AS (SELECT v.n FROM (VALUES(0),(1),(2),(3),(4),(5),(6),(7),(8),(9)) v(n)),
fixture AS (SELECT a.n+10*b.n+1 id FROM numbers a CROSS JOIN (VALUES(0),(1),(2)) b(n)),
tasks AS (SELECT id,N'E' employee_id,N'H' base_hub_id,N'H' hub_id,N'{trip_role}' trip_type,N'COMPLETED' task_status,
DATEADD(MINUTE,id-1,CONVERT(DATETIME2(0),'2025-01-01 09:00:00',120)) start_at,DATEADD(MINUTE,id,CONVERT(DATETIME2(0),'2025-01-01 09:00:00',120)) end_at FROM fixture),
shifts AS (SELECT N'E' employee_id,N'H' hub_id,N'{trip_role}' role,N'WORKED' shift_status,
CONVERT(DATETIME2(0),'2025-01-01 08:00:00',120) actual_start_at,CONVERT(DATETIME2(0),NULL) actual_end_at,
CONVERT(DECIMAL(18,4),1) standard_tasks_per_hour)
SELECT COUNT_BIG(*) flagged_tasks FROM tasks n CROSS JOIN shifts s WHERE {pred}'''
            flagged=int(c.cursor().execute(sql).fetchval())
            check(code+'_30_tasks_bad_shift_are_ineligible',flagged==30,flagged)
            # A complete WORKED shift and a high standard/observed rate does not
            # alter the assignment predicate; standards are planning inputs.
            valid_sql=sql.replace('CONVERT(DATETIME2(0),NULL) actual_end_at',"CONVERT(DATETIME2(0),'2025-01-01 16:00:00',120) actual_end_at")
            valid=int(c.cursor().execute(valid_sql).fetchval())
            check(code+'_valid_shift_rate_is_not_hard_limit',valid==0,valid)
            off_sql=valid_sql.replace("N'WORKED' shift_status","N'OFF' shift_status")
            off=int(c.cursor().execute(off_sql).fetchval())
            check(code+'_operations_on_OFF_shift_flagged',off==30,off)
        hard_sort=predicate('HARD_SORT_CAPACITY')
        failures=rows(c,f'''SELECT n.* FROM (VALUES
('COMPLETED',100,100,0),('COMPLETED',101,100,1),('COMPLETED',30,100,0),('COMPLETED',1,CONVERT(INT,NULL),1)
) n(task_status,sorted,capacity,expected)
CROSS APPLY(SELECT n.sorted sorted_count) q CROSS APPLY(SELECT n.capacity max_sort_parcels) cap
WHERE CASE WHEN {hard_sort} THEN 1 ELSE 0 END<>n.expected''')
        check('warehouse_capacity_is_hard_including_missing_capacity',not failures,failures)
        hard_trip=predicate('HARD_TRIP_CAPACITY')
        failures=rows(c,f'''SELECT n.* FROM (VALUES(40,40,0),(40,41,1),(12,12,0),(10,11,1)) n(parcel_limit,loaded,expected)
CROSS APPLY(SELECT n.loaded n) q WHERE CASE WHEN {hard_trip} THEN 1 ELSE 0 END<>n.expected''')
        check('trip_capacity_is_hard_per_trip',not failures,failures)
        stop=predicate('STOP_ROUTE')
        failures=rows(c,f'''SELECT n.* FROM (VALUES
('AREA','A',NULL,'PICKUP','A',NULL,0),('AREA','B',NULL,'PICKUP','A',NULL,1),
('HUB',NULL,'H2','TRANSFER',NULL,'H2',0),('HUB',NULL,'H1','TRANSFER',NULL,'H2',1)
) n(location_type,area_id,hub_id,trip_type,trip_area,dest_hub,expected)
CROSS APPLY(SELECT n.trip_type trip_type,n.trip_area area_id,n.dest_hub destination_hub_id) t
WHERE CASE WHEN {stop} THEN 1 ELSE 0 END<>n.expected''')
        check('stop_area_and_transfer_destination_match_trip_scenario',not failures,failures)
        manifest_path=Path(json.loads((EVIDENCE/'latest.json').read_text(encoding='utf-8'))['path'])/'run/artifacts/manifest.json'
        manifest=json.loads(manifest_path.read_text(encoding='utf-8'))
        test_sql=manifest_path.parents[2]/'test/artifacts/compiled/express_courier_dw/v3_1/tests/t09_explicit_date_formats.sql'
        if not test_sql.exists():raise RuntimeError('COMPLETED_DBT_DATE_TEST_ARTIFACT_REQUIRED')
        date_query=test_sql.read_text(encoding='utf-8')
        for dateformat in ('mdy','dmy','ymd'):
            failures=c.cursor().execute('SET DATEFORMAT '+dateformat+';\n'+date_query).fetchall()
            check('explicit_date_parse_independent_of_'+dateformat,len(failures)==0)
        node=next(n for n in manifest['nodes'].values() if n.get('name')=='nrm_shipments' and n['resource_type']=='model')
        hook=node['config']['pre-hook'][0]['sql']
        build=json.loads((manifest_path.parents[2]/'run.json').read_text(encoding='utf-8'))
        wrong=hook.replace(build['run_id'],'00000000-0000-0000-0000-000000000001')
        try:c.cursor().execute(wrong);refused=False
        except Exception as exc:refused='51039' in str(exc)
        check('unbound_run_UUID_refused_by_actual_model_pre_hook',refused)
        for db in ('ExpressCourierDW','ExpressCourierDW_Demo'):
            c.cursor().execute('USE ['+db+']')
            try:c.cursor().execute(hook);refused=False
            except Exception as exc:refused='51031' in str(exc)
            check('actual_model_guard_refuses_'+db,refused)
        c.cursor().execute('USE [ExpressCourierDW_V3_1]')
    report={'status':'PASS' if all(x['status']=='PASS' for x in checks) else 'FAIL','checks':checks,
            'scope':'Actual production predicates and hooks, isolated CTE fixture SELECTs; no Fact/KPI implementation or SQL data writes.'}
    dump(EVIDENCE/'scenario_acceptance.json',report)
    print(report['status'],len(checks),'scenario checks')
    return report

if __name__=='__main__':verify()
