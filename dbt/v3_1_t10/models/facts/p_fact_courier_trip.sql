{{ config(materialized='table', schema='transform', pre_hook=v31_t10_binding(), as_columnstore=false) }}
WITH tasks AS (
 SELECT scope_trip_id trip_id,COUNT_BIG(*) n,COUNT(DISTINCT shipment_id) parcels,SUM(CASE WHEN completed_task_count=1 AND trip_link_valid_count=1 THEN 0 ELSE 1 END) bad
 FROM dw.fact_task WHERE scope_trip_id IS NOT NULL GROUP BY scope_trip_id
), stops AS (
 SELECT trip_id,COUNT(*) n,SUM(CASE WHEN _q_trip_id='VALID' AND _q_location_type='VALID' AND _q_stop_sequence='VALID' AND (location_type='HUB' AND _q_hub_id='VALID' OR location_type='AREA' AND _q_area_id='VALID') THEN 0 ELSE 1 END) bad
 FROM stg.stg_trip_stops GROUP BY trip_id
), b AS (
 SELECT t.trip_id,t.shift_id,t.trip_type,t.base_hub_id,t.destination_hub_id,t.area_id,t.employee_id,t.parcel_limit,
 CASE WHEN t._q_start_at='VALID' THEN t.start_at END start_at,CASE WHEN t._q_end_at='VALID' THEN t.end_at END end_at,
 CASE WHEN t._q_shift_id='VALID' AND t._q_employee_id='VALID' AND s._q_employee_id='VALID' AND s._q_work_date='VALID' AND s._q_actual_start_at='VALID' AND s._q_actual_end_at='VALID' AND s.shift_status='WORKED' AND s.employee_id=t.employee_id AND s.hub_id=t.base_hub_id AND s.role=t.trip_type AND t.start_at>=s.actual_start_at AND t.end_at<=s.actual_end_at THEN 1 ELSE 0 END staff_link_valid_count,
 CASE WHEN t._q_trip_id='VALID' AND t._q_trip_type='VALID' AND t._q_base_hub_id='VALID' AND t._q_parcel_limit='VALID' AND t.parcel_limit>0 AND (t.trip_type<>'TRANSFER' OR t._q_destination_hub_id='VALID') AND a.n>0 AND a.bad=0 AND a.parcels=a.n AND a.parcels<=t.parcel_limit THEN 1 ELSE 0 END parcel_link_valid_count,
 CASE WHEN t._q_shift_id='VALID' AND s._q_work_date='VALID' THEN s.work_date END shift_date,
 CASE WHEN t._q_parcel_limit='VALID' THEN t.parcel_limit END valid_limit,
 CASE WHEN t._q_area_id='VALID' AND z.n>0 AND z.bad=0 THEN t.area_id END valid_area,
 CASE WHEN t._q_base_hub_id='VALID' THEN t.base_hub_id END valid_hub,
 CASE WHEN t._q_destination_hub_id='VALID' THEN t.destination_hub_id END valid_destination,
 a.parcels,CASE WHEN z.n>0 AND z.bad=0 THEN z.n END stop_count
 FROM stg.stg_courier_trips t LEFT JOIN tasks a ON t.trip_id COLLATE Latin1_General_100_BIN2=a.trip_id COLLATE Latin1_General_100_BIN2 LEFT JOIN stops z ON z.trip_id=t.trip_id
 LEFT JOIN stg.stg_employee_shifts s ON s.shift_id=t.shift_id
)
SELECT b.trip_id AS [trip_id],
 b.shift_id AS [shift_id],
 COALESCE(d_trip_start.date_key,-1) AS [trip_start_date_key],
 COALESCE(d_trip_end.date_key,-1) AS [trip_end_date_key],
 COALESCE(d_shift.date_key,-1) AS [shift_date_key],
 COALESCE(h.hub_key,-1) AS [base_hub_key],
 CASE WHEN b.trip_type<>'TRANSFER' THEN -2 ELSE COALESCE(dh.hub_key,-1) END AS [destination_hub_key],
 CASE WHEN b.trip_type='TRANSFER' THEN -2 ELSE COALESCE(ar.area_key,-1) END AS [area_key],
 CASE WHEN b.staff_link_valid_count=1 THEN COALESCE(e.employee_key,-1) ELSE -1 END AS [employee_key],
 COALESCE(r.role_key,-1) AS [role_key],
 COALESCE(tt.trip_type_key,-1) AS [trip_type_key],
 b.start_at AS [start_at],
 b.end_at AS [end_at],
 b.trip_type AS [trip_type],
 1 AS [trip_count],
 CASE WHEN b.trip_type='TRANSFER' THEN 1 ELSE 0 END AS [transfer_trip_count],
 CASE WHEN b.end_at>=b.start_at THEN 1 ELSE 0 END AS [valid_trip_duration_count],
 CASE WHEN b.trip_type IN ('PICKUP','DELIVERY') AND b.parcel_link_valid_count=1 THEN b.parcels END AS [served_parcel_count],
 CASE WHEN b.trip_type='TRANSFER' AND b.parcel_link_valid_count=1 THEN b.parcels END AS [loaded_parcel_count],
 CASE WHEN b.trip_type='TRANSFER' THEN b.valid_limit END AS [parcel_capacity_count],
 CASE WHEN b.trip_type='TRANSFER' AND b.parcel_link_valid_count=1 THEN 1 ELSE 0 END AS [valid_load_trip_count],
 b.stop_count AS [stop_count],
 b.staff_link_valid_count AS [staff_link_valid_count],
 b.parcel_link_valid_count AS [parcel_link_valid_count],
 CASE WHEN b.end_at>=b.start_at THEN CONVERT(decimal(18,4),DATEDIFF_BIG(second,b.start_at,b.end_at)/60.0) END AS [trip_duration_minutes]
FROM b
LEFT JOIN dw.dim_hub h ON h.hub_id COLLATE Latin1_General_100_BIN2=b.valid_hub COLLATE Latin1_General_100_BIN2 AND h.hub_key>0
LEFT JOIN dw.dim_hub dh ON dh.hub_id COLLATE Latin1_General_100_BIN2=b.valid_destination COLLATE Latin1_General_100_BIN2 AND dh.hub_key>0
LEFT JOIN dw.dim_area ar ON ar.area_id COLLATE Latin1_General_100_BIN2=b.valid_area COLLATE Latin1_General_100_BIN2 AND ar.area_key>0
LEFT JOIN dw.dim_employee e ON e.employee_id COLLATE Latin1_General_100_BIN2=b.employee_id COLLATE Latin1_General_100_BIN2 AND e.employee_key>0
LEFT JOIN dw.dim_role r ON r.role_code COLLATE Latin1_General_100_BIN2=b.trip_type COLLATE Latin1_General_100_BIN2 AND r.role_key>0
LEFT JOIN dw.dim_trip_type tt ON tt.trip_type_code COLLATE Latin1_General_100_BIN2=b.trip_type COLLATE Latin1_General_100_BIN2 AND tt.trip_type_key>0
LEFT JOIN dw.dim_date d_trip_start ON d_trip_start.full_date=CONVERT(date,b.start_at)
LEFT JOIN dw.dim_date d_trip_end ON d_trip_end.full_date=CONVERT(date,b.end_at)
LEFT JOIN dw.dim_date d_shift ON d_shift.full_date=CONVERT(date,b.shift_date)
