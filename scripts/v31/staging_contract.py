"""T09 source-driven typing, null semantics, domains and reference contracts.

This module never reads the clean dataset or the injected-error journal.
"""
from raw_source import TABLES

KEYS = {t: [next(iter(s['columns']))] for t,s in TABLES.items()}
KEYS['hub_daily_capacity'] = ['hub_id','work_date']
DOMAINS = {
 'role': ['PICKUP','SORT','DELIVERY','TRANSFER'], 'contract_type':['FULL_TIME','PART_TIME'],
 'shift_status':['WORKED','OFF','ABSENT'], 'trip_type':['PICKUP','DELIVERY','TRANSFER'],
 'location_type':['AREA','HUB'], 'task_status':['COMPLETED','PENDING'],
 'event_type':['IN','SORT_START','SORT_END','OUT'],
 'visit_type':['INITIAL','TRANSFER_IN','RETRY','RETURN_STAGING','RETURN_AT_ORIGIN'],
 'direction':['FORWARD','RETURN'], 'outcome':['DELIVERED','FAILED'],
 'failure_reason':['UNREACHABLE','RESCHEDULED','BAD_ADDRESS','REFUSED'],
 'return_reason':['REFUSED','MAX_ATTEMPTS'],
}
NUMERIC = {'weight_kg':'DECIMAL(12,3)', 'shipping_fee_vnd':'BIGINT','cod_amount_vnd':'BIGINT',
 'cod_collected_vnd':'BIGINT','sla_hours':'INT','pickup_target_hours':'INT',
 'standard_tasks_per_hour':'DECIMAL(18,4)','max_sort_parcels':'INT','parcel_limit':'INT',
 'stop_sequence':'INT','attempt_no':'INT'}
REFS = {'city_id':('cities','city_id'), 'hub_id':('hubs','hub_id'),
 'origin_hub_id':('hubs','hub_id'), 'destination_hub_id':('hubs','hub_id'),
 'base_hub_id':('hubs','hub_id'), 'from_hub_id':('hubs','hub_id'),'to_hub_id':('hubs','hub_id'),
 'area_id':('areas','area_id'),'sender_area_id':('areas','area_id'),'receiver_area_id':('areas','area_id'),
 'service_id':('services','service_id'), 'employee_id':('employees','employee_id'),
 'shift_id':('employee_shifts','shift_id'),'shipment_id':('shipments','shipment_id'),
 'trip_id':('courier_trips','trip_id'),'stop_id':('trip_stops','stop_id'),
 'sort_task_id':('sort_tasks','sort_task_id')}

def sql_type(col):
    if col.endswith('_at'): return 'DATETIME2(0)'
    if col in ('work_date','hire_date'): return 'DATE'
    if col in NUMERIC: return NUMERIC[col]
    return 'NVARCHAR(256)' if col.endswith('_name') else 'NVARCHAR(64)'

def null_reason(t,c,a='n'):
    """Return VALID for mandatory fields, otherwise a specific legitimate NULL reason."""
    q=lambda x:f'{a}.[{x}]'
    if t=='employee_shifts':
        if c.startswith('planned_'): return f"CASE WHEN {q('shift_status')}='OFF' THEN 'NOT_APPLICABLE' ELSE 'VALID' END"
        if c.startswith('actual_'): return f"CASE WHEN {q('shift_status')} IN ('OFF','ABSENT') THEN 'NOT_APPLICABLE' ELSE 'VALID' END"
        if c=='standard_tasks_per_hour': return f"CASE WHEN {q('role')}='TRANSFER' THEN 'NOT_APPLICABLE' ELSE 'VALID' END"
    if t=='courier_trips':
        if c=='area_id': return f"CASE WHEN {q('trip_type')}='TRANSFER' THEN 'NOT_APPLICABLE' ELSE 'VALID' END"
        if c=='destination_hub_id': return f"CASE WHEN {q('trip_type')} IN ('PICKUP','DELIVERY') THEN 'NOT_APPLICABLE' ELSE 'VALID' END"
    if t=='trip_stops':
        if c in ('area_id','stop_code'): return f"CASE WHEN {q('location_type')}='HUB' THEN 'NOT_APPLICABLE' ELSE 'VALID' END"
        if c=='hub_id': return f"CASE WHEN {q('location_type')}='AREA' THEN 'NOT_APPLICABLE' ELSE 'VALID' END"
    if t=='hub_events' and c=='sort_task_id':
        return f"CASE WHEN {q('event_type')} IN ('IN','OUT') THEN 'NOT_APPLICABLE' ELSE 'VALID' END"
    if t.endswith('_tasks'):
        future={'trip_id','stop_id','service_start_at','picked_at','outcome_at','returned_at','start_at','end_at',
                'departed_at','arrived_at','to_visit_id','employee_id','shift_id','outcome','cod_collected_vnd'}
        if c in future: return f"CASE WHEN {q('task_status')}='PENDING' THEN 'NOT_OCCURRED' ELSE 'VALID' END"
        if c=='failure_reason':
            return f"CASE WHEN {q('task_status')}='PENDING' THEN 'NOT_OCCURRED' WHEN {q('outcome')}='DELIVERED' THEN 'NOT_APPLICABLE' ELSE 'VALID' END"
    return "'VALID'"

def positive(c):
    return c not in ('shipping_fee_vnd','cod_amount_vnd','cod_collected_vnd')
