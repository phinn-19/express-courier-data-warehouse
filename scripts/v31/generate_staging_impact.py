"""Conservative coverage scopes for T10; never manufacture inventory/backlog from damaged events."""
from generate_staging import write,ref,config
from raw_source import TABLES

QUESTION_SCOPE={
 'cities':'Q1,Q2,Q3,Q4a,Q4b,Q4c,Q5,Q6','hubs':'Q1,Q2,Q3,Q4a,Q4b,Q4c,Q5,Q6',
 'areas':'Q1,Q2','services':'Q1,Q2','employees':'Q6','employee_shifts':'Q6','hub_daily_capacity':'Q4a,Q6',
 'shipments':'Q1,Q2,Q3,Q4b,Q4c,Q5,Q6','courier_trips':'Q3,Q4b,Q4c,Q5,Q6','trip_stops':'Q2,Q4c,Q6',
 'pickup_tasks':'Q2,Q3,Q4b,Q5,Q6','hub_events':'Q3,Q4a,Q4b,Q5,Q6','sort_tasks':'Q3,Q4a,Q4b,Q5,Q6',
 'transfer_tasks':'Q3,Q4b,Q4c,Q5,Q6','delivery_tasks':'Q2,Q3,Q4b,Q5,Q6','return_tasks':'Q2,Q3,Q4b,Q5,Q6'}

def main():
    branches=[]
    for t,s in TABLES.items():
        cols=s['columns'];hub='n.hub_id' if 'hub_id' in cols else 'n.from_hub_id' if 'from_hub_id' in cols else 'n.base_hub_id' if 'base_hub_id' in cols else 'CONVERT(NVARCHAR(64),NULL)'
        if t=='shipments':
            hub="CASE WHEN i.field_name='sender_area_id' THEN n.origin_hub_id WHEN i.field_name IN ('receiver_area_id','service_id') THEN n.destination_hub_id END"
        def field(c):return 'n.['+c+']' if c in cols else 'CONVERT(NVARCHAR(64),NULL)'
        # Use trusted source dates to limit coverage effects. Never use a timestamp
        # invalidated by an issue as a temporal bound or restore its source value.
        anchor_col='work_date' if 'work_date' in cols else 'created_at' if t=='shipments' else 'end_at' if t=='sort_tasks' else 'start_at' if t=='courier_trips' else None
        if anchor_col:
            trusted=f"n.[{anchor_col}] IS NOT NULL AND NOT EXISTS(SELECT 1 FROM {ref('dq_issue')} bad WHERE bad.source_table=i.source_table AND bad._raw_row_id=i._raw_row_id AND bad.field_name=N'{anchor_col}' AND bad.action IN ('NULL_FIELD','FLAG_ONLY','QUARANTINE'))"
            anchor=f"CASE WHEN {trusted} THEN CONVERT(DATETIME2(0),CONVERT(DATE,n.[{anchor_col}])) END"
        else:anchor='CONVERT(DATETIME2(0),NULL)'
        one_day=f"({anchor}) IS NOT NULL AND (i.field_name IN ('employee_id','shift_id','role','standard_tasks_per_hour','shift_status','work_date','planned_start_at','planned_end_at','actual_start_at','actual_end_at') OR i.source_table IN ('employee_shifts','hub_daily_capacity') OR (i.source_table='shipments' AND i.field_name IN ('sender_area_id','receiver_area_id','service_id')) OR i.error_code IN ('TRIP_LOAD_UNKNOWN','TRIP_PARCEL_IDENTITY_UNKNOWN','TRIP_DUPLICATE_PARCEL','HARD_TRIP_CAPACITY','HARD_SORT_CAPACITY'))"
        event_join=''
        event_lower='CONVERT(DATETIME2(0),NULL)'
        if t=='hub_events':
            event_join=f'LEFT JOIN {ref("dq_visit_context")} v ON v.visit_id=n.visit_id'
            event_lower=f"CASE WHEN v.in_count=1 AND v.shipment_versions=1 AND v.hub_versions=1 AND v.in_at IS NOT NULL AND NOT EXISTS(SELECT 1 FROM {ref('nrm_hub_events')} ine JOIN {ref('dq_issue')} bad ON bad.source_table=N'hub_events' AND bad._raw_row_id=ine._raw_row_id AND bad.field_name=N'event_at' AND bad.action='NULL_FIELD' WHERE ine.visit_id=n.visit_id AND ine.event_type='IN') THEN v.in_at END"
        questions=f"CASE WHEN i.field_name IN ('weight_kg','shipping_fee_vnd','cod_amount_vnd','cod_collected_vnd') THEN N'NONE_CURRENT_KPI' WHEN i.field_name IN ('employee_id','shift_id','role','standard_tasks_per_hour','shift_status','planned_start_at','planned_end_at','actual_start_at','actual_end_at') THEN N'Q6' WHEN i.source_table='shipments' AND i.field_name IN ('sender_area_id','receiver_area_id','service_id') THEN N'Q1,Q2'"
        if t=='courier_trips':questions+=" WHEN i.error_code IN ('TRIP_LOAD_UNKNOWN','TRIP_PARCEL_IDENTITY_UNKNOWN','TRIP_DUPLICATE_PARCEL','HARD_TRIP_CAPACITY') THEN CASE WHEN n.trip_type='TRANSFER' THEN N'Q4c,Q6' ELSE N'Q6' END"
        if t=='hub_events':questions+=" WHEN i.error_code IN ('OUT_DEPARTURE_MISMATCH','VISIT_CHRONOLOGY','REENTRY_EVIDENCE_UNKNOWN') THEN N'Q3,Q4a,Q4b'"
        questions+=f" ELSE N'{QUESTION_SCOPE[t]}' END"
        branches.append(f'''SELECT i.source_table,i._snapshot_id,i._raw_row_id,i.error_code,i.field_name,
{questions} affected_questions,
{hub} scope_hub_id,{field('shipment_id')} shipment_id,{field('visit_id')} visit_id,{field('trip_id')} trip_id,{field('shift_id')} shift_id,
CASE WHEN {one_day} THEN {anchor} ELSE COALESCE({event_lower},CONVERT(DATETIME2(0),'2024-01-01',23)) END scope_from_local,
CASE WHEN {one_day} THEN DATEADD(DAY,1,{anchor}) ELSE CONVERT(DATETIME2(0),'2026-01-01',23) END scope_to_exclusive_local,
CONVERT(VARCHAR(32),'UNKNOWN_REQUIRES_COVERAGE') business_state,
CONVERT(VARCHAR(32),CASE WHEN i.source_table='hub_events' OR i.error_code='OUT_PRESENCE_UNKNOWN' THEN 'UNKNOWN_PRESENCE' ELSE 'METRIC_SPECIFIC_UNKNOWN' END) impact_state,
CONVERT(VARCHAR(24),CASE WHEN ({hub}) IS NULL OR EXISTS(SELECT 1 FROM {ref('dq_issue')} h WHERE h.source_table=i.source_table AND h._raw_row_id=i._raw_row_id AND h.field_name IN ('hub_id','from_hub_id','base_hub_id','origin_hub_id','destination_hub_id') AND h.action IN ('NULL_FIELD','FLAG_ONLY','QUARANTINE')) THEN 'ALL_POSSIBLE_HUBS' ELSE 'KNOWN_HUB' END) geographic_scope,
i.processing_version,i.run_id
FROM {ref('dq_issue')} i JOIN {ref('nrm_'+t)} n ON i._raw_row_id=n._raw_row_id {event_join}
WHERE i.source_table=N'{t}' AND i.action IN ('NULL_FIELD','FLAG_ONLY','QUARANTINE')''')
    write('models/audit/dq_impact.sql',config('audit')+'\nUNION ALL\n'.join(branches))
    print('Generated conservative error-impact scopes for T10')

if __name__=='__main__':main()
