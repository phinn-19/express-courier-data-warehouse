-- Read only. Uses the published Transform run, never the active Raw pointer.
IF DB_NAME()<>N'ExpressCourierDW_V3_1' THROW 51031,N'V31_DATABASE_REFUSED',1;
DECLARE @run_id UNIQUEIDENTIFIER,@snapshot_id UNIQUEIDENTIFIER;
SELECT @run_id=p.run_id,@snapshot_id=p.snapshot_id FROM audit.TransformPublication p
JOIN audit.TransformRun r ON r.run_id=p.run_id AND r.status='SUCCESS' WHERE p.channel='T09';
IF @run_id IS NULL THROW 51039,N'T09_SUCCESSFUL_PUBLICATION_REQUIRED',1;
IF EXISTS(SELECT 1 FROM audit.TransformRun WHERE status='RUNNING') THROW 51039,N'T09_TRANSFORM_IN_PROGRESS',1;
IF EXISTS(SELECT 1 FROM audit.dq_issue WHERE run_id<>@run_id) OR EXISTS(SELECT 1 FROM audit.dq_impact WHERE run_id<>@run_id)
 OR EXISTS(SELECT 1 FROM quarantine.rejected_rows WHERE run_id<>@run_id) THROW 51039,N'T09_AUDIT_NOT_PUBLISHED_RUN',1;
IF EXISTS(SELECT 1 FROM stg.stg_cities WHERE _run_id<>@run_id OR _snapshot_id<>@snapshot_id) THROW 51039,N'T09_STAGING_NOT_PUBLISHED_RUN',1;
IF EXISTS(SELECT 1 FROM stg.stg_hubs WHERE _run_id<>@run_id OR _snapshot_id<>@snapshot_id) THROW 51039,N'T09_STAGING_NOT_PUBLISHED_RUN',1;
IF EXISTS(SELECT 1 FROM stg.stg_areas WHERE _run_id<>@run_id OR _snapshot_id<>@snapshot_id) THROW 51039,N'T09_STAGING_NOT_PUBLISHED_RUN',1;
IF EXISTS(SELECT 1 FROM stg.stg_services WHERE _run_id<>@run_id OR _snapshot_id<>@snapshot_id) THROW 51039,N'T09_STAGING_NOT_PUBLISHED_RUN',1;
IF EXISTS(SELECT 1 FROM stg.stg_employees WHERE _run_id<>@run_id OR _snapshot_id<>@snapshot_id) THROW 51039,N'T09_STAGING_NOT_PUBLISHED_RUN',1;
IF EXISTS(SELECT 1 FROM stg.stg_employee_shifts WHERE _run_id<>@run_id OR _snapshot_id<>@snapshot_id) THROW 51039,N'T09_STAGING_NOT_PUBLISHED_RUN',1;
IF EXISTS(SELECT 1 FROM stg.stg_hub_daily_capacity WHERE _run_id<>@run_id OR _snapshot_id<>@snapshot_id) THROW 51039,N'T09_STAGING_NOT_PUBLISHED_RUN',1;
IF EXISTS(SELECT 1 FROM stg.stg_shipments WHERE _run_id<>@run_id OR _snapshot_id<>@snapshot_id) THROW 51039,N'T09_STAGING_NOT_PUBLISHED_RUN',1;
IF EXISTS(SELECT 1 FROM stg.stg_courier_trips WHERE _run_id<>@run_id OR _snapshot_id<>@snapshot_id) THROW 51039,N'T09_STAGING_NOT_PUBLISHED_RUN',1;
IF EXISTS(SELECT 1 FROM stg.stg_trip_stops WHERE _run_id<>@run_id OR _snapshot_id<>@snapshot_id) THROW 51039,N'T09_STAGING_NOT_PUBLISHED_RUN',1;
IF EXISTS(SELECT 1 FROM stg.stg_pickup_tasks WHERE _run_id<>@run_id OR _snapshot_id<>@snapshot_id) THROW 51039,N'T09_STAGING_NOT_PUBLISHED_RUN',1;
IF EXISTS(SELECT 1 FROM stg.stg_hub_events WHERE _run_id<>@run_id OR _snapshot_id<>@snapshot_id) THROW 51039,N'T09_STAGING_NOT_PUBLISHED_RUN',1;
IF EXISTS(SELECT 1 FROM stg.stg_sort_tasks WHERE _run_id<>@run_id OR _snapshot_id<>@snapshot_id) THROW 51039,N'T09_STAGING_NOT_PUBLISHED_RUN',1;
IF EXISTS(SELECT 1 FROM stg.stg_transfer_tasks WHERE _run_id<>@run_id OR _snapshot_id<>@snapshot_id) THROW 51039,N'T09_STAGING_NOT_PUBLISHED_RUN',1;
IF EXISTS(SELECT 1 FROM stg.stg_delivery_tasks WHERE _run_id<>@run_id OR _snapshot_id<>@snapshot_id) THROW 51039,N'T09_STAGING_NOT_PUBLISHED_RUN',1;
IF EXISTS(SELECT 1 FROM stg.stg_return_tasks WHERE _run_id<>@run_id OR _snapshot_id<>@snapshot_id) THROW 51039,N'T09_STAGING_NOT_PUBLISHED_RUN',1;
SELECT N'cities' source_table,r.n raw_rows,k.n retained_rows,d.n duplicates_removed,q.n quarantined_rows,
r.n-k.n-d.n-q.n reconciliation_difference
FROM (SELECT COUNT_BIG(*) n FROM raw.[cities] WHERE _snapshot_id=@snapshot_id) r
CROSS JOIN (SELECT COUNT_BIG(*) n FROM stg.stg_cities) k
CROSS JOIN (SELECT COUNT_BIG(*) n FROM transform.nrm_cities WHERE _base_disposition='DUPLICATE') d
CROSS JOIN (SELECT COUNT_BIG(*) n FROM quarantine.rejected_rows WHERE source_table=N'cities' AND _snapshot_id=@snapshot_id) q
UNION ALL
SELECT N'hubs' source_table,r.n raw_rows,k.n retained_rows,d.n duplicates_removed,q.n quarantined_rows,
r.n-k.n-d.n-q.n reconciliation_difference
FROM (SELECT COUNT_BIG(*) n FROM raw.[hubs] WHERE _snapshot_id=@snapshot_id) r
CROSS JOIN (SELECT COUNT_BIG(*) n FROM stg.stg_hubs) k
CROSS JOIN (SELECT COUNT_BIG(*) n FROM transform.nrm_hubs WHERE _base_disposition='DUPLICATE') d
CROSS JOIN (SELECT COUNT_BIG(*) n FROM quarantine.rejected_rows WHERE source_table=N'hubs' AND _snapshot_id=@snapshot_id) q
UNION ALL
SELECT N'areas' source_table,r.n raw_rows,k.n retained_rows,d.n duplicates_removed,q.n quarantined_rows,
r.n-k.n-d.n-q.n reconciliation_difference
FROM (SELECT COUNT_BIG(*) n FROM raw.[areas] WHERE _snapshot_id=@snapshot_id) r
CROSS JOIN (SELECT COUNT_BIG(*) n FROM stg.stg_areas) k
CROSS JOIN (SELECT COUNT_BIG(*) n FROM transform.nrm_areas WHERE _base_disposition='DUPLICATE') d
CROSS JOIN (SELECT COUNT_BIG(*) n FROM quarantine.rejected_rows WHERE source_table=N'areas' AND _snapshot_id=@snapshot_id) q
UNION ALL
SELECT N'services' source_table,r.n raw_rows,k.n retained_rows,d.n duplicates_removed,q.n quarantined_rows,
r.n-k.n-d.n-q.n reconciliation_difference
FROM (SELECT COUNT_BIG(*) n FROM raw.[services] WHERE _snapshot_id=@snapshot_id) r
CROSS JOIN (SELECT COUNT_BIG(*) n FROM stg.stg_services) k
CROSS JOIN (SELECT COUNT_BIG(*) n FROM transform.nrm_services WHERE _base_disposition='DUPLICATE') d
CROSS JOIN (SELECT COUNT_BIG(*) n FROM quarantine.rejected_rows WHERE source_table=N'services' AND _snapshot_id=@snapshot_id) q
UNION ALL
SELECT N'employees' source_table,r.n raw_rows,k.n retained_rows,d.n duplicates_removed,q.n quarantined_rows,
r.n-k.n-d.n-q.n reconciliation_difference
FROM (SELECT COUNT_BIG(*) n FROM raw.[employees] WHERE _snapshot_id=@snapshot_id) r
CROSS JOIN (SELECT COUNT_BIG(*) n FROM stg.stg_employees) k
CROSS JOIN (SELECT COUNT_BIG(*) n FROM transform.nrm_employees WHERE _base_disposition='DUPLICATE') d
CROSS JOIN (SELECT COUNT_BIG(*) n FROM quarantine.rejected_rows WHERE source_table=N'employees' AND _snapshot_id=@snapshot_id) q
UNION ALL
SELECT N'employee_shifts' source_table,r.n raw_rows,k.n retained_rows,d.n duplicates_removed,q.n quarantined_rows,
r.n-k.n-d.n-q.n reconciliation_difference
FROM (SELECT COUNT_BIG(*) n FROM raw.[employee_shifts] WHERE _snapshot_id=@snapshot_id) r
CROSS JOIN (SELECT COUNT_BIG(*) n FROM stg.stg_employee_shifts) k
CROSS JOIN (SELECT COUNT_BIG(*) n FROM transform.nrm_employee_shifts WHERE _base_disposition='DUPLICATE') d
CROSS JOIN (SELECT COUNT_BIG(*) n FROM quarantine.rejected_rows WHERE source_table=N'employee_shifts' AND _snapshot_id=@snapshot_id) q
UNION ALL
SELECT N'hub_daily_capacity' source_table,r.n raw_rows,k.n retained_rows,d.n duplicates_removed,q.n quarantined_rows,
r.n-k.n-d.n-q.n reconciliation_difference
FROM (SELECT COUNT_BIG(*) n FROM raw.[hub_daily_capacity] WHERE _snapshot_id=@snapshot_id) r
CROSS JOIN (SELECT COUNT_BIG(*) n FROM stg.stg_hub_daily_capacity) k
CROSS JOIN (SELECT COUNT_BIG(*) n FROM transform.nrm_hub_daily_capacity WHERE _base_disposition='DUPLICATE') d
CROSS JOIN (SELECT COUNT_BIG(*) n FROM quarantine.rejected_rows WHERE source_table=N'hub_daily_capacity' AND _snapshot_id=@snapshot_id) q
UNION ALL
SELECT N'shipments' source_table,r.n raw_rows,k.n retained_rows,d.n duplicates_removed,q.n quarantined_rows,
r.n-k.n-d.n-q.n reconciliation_difference
FROM (SELECT COUNT_BIG(*) n FROM raw.[shipments] WHERE _snapshot_id=@snapshot_id) r
CROSS JOIN (SELECT COUNT_BIG(*) n FROM stg.stg_shipments) k
CROSS JOIN (SELECT COUNT_BIG(*) n FROM transform.nrm_shipments WHERE _base_disposition='DUPLICATE') d
CROSS JOIN (SELECT COUNT_BIG(*) n FROM quarantine.rejected_rows WHERE source_table=N'shipments' AND _snapshot_id=@snapshot_id) q
UNION ALL
SELECT N'courier_trips' source_table,r.n raw_rows,k.n retained_rows,d.n duplicates_removed,q.n quarantined_rows,
r.n-k.n-d.n-q.n reconciliation_difference
FROM (SELECT COUNT_BIG(*) n FROM raw.[courier_trips] WHERE _snapshot_id=@snapshot_id) r
CROSS JOIN (SELECT COUNT_BIG(*) n FROM stg.stg_courier_trips) k
CROSS JOIN (SELECT COUNT_BIG(*) n FROM transform.nrm_courier_trips WHERE _base_disposition='DUPLICATE') d
CROSS JOIN (SELECT COUNT_BIG(*) n FROM quarantine.rejected_rows WHERE source_table=N'courier_trips' AND _snapshot_id=@snapshot_id) q
UNION ALL
SELECT N'trip_stops' source_table,r.n raw_rows,k.n retained_rows,d.n duplicates_removed,q.n quarantined_rows,
r.n-k.n-d.n-q.n reconciliation_difference
FROM (SELECT COUNT_BIG(*) n FROM raw.[trip_stops] WHERE _snapshot_id=@snapshot_id) r
CROSS JOIN (SELECT COUNT_BIG(*) n FROM stg.stg_trip_stops) k
CROSS JOIN (SELECT COUNT_BIG(*) n FROM transform.nrm_trip_stops WHERE _base_disposition='DUPLICATE') d
CROSS JOIN (SELECT COUNT_BIG(*) n FROM quarantine.rejected_rows WHERE source_table=N'trip_stops' AND _snapshot_id=@snapshot_id) q
UNION ALL
SELECT N'pickup_tasks' source_table,r.n raw_rows,k.n retained_rows,d.n duplicates_removed,q.n quarantined_rows,
r.n-k.n-d.n-q.n reconciliation_difference
FROM (SELECT COUNT_BIG(*) n FROM raw.[pickup_tasks] WHERE _snapshot_id=@snapshot_id) r
CROSS JOIN (SELECT COUNT_BIG(*) n FROM stg.stg_pickup_tasks) k
CROSS JOIN (SELECT COUNT_BIG(*) n FROM transform.nrm_pickup_tasks WHERE _base_disposition='DUPLICATE') d
CROSS JOIN (SELECT COUNT_BIG(*) n FROM quarantine.rejected_rows WHERE source_table=N'pickup_tasks' AND _snapshot_id=@snapshot_id) q
UNION ALL
SELECT N'hub_events' source_table,r.n raw_rows,k.n retained_rows,d.n duplicates_removed,q.n quarantined_rows,
r.n-k.n-d.n-q.n reconciliation_difference
FROM (SELECT COUNT_BIG(*) n FROM raw.[hub_events] WHERE _snapshot_id=@snapshot_id) r
CROSS JOIN (SELECT COUNT_BIG(*) n FROM stg.stg_hub_events) k
CROSS JOIN (SELECT COUNT_BIG(*) n FROM transform.nrm_hub_events WHERE _base_disposition='DUPLICATE') d
CROSS JOIN (SELECT COUNT_BIG(*) n FROM quarantine.rejected_rows WHERE source_table=N'hub_events' AND _snapshot_id=@snapshot_id) q
UNION ALL
SELECT N'sort_tasks' source_table,r.n raw_rows,k.n retained_rows,d.n duplicates_removed,q.n quarantined_rows,
r.n-k.n-d.n-q.n reconciliation_difference
FROM (SELECT COUNT_BIG(*) n FROM raw.[sort_tasks] WHERE _snapshot_id=@snapshot_id) r
CROSS JOIN (SELECT COUNT_BIG(*) n FROM stg.stg_sort_tasks) k
CROSS JOIN (SELECT COUNT_BIG(*) n FROM transform.nrm_sort_tasks WHERE _base_disposition='DUPLICATE') d
CROSS JOIN (SELECT COUNT_BIG(*) n FROM quarantine.rejected_rows WHERE source_table=N'sort_tasks' AND _snapshot_id=@snapshot_id) q
UNION ALL
SELECT N'transfer_tasks' source_table,r.n raw_rows,k.n retained_rows,d.n duplicates_removed,q.n quarantined_rows,
r.n-k.n-d.n-q.n reconciliation_difference
FROM (SELECT COUNT_BIG(*) n FROM raw.[transfer_tasks] WHERE _snapshot_id=@snapshot_id) r
CROSS JOIN (SELECT COUNT_BIG(*) n FROM stg.stg_transfer_tasks) k
CROSS JOIN (SELECT COUNT_BIG(*) n FROM transform.nrm_transfer_tasks WHERE _base_disposition='DUPLICATE') d
CROSS JOIN (SELECT COUNT_BIG(*) n FROM quarantine.rejected_rows WHERE source_table=N'transfer_tasks' AND _snapshot_id=@snapshot_id) q
UNION ALL
SELECT N'delivery_tasks' source_table,r.n raw_rows,k.n retained_rows,d.n duplicates_removed,q.n quarantined_rows,
r.n-k.n-d.n-q.n reconciliation_difference
FROM (SELECT COUNT_BIG(*) n FROM raw.[delivery_tasks] WHERE _snapshot_id=@snapshot_id) r
CROSS JOIN (SELECT COUNT_BIG(*) n FROM stg.stg_delivery_tasks) k
CROSS JOIN (SELECT COUNT_BIG(*) n FROM transform.nrm_delivery_tasks WHERE _base_disposition='DUPLICATE') d
CROSS JOIN (SELECT COUNT_BIG(*) n FROM quarantine.rejected_rows WHERE source_table=N'delivery_tasks' AND _snapshot_id=@snapshot_id) q
UNION ALL
SELECT N'return_tasks' source_table,r.n raw_rows,k.n retained_rows,d.n duplicates_removed,q.n quarantined_rows,
r.n-k.n-d.n-q.n reconciliation_difference
FROM (SELECT COUNT_BIG(*) n FROM raw.[return_tasks] WHERE _snapshot_id=@snapshot_id) r
CROSS JOIN (SELECT COUNT_BIG(*) n FROM stg.stg_return_tasks) k
CROSS JOIN (SELECT COUNT_BIG(*) n FROM transform.nrm_return_tasks WHERE _base_disposition='DUPLICATE') d
CROSS JOIN (SELECT COUNT_BIG(*) n FROM quarantine.rejected_rows WHERE source_table=N'return_tasks' AND _snapshot_id=@snapshot_id) q;
SELECT source_table,error_code,action,COUNT_BIG(*) issue_count,COUNT(DISTINCT _raw_row_id) affected_records
FROM audit.dq_issue WHERE _snapshot_id=@snapshot_id GROUP BY source_table,error_code,action ORDER BY source_table,error_code;
SELECT * FROM audit.TransformRun WHERE run_id=@run_id;
-- An UNKNOWN_PRESENCE row must never be interpreted as a confirmed open warehouse visit.
SELECT source_table,error_code,scope_hub_id,geographic_scope,impact_state,COUNT_BIG(*) impact_rows
FROM audit.dq_impact GROUP BY source_table,error_code,scope_hub_id,geographic_scope,impact_state;
