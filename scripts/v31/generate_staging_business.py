"""Generate T04/T05 relational validation and technical context (no Fact/Mart)."""
from generate_staging import write, ref, config
from raw_source import TABLES

def keep(table):
    return f"(SELECT * FROM {ref('nrm_'+table)} WHERE _base_disposition='KEEP')"

def main():
    write('models/quality/dq_visit_context.sql',config('transform')+f'''SELECT visit_id,
MAX(shipment_id) shipment_id,MAX(hub_id) hub_id,MAX(visit_type) visit_type,
COUNT(DISTINCT shipment_id) shipment_versions,COUNT(DISTINCT hub_id) hub_versions,COUNT(DISTINCT visit_type) type_versions,
SUM(CASE WHEN event_type='IN' THEN 1 ELSE 0 END) in_count,
SUM(CASE WHEN event_type='OUT' THEN 1 ELSE 0 END) out_count,
SUM(CASE WHEN event_type='SORT_START' THEN 1 ELSE 0 END) start_count,
SUM(CASE WHEN event_type='SORT_END' THEN 1 ELSE 0 END) end_count,
MAX(CASE WHEN event_type='IN' THEN event_at END) in_at,
MAX(CASE WHEN event_type='OUT' THEN event_at END) out_at,
MAX(CASE WHEN event_type='SORT_START' THEN event_at END) sort_start_at,
MAX(CASE WHEN event_type='SORT_END' THEN event_at END) sort_end_at
FROM {keep('hub_events')} e WHERE visit_id IS NOT NULL GROUP BY visit_id''')
    task_union=[]
    for t,complete,role in [('pickup_tasks','picked_at','PICKUP'),('sort_tasks','end_at','SORT'),('delivery_tasks','outcome_at','DELIVERY'),('return_tasks','returned_at','DELIVERY'),('transfer_tasks','arrived_at','TRANSFER')]:
        a='n'; hub='from_hub_id' if t=='transfer_tasks' else 'hub_id'
        trip='CONVERT(NVARCHAR(64),NULL)' if t=='sort_tasks' else 'trip_id'
        stop='CONVERT(NVARCHAR(64),NULL)' if t=='sort_tasks' else 'stop_id'
        ready='requested_at' if t in ('pickup_tasks','sort_tasks') else 'ready_at'
        task_union.append(f"SELECT N'{t}' source_table,_raw_row_id,shipment_id,{trip} trip_id,{stop} stop_id,{hub} hub_id,N'{role}' role,task_status,{ready} ready_at,{complete} completed_at FROM {keep(t)} n")
    write('models/quality/dq_task_links.sql',config('transform')+'\nUNION ALL\n'.join(task_union))

    branches=[]
    def issue(t,code,field,condition,joins='',action='FLAG_ONLY',rule=None):
        # Raw source strings are kept exactly, including whitespace, via the immutable source macro.
        src=f'r.[{field}]' if field in TABLES[t]['columns'] else "CONVERT(NVARCHAR(256),n._raw_row_id)"
        rule=(rule or code).replace("'","''")
        branches.append(f'''SELECT CONVERT(NVARCHAR(64),N'{t}') source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,
CONVERT(NVARCHAR(64),N'{code}') error_code,CONVERT(NVARCHAR(64),N'{field}') field_name,
CONVERT(NVARCHAR(256),{src}) source_value,CONVERT(NVARCHAR(32),N'{action}') action,
CONVERT(NVARCHAR(256),N'{rule}') rule_description,n._base_disposition base_disposition
FROM {keep(t)} n JOIN {{{{ v31_snapshot_source('{t}') }}}} r ON r._raw_row_id=n._raw_row_id {joins}
WHERE {condition}''')

    # Sequence errors retain the object but invalidate the later measurement endpoint.
    sequences={
      'shipments':[('created_at','promised_delivery_at')],
      'employee_shifts':[('planned_start_at','planned_end_at'),('actual_start_at','actual_end_at')],
      'courier_trips':[('start_at','end_at')], 'trip_stops':[('arrived_at','departed_at')],
      'pickup_tasks':[('requested_at','service_start_at'),('service_start_at','picked_at')],
      'sort_tasks':[('requested_at','start_at'),('start_at','end_at')],
      'delivery_tasks':[('requested_at','ready_at'),('ready_at','service_start_at'),('service_start_at','outcome_at')],
      'return_tasks':[('requested_at','ready_at'),('ready_at','service_start_at'),('service_start_at','returned_at')],
      'transfer_tasks':[('requested_at','ready_at'),('ready_at','departed_at'),('departed_at','arrived_at')]}
    for t,pairs in sequences.items():
        for first,last in pairs:
            issue(t,'CHRONOLOGY_'+first.upper(),last,f'n.[{last}]<n.[{first}]',action='NULL_FIELD',rule=f'{first} <= {last}; do not reorder or invent timestamps')
    # Alternate natural grains must be unique; flag ambiguity rather than arbitrary deletion.
    for t,keys in [('employee_shifts',['employee_id','work_date']),('trip_stops',['trip_id','stop_sequence']),('pickup_tasks',['shipment_id']),('hub_events',['visit_id','event_type']),('sort_tasks',['visit_id']),('delivery_tasks',['shipment_id','attempt_no']),('return_tasks',['shipment_id'])]:
        eq=' AND '.join(f'n.[{c}]=other.[{c}]' for c in keys)
        issue(t,'ALTERNATE_GRAIN_CONFLICT','_relationship',f'EXISTS(SELECT 1 FROM {keep(t)} other WHERE {eq} AND other._raw_row_id<>n._raw_row_id)',rule='ambiguous natural grain: '+','.join(keys))
    # No actual operations outside the historical observation interval; future ready/promise is legitimate.
    for t,s in TABLES.items():
        for c in s['columns']:
            if c.endswith('_at') and c not in ('ready_at','promised_delivery_at','planned_start_at','planned_end_at'):
                issue(t,'OUTSIDE_OBSERVATION',c,f"n.[{c}]<CONVERT(DATETIME2(0),'2024-01-01',23) OR n.[{c}]>=CONVERT(DATETIME2(0),'2026-01-01',23)",action='NULL_FIELD')

    # Shipment geography, SLA ordering only (never fabricate a promised deadline from service).
    issue('areas','AREA_HUB_CITY','hub_id','n.city_id<>h.city_id',f'JOIN {keep("hubs")} h ON n.hub_id=h.hub_id')
    for side,hub in [('sender','origin'),('receiver','destination')]:
        issue('shipments','SHIPMENT_'+side.upper()+'_HUB',hub+'_hub_id',f'n.{hub}_hub_id<>a.hub_id',f'JOIN {keep("areas")} a ON a.area_id=n.{side}_area_id')
    issue('shipments','CROSS_CITY','destination_hub_id','h.city_id<>d.city_id',f'JOIN {keep("hubs")} h ON h.hub_id=n.origin_hub_id JOIN {keep("hubs")} d ON d.hub_id=n.destination_hub_id')
    issue('employee_shifts','EMPLOYEE_ASSIGNMENT','employee_id','n.hub_id<>e.hub_id OR n.role<>e.role',f'JOIN {keep("employees")} e ON e.employee_id=n.employee_id')
    issue('employee_shifts','SHIFT_DATE','work_date',"(n.planned_start_at IS NOT NULL AND CONVERT(DATE,n.planned_start_at)<>n.work_date) OR (n.actual_start_at IS NOT NULL AND CONVERT(DATE,n.actual_start_at)<>n.work_date)")
    issue('employee_shifts','WORKED_ZERO_DURATION','actual_end_at',"n.shift_status='WORKED' AND n.actual_end_at=n.actual_start_at",action='NULL_FIELD')
    issue('employee_shifts','SHIFT_HIRE_DATE','work_date','n.work_date<e.hire_date',f'JOIN {keep("employees")} e ON e.employee_id=n.employee_id')
    issue('courier_trips','PARCEL_LIMIT','parcel_limit',"n.parcel_limit<>CASE n.trip_type WHEN 'PICKUP' THEN 10 WHEN 'DELIVERY' THEN 12 WHEN 'TRANSFER' THEN 40 END",action='NULL_FIELD')
    issue('courier_trips','TRIP_SHIFT','shift_id',"n.employee_id IS NULL OR s.employee_id IS NULL OR n.employee_id<>s.employee_id OR n.base_hub_id<>s.hub_id OR n.trip_type<>s.role OR s.shift_status<>'WORKED' OR n.start_at<s.actual_start_at OR n.end_at>s.actual_end_at OR s.actual_start_at IS NULL OR s.actual_end_at IS NULL OR s.actual_end_at<=s.actual_start_at",f'JOIN {keep("employee_shifts")} s ON n.shift_id=s.shift_id',rule='same known employee/hub/role, WORKED, complete valid positive shift; operation within shift')
    issue('courier_trips','TRIP_ROUTE','destination_hub_id','n.base_hub_id=n.destination_hub_id OR a.city_id<>b.city_id',f'JOIN {keep("hubs")} a ON a.hub_id=n.base_hub_id JOIN {keep("hubs")} b ON b.hub_id=n.destination_hub_id')
    issue('trip_stops','STOP_ROUTE','area_id',"(n.location_type='AREA' AND (t.trip_type='TRANSFER' OR n.area_id<>t.area_id)) OR (n.location_type='HUB' AND (t.trip_type<>'TRANSFER' OR n.hub_id<>t.destination_hub_id))",f'JOIN {keep("courier_trips")} t ON t.trip_id=n.trip_id')
    issue('trip_stops','STOP_TRIP_TIME','arrived_at','n.arrived_at<t.start_at OR n.departed_at>t.end_at',f'JOIN {keep("courier_trips")} t ON t.trip_id=n.trip_id')
    issue('trip_stops','STOP_SEQUENCE','stop_sequence',f"EXISTS(SELECT 1 FROM {keep('trip_stops')} p WHERE p.trip_id=n.trip_id AND p.stop_sequence=n.stop_sequence-1 AND p.departed_at>n.arrived_at)")

    for t,complete in [('pickup_tasks','picked_at'),('sort_tasks','end_at'),('delivery_tasks','outcome_at'),('return_tasks','returned_at'),('transfer_tasks','arrived_at')]:
        issue(t,'BEFORE_ORDER',complete,f'n.[{complete}]<s.created_at',f'JOIN {keep("shipments")} s ON s.shipment_id=n.shipment_id',action='NULL_FIELD')
        if t=='sort_tasks': continue
        triptype='PICKUP' if t=='pickup_tasks' else 'TRANSFER' if t=='transfer_tasks' else 'DELIVERY'
        hub='from_hub_id' if t=='transfer_tasks' else 'hub_id'
        issue(t,'TASK_TRIP_LINK','trip_id',f"t.trip_type<>'{triptype}' OR n.{hub}<>t.base_hub_id",f'JOIN {keep("courier_trips")} t ON t.trip_id=n.trip_id')
        issue(t,'TASK_STOP_LINK','stop_id','p.trip_id<>n.trip_id',f'JOIN {keep("trip_stops")} p ON p.stop_id=n.stop_id')
        if t!='transfer_tasks':
            side='receiver' if t=='delivery_tasks' else 'sender'
            issue(t,'TASK_STOP_GEOGRAPHY','stop_id',f"p.location_type<>'AREA' OR p.area_id<>s.{side}_area_id OR p.stop_code<>s.{side}_stop_code",f'JOIN {keep("trip_stops")} p ON p.stop_id=n.stop_id JOIN {keep("shipments")} s ON s.shipment_id=n.shipment_id')
            issue(t,'TASK_SERVICE_TIME',complete,f'n.service_start_at<p.arrived_at OR n.[{complete}]>p.departed_at',f'JOIN {keep("trip_stops")} p ON p.stop_id=n.stop_id')
            issue(t,'TASK_DEPARTURE_READY','ready_at' if 'ready_at' in TABLES[t]['columns'] else 'requested_at',f"n.{('ready_at' if 'ready_at' in TABLES[t]['columns'] else 'requested_at')}>t.start_at",f'JOIN {keep("courier_trips")} t ON t.trip_id=n.trip_id')
        else:
            issue(t,'TRANSFER_TRIP_TIMES','arrived_at','n.departed_at<>t.start_at OR n.arrived_at<>p.departed_at OR n.to_hub_id<>t.destination_hub_id',f'JOIN {keep("courier_trips")} t ON t.trip_id=n.trip_id JOIN {keep("trip_stops")} p ON p.stop_id=n.stop_id')
        issue(t,'COMPLETION_UNKNOWN',complete,f"n.task_status='COMPLETED' AND n.[{complete}] IS NULL",rule='completed status with missing/invalid completion is UNKNOWN timing, never pending')

    for t in ('delivery_tasks','return_tasks','sort_tasks'):
        issue(t,'VISIT_LINK','visit_id','v.visit_id IS NULL OR v.shipment_id<>n.shipment_id OR v.hub_id<>n.hub_id OR v.shipment_versions<>1 OR v.hub_versions<>1',f'LEFT JOIN {ref("dq_visit_context")} v ON v.visit_id=n.visit_id')
    for prefix in ('from','to'):
        issue('transfer_tasks','TRANSFER_VISIT_'+prefix.upper(),prefix+'_visit_id',f"n.{prefix}_visit_id IS NOT NULL AND (v.visit_id IS NULL OR v.shipment_id<>n.shipment_id OR v.hub_id<>n.{prefix}_hub_id)",f'LEFT JOIN {ref("dq_visit_context")} v ON v.visit_id=n.{prefix}_visit_id')
    issue('transfer_tasks','TRANSFER_DIRECTION','to_hub_id',"(n.direction='FORWARD' AND (n.from_hub_id<>s.origin_hub_id OR n.to_hub_id<>s.destination_hub_id)) OR (n.direction='RETURN' AND (n.from_hub_id<>s.destination_hub_id OR n.to_hub_id<>s.origin_hub_id)) OR n.from_hub_id=n.to_hub_id",f'JOIN {keep("shipments")} s ON s.shipment_id=n.shipment_id')

    vc=f'JOIN {ref("dq_visit_context")} v ON v.visit_id=n.visit_id'
    issue('hub_events','VISIT_IDENTITY','visit_id','v.shipment_versions<>1 OR v.hub_versions<>1 OR v.type_versions<>1',vc)
    issue('hub_events','VISIT_EVENT_MULTIPLICITY','event_type','v.in_count<>1 OR v.out_count>1 OR v.start_count>1 OR v.end_count>1',vc)
    issue('hub_events','VISIT_CHRONOLOGY','event_at',"(n.event_type='OUT' AND (n.event_at<v.in_at OR n.event_at<v.sort_end_at)) OR (n.event_type='SORT_START' AND n.event_at<v.in_at) OR (n.event_type='SORT_END' AND n.event_at<v.sort_start_at)",vc,action='NULL_FIELD',rule='IN <= SORT_START <= SORT_END <= OUT in the same visit; invalid endpoint remains UNKNOWN')
    issue('hub_events','NO_SORT_VISIT','sort_task_id',"v.visit_type IN ('RETRY','RETURN_STAGING','RETURN_AT_ORIGIN') AND n.event_type IN ('SORT_START','SORT_END')",vc)
    issue('hub_events','MISSING_SORT_EVENTS','visit_id',"v.visit_type IN ('INITIAL','TRANSFER_IN') AND v.out_count=1 AND (v.start_count<>1 OR v.end_count<>1)",vc)
    issue('hub_events','SORT_EVENT_LINK','sort_task_id',"n.event_type IN ('SORT_START','SORT_END') AND (s.visit_id<>n.visit_id OR s.shipment_id<>n.shipment_id OR s.hub_id<>n.hub_id OR (n.event_type='SORT_START' AND n.event_at<>s.start_at) OR (n.event_type='SORT_END' AND n.event_at<>s.end_at))",f'JOIN {keep("sort_tasks")} s ON s.sort_task_id=n.sort_task_id')
    issue('sort_tasks','SORT_VISIT_TIME','start_at',"n.requested_at<>v.in_at OR n.start_at<v.in_at OR (v.visit_type='TRANSFER_IN' AND CONVERT(DATE,n.start_at)<=CONVERT(DATE,v.in_at)) OR v.visit_type NOT IN ('INITIAL','TRANSFER_IN')",vc)
    issue('sort_tasks','SORT_SHIFT','shift_id',"n.task_status='COMPLETED' AND (n.employee_id IS NULL OR s.employee_id IS NULL OR n.employee_id<>s.employee_id OR n.hub_id<>s.hub_id OR s.role<>'SORT' OR s.shift_status<>'WORKED' OR s.actual_start_at IS NULL OR s.actual_end_at IS NULL OR n.start_at<s.actual_start_at OR n.end_at>s.actual_end_at OR s.actual_end_at<=s.actual_start_at)",f'JOIN {keep("employee_shifts")} s ON n.shift_id=s.shift_id')
    issue('sort_tasks','HARD_SORT_CAPACITY','end_at',"n.task_status='COMPLETED' AND (cap.max_sort_parcels IS NULL OR q.sorted_count>cap.max_sort_parcels)",f'''JOIN (SELECT hub_id,CONVERT(DATE,end_at) d,COUNT_BIG(*) sorted_count FROM {keep('sort_tasks')} s WHERE task_status='COMPLETED' GROUP BY hub_id,CONVERT(DATE,end_at)) q ON q.hub_id=n.hub_id AND q.d=CONVERT(DATE,n.end_at)
LEFT JOIN {keep('hub_daily_capacity')} cap ON cap.hub_id=q.hub_id AND cap.work_date=q.d''',rule='hard warehouse daily limit; staff standard rate is NOT a limit')

    # Relate physical OUT to departures rather than treating a missing/bad OUT as open inventory.
    out_candidates=[]
    for t,visit in [('delivery_tasks','visit_id'),('return_tasks','visit_id'),('transfer_tasks','from_visit_id')]:
        out_candidates.append(f"SELECT a.{visit} visit_id,a.shipment_id,a.trip_id,t.start_at expected_out FROM {keep(t)} a JOIN {keep('courier_trips')} t ON a.trip_id=t.trip_id WHERE a.task_status='COMPLETED'")
    outsql=' UNION ALL '.join(out_candidates)
    issue('hub_events','OUT_DEPARTURE_MISMATCH','event_at',"n.event_type='OUT' AND n.event_at<>d.expected_out",f'JOIN ({outsql}) d ON d.visit_id=n.visit_id AND d.shipment_id=n.shipment_id',action='NULL_FIELD')
    for t,visit in [('delivery_tasks','visit_id'),('return_tasks','visit_id'),('transfer_tasks','from_visit_id')]:
        issue(t,'OUT_PRESENCE_UNKNOWN',visit,"n.task_status='COMPLETED' AND (v.out_count<>1 OR v.out_at IS NULL OR v.out_at<>t.start_at OR v.in_at IS NULL OR v.out_at<v.in_at)",f'LEFT JOIN {ref("dq_visit_context")} v ON v.visit_id=n.{visit} LEFT JOIN {keep("courier_trips")} t ON n.trip_id=t.trip_id',rule='position/inventory and full shipment dwell UNKNOWN; do not infer OPEN from missing OUT')
    issue('hub_events','INITIAL_IN_PICKUP','event_at',"n.event_type='IN' AND n.visit_type='INITIAL' AND n.event_at<>t.end_at",f'JOIN {keep("pickup_tasks")} p ON p.shipment_id=n.shipment_id JOIN {keep("courier_trips")} t ON t.trip_id=p.trip_id',action='NULL_FIELD')
    issue('hub_events','TRANSFER_IN_TIME','event_at',"n.event_type='IN' AND n.visit_type IN ('TRANSFER_IN','RETURN_AT_ORIGIN') AND n.event_at<>a.arrived_at",f'JOIN {keep("transfer_tasks")} a ON a.to_visit_id=n.visit_id',action='NULL_FIELD')
    # Match reentry to the immediately preceding failed attempt, not every failure of a shipment.
    issue('hub_events','REENTRY_EVIDENCE_UNKNOWN','visit_id',f"n.event_type='IN' AND n.visit_type IN ('RETRY','RETURN_STAGING') AND NOT EXISTS(SELECT 1 FROM {keep('delivery_tasks')} d JOIN {keep('courier_trips')} t ON t.trip_id=d.trip_id WHERE d.shipment_id=n.shipment_id AND d.outcome='FAILED' AND t.end_at=n.event_at)")
    issue('delivery_tasks','RETRY_SEQUENCE','ready_at',"n.attempt_no>1 AND (p.delivery_task_id IS NULL OR p.outcome<>'FAILED' OR CONVERT(DATE,n.ready_at)<=CONVERT(DATE,p.outcome_at))",f'LEFT JOIN {keep("delivery_tasks")} p ON p.shipment_id=n.shipment_id AND p.attempt_no=n.attempt_no-1')
    issue('delivery_tasks','MULTIPLE_DELIVERED','outcome',f"n.outcome='DELIVERED' AND EXISTS(SELECT 1 FROM {keep('delivery_tasks')} d WHERE d.shipment_id=n.shipment_id AND d.outcome='DELIVERED' AND d._raw_row_id<>n._raw_row_id)")
    issue('delivery_tasks','DELIVERED_AND_RETURNED','outcome',f"n.outcome='DELIVERED' AND EXISTS(SELECT 1 FROM {keep('return_tasks')} x WHERE x.shipment_id=n.shipment_id AND x.task_status='COMPLETED')")
    issue('delivery_tasks','COD_RESULT','cod_collected_vnd',"(n.outcome='FAILED' AND n.cod_collected_vnd<>0) OR (n.outcome='DELIVERED' AND n.cod_collected_vnd<>s.cod_amount_vnd)",f'JOIN {keep("shipments")} s ON s.shipment_id=n.shipment_id',action='NULL_FIELD')
    issue('return_tasks','RETURN_DESTINATION','hub_id','n.hub_id<>s.origin_hub_id',f'JOIN {keep("shipments")} s ON s.shipment_id=n.shipment_id')
    issue('return_tasks','RETURN_REASON_EVIDENCE','return_reason',f"NOT EXISTS(SELECT 1 FROM {keep('delivery_tasks')} d WHERE d.shipment_id=n.shipment_id AND d.outcome='FAILED' AND ((n.return_reason='REFUSED' AND d.failure_reason='REFUSED') OR (n.return_reason='MAX_ATTEMPTS' AND d.attempt_no=3)))")

    # Trips carry many parcels; limits checked once per trip and duplicate parcels separately.
    issue('courier_trips','TRIP_LOAD_UNKNOWN','trip_id','q.trip_id IS NULL',f'LEFT JOIN (SELECT DISTINCT trip_id FROM {ref("dq_task_links")} WHERE task_status=\'COMPLETED\') q ON q.trip_id=n.trip_id')
    for t in ('pickup_tasks','delivery_tasks','return_tasks','transfer_tasks'):
        issue('courier_trips','QUARANTINED_'+t.upper(),'trip_id',f"EXISTS(SELECT 1 FROM {ref('nrm_'+t)} q WHERE q._base_disposition='QUARANTINED' AND q.trip_id=n.trip_id)",rule='a linked quarantined task prevents a claim that trip parcel linkage is complete')
    load=f'JOIN (SELECT trip_id,COUNT_BIG(*) n,COUNT(shipment_id) identified,COUNT(DISTINCT shipment_id) unique_parcels FROM {ref("dq_task_links")} WHERE task_status=\'COMPLETED\' GROUP BY trip_id) q ON q.trip_id=n.trip_id'
    issue('courier_trips','HARD_TRIP_CAPACITY','parcel_limit','q.n>n.parcel_limit',load)
    issue('courier_trips','TRIP_DUPLICATE_PARCEL','trip_id','q.identified<>q.unique_parcels',load)
    issue('courier_trips','TRIP_PARCEL_IDENTITY_UNKNOWN','trip_id','q.identified<>q.n',load)
    # Overlap checks use running MAX, which also catches a long interval containing shorter intervals.
    activity=[]
    for t in ('courier_trips','sort_tasks'):
        activity.append(f"SELECT N'{t}' source_table,_raw_row_id,employee_id,shift_id,start_at,end_at FROM {keep(t)} a WHERE start_at IS NOT NULL AND end_at>=start_at")
    write('models/quality/dq_activity_context.sql',config('transform')+'''WITH a AS ('''+ ' UNION ALL '.join(activity)+''')
SELECT a.*,MAX(end_at) OVER(PARTITION BY employee_id ORDER BY start_at,end_at,_raw_row_id ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) previous_end FROM a''')
    for t in ('courier_trips','sort_tasks'):
        issue(t,'EMPLOYEE_OVERLAP','start_at','a.previous_end>n.start_at',f'JOIN {ref("dq_activity_context")} a ON a.source_table=N\'{t}\' AND a._raw_row_id=n._raw_row_id')
    write('models/quality/dq_business.sql',config('transform')+'\nUNION ALL\n'.join(branches))
    # Deduplicate identical rule/field emissions (e.g. duplicate relational joins) deterministically.
    unions='\nUNION ALL\n'.join('SELECT * FROM '+ref('dq_'+t) for t in TABLES)+'\nUNION ALL\nSELECT * FROM '+ref('dq_business')
    write('models/audit/dq_issue.sql',config('audit',post='CREATE UNIQUE CLUSTERED INDEX IX_dq_issue ON {{ this }} (source_table,_raw_row_id,error_code,field_name);')+f'''WITH all_issues AS ({unions}), unique_issues AS (
SELECT *,ROW_NUMBER() OVER(PARTITION BY source_table,_raw_row_id,error_code,field_name ORDER BY rule_description) rn,
MAX(CASE WHEN action IN ('NULL_FIELD','FLAG_ONLY') THEN 1 ELSE 0 END) OVER(PARTITION BY source_table,_raw_row_id) row_invalid FROM all_issues)
SELECT source_table,_snapshot_id,_raw_row_id,_source_file_id,_source_record_number,error_code,field_name,source_value,action,rule_description,
CONVERT(VARCHAR(24),CASE WHEN base_disposition='DUPLICATE' THEN 'DUPLICATE' WHEN base_disposition='QUARANTINED' THEN 'QUARANTINED' WHEN row_invalid=1 THEN 'RETAINED_INVALID' ELSE 'RETAINED' END) final_disposition,
CONVERT(CHAR(64),'{{{{ var("t09_processing_version") }}}}') processing_version,
CONVERT(UNIQUEIDENTIFIER,'{{{{ var("t09_run_id") }}}}') run_id,
SYSUTCDATETIME() checked_at_utc
FROM unique_issues WHERE rn=1''')
    rejected=[]
    for t in TABLES:
        payload=','.join('r.['+c+']' for c in TABLES[t]['columns'])
        rejected.append(f'''SELECT N'{t}' source_table,n._snapshot_id,n._raw_row_id,n._source_file_id,n._source_record_number,n._base_disposition final_disposition,
(SELECT {payload} FOR JSON PATH,WITHOUT_ARRAY_WRAPPER) source_payload,
CONVERT(CHAR(64),'{{{{ var("t09_processing_version") }}}}') processing_version,
CONVERT(UNIQUEIDENTIFIER,'{{{{ var("t09_run_id") }}}}') run_id,SYSUTCDATETIME() checked_at_utc
FROM {ref('nrm_'+t)} n JOIN {{{{ v31_snapshot_source('{t}') }}}} r ON r._raw_row_id=n._raw_row_id WHERE n._base_disposition='QUARANTINED' ''')
    write('models/audit/rejected_rows.sql',config('quarantine')+'\nUNION ALL\n'.join(rejected))
    print('Generated relational rules, context, audit and quarantine models')

if __name__=='__main__': main()
