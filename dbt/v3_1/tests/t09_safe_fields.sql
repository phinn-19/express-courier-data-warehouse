SELECT shipment_id record_id,N'weight' [rule_name] FROM {{ ref('stg_shipments') }} WHERE weight_kg<=0
UNION ALL SELECT event_id,N'out timestamp' FROM {{ ref('stg_hub_events') }} e WHERE EXISTS(SELECT 1 FROM {{ ref('dq_issue') }} i WHERE i.source_table=N'hub_events' AND i._raw_row_id=e._raw_row_id AND i.field_name=N'event_at' AND i.action='NULL_FIELD') AND e.event_at IS NOT NULL
UNION ALL SELECT shipment_id,N'unknown service' FROM {{ ref('stg_shipments') }} WHERE service_id IS NOT NULL AND NOT EXISTS(SELECT 1 FROM {{ ref('stg_services') }} s WHERE s.service_id=stg_shipments.service_id)
