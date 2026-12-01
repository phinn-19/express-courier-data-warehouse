-- Execute only through run_dimensions.py in a guarded transaction.
IF NOT EXISTS(SELECT 1 FROM dw.dim_date WHERE [date_key]=-1)
BEGIN
 INSERT dw.dim_date ([date_key],[full_date],[day],[month],[quarter],[calendar_year],[iso_year],[iso_week],[week_start],[is_full_observed_week],[is_observed_day]) VALUES (-1,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,0,0);
END;

IF NOT EXISTS(SELECT 1 FROM dw.dim_date WHERE [date_key]=-2)
BEGIN
 INSERT dw.dim_date ([date_key],[full_date],[day],[month],[quarter],[calendar_year],[iso_year],[iso_week],[week_start],[is_full_observed_week],[is_observed_day]) VALUES (-2,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,0,0);
END;

UPDATE d SET [full_date]=s.[full_date],[day]=s.[day],[month]=s.[month],[quarter]=s.[quarter],[calendar_year]=s.[calendar_year],[iso_year]=s.[iso_year],[iso_week]=s.[iso_week],[week_start]=s.[week_start],[is_full_observed_week]=s.[is_full_observed_week],[is_observed_day]=s.[is_observed_day] FROM dw.dim_date d JOIN transform.p_dim_date s ON d.[date_key]=s.[date_key] WHERE d.[date_key]>0;

INSERT dw.dim_date ([date_key],[full_date],[day],[month],[quarter],[calendar_year],[iso_year],[iso_week],[week_start],[is_full_observed_week],[is_observed_day]) SELECT s.[date_key],s.[full_date],s.[day],s.[month],s.[quarter],s.[calendar_year],s.[iso_year],s.[iso_week],s.[week_start],s.[is_full_observed_week],s.[is_observed_day] FROM transform.p_dim_date s WHERE NOT EXISTS(SELECT 1 FROM dw.dim_date d WHERE d.[date_key]=s.[date_key]);

IF NOT EXISTS(SELECT 1 FROM dw.dim_hub WHERE [hub_key]=-1)
BEGIN
 SET IDENTITY_INSERT dw.dim_hub ON;
 INSERT dw.dim_hub ([hub_key],[hub_id],[hub_name],[city_id],[city_name]) VALUES (-1,N'UNKNOWN',NULL,NULL,NULL);
 SET IDENTITY_INSERT dw.dim_hub OFF;
END;

IF NOT EXISTS(SELECT 1 FROM dw.dim_hub WHERE [hub_key]=-2)
BEGIN
 SET IDENTITY_INSERT dw.dim_hub ON;
 INSERT dw.dim_hub ([hub_key],[hub_id],[hub_name],[city_id],[city_name]) VALUES (-2,N'N/A',NULL,NULL,NULL);
 SET IDENTITY_INSERT dw.dim_hub OFF;
END;

UPDATE d SET [hub_name]=s.[hub_name],[city_id]=s.[city_id],[city_name]=s.[city_name] FROM dw.dim_hub d JOIN transform.p_dim_hub s ON d.[hub_id] COLLATE Latin1_General_100_BIN2 = s.[hub_id] COLLATE Latin1_General_100_BIN2 WHERE d.[hub_key]>0;

INSERT dw.dim_hub ([hub_id],[hub_name],[city_id],[city_name]) SELECT s.[hub_id],s.[hub_name],s.[city_id],s.[city_name] FROM transform.p_dim_hub s WHERE NOT EXISTS(SELECT 1 FROM dw.dim_hub d WHERE d.[hub_id] COLLATE Latin1_General_100_BIN2 = s.[hub_id] COLLATE Latin1_General_100_BIN2);

IF NOT EXISTS(SELECT 1 FROM dw.dim_area WHERE [area_key]=-1)
BEGIN
 SET IDENTITY_INSERT dw.dim_area ON;
 INSERT dw.dim_area ([area_key],[area_id],[area_name],[city_id],[city_name],[assigned_hub_id],[assigned_hub_name]) VALUES (-1,N'UNKNOWN',NULL,NULL,NULL,NULL,NULL);
 SET IDENTITY_INSERT dw.dim_area OFF;
END;

IF NOT EXISTS(SELECT 1 FROM dw.dim_area WHERE [area_key]=-2)
BEGIN
 SET IDENTITY_INSERT dw.dim_area ON;
 INSERT dw.dim_area ([area_key],[area_id],[area_name],[city_id],[city_name],[assigned_hub_id],[assigned_hub_name]) VALUES (-2,N'N/A',NULL,NULL,NULL,NULL,NULL);
 SET IDENTITY_INSERT dw.dim_area OFF;
END;

UPDATE d SET [area_name]=s.[area_name],[city_id]=s.[city_id],[city_name]=s.[city_name],[assigned_hub_id]=s.[assigned_hub_id],[assigned_hub_name]=s.[assigned_hub_name] FROM dw.dim_area d JOIN transform.p_dim_area s ON d.[area_id] COLLATE Latin1_General_100_BIN2 = s.[area_id] COLLATE Latin1_General_100_BIN2 WHERE d.[area_key]>0;

INSERT dw.dim_area ([area_id],[area_name],[city_id],[city_name],[assigned_hub_id],[assigned_hub_name]) SELECT s.[area_id],s.[area_name],s.[city_id],s.[city_name],s.[assigned_hub_id],s.[assigned_hub_name] FROM transform.p_dim_area s WHERE NOT EXISTS(SELECT 1 FROM dw.dim_area d WHERE d.[area_id] COLLATE Latin1_General_100_BIN2 = s.[area_id] COLLATE Latin1_General_100_BIN2);

IF NOT EXISTS(SELECT 1 FROM dw.dim_service WHERE [service_key]=-1)
BEGIN
 SET IDENTITY_INSERT dw.dim_service ON;
 INSERT dw.dim_service ([service_key],[service_id],[service_name],[sla_hours],[pickup_target_hours]) VALUES (-1,N'UNKNOWN',NULL,NULL,NULL);
 SET IDENTITY_INSERT dw.dim_service OFF;
END;

IF NOT EXISTS(SELECT 1 FROM dw.dim_service WHERE [service_key]=-2)
BEGIN
 SET IDENTITY_INSERT dw.dim_service ON;
 INSERT dw.dim_service ([service_key],[service_id],[service_name],[sla_hours],[pickup_target_hours]) VALUES (-2,N'N/A',NULL,NULL,NULL);
 SET IDENTITY_INSERT dw.dim_service OFF;
END;

UPDATE d SET [service_name]=s.[service_name],[sla_hours]=s.[sla_hours],[pickup_target_hours]=s.[pickup_target_hours] FROM dw.dim_service d JOIN transform.p_dim_service s ON d.[service_id] COLLATE Latin1_General_100_BIN2 = s.[service_id] COLLATE Latin1_General_100_BIN2 WHERE d.[service_key]>0;

INSERT dw.dim_service ([service_id],[service_name],[sla_hours],[pickup_target_hours]) SELECT s.[service_id],s.[service_name],s.[sla_hours],s.[pickup_target_hours] FROM transform.p_dim_service s WHERE NOT EXISTS(SELECT 1 FROM dw.dim_service d WHERE d.[service_id] COLLATE Latin1_General_100_BIN2 = s.[service_id] COLLATE Latin1_General_100_BIN2);

IF NOT EXISTS(SELECT 1 FROM dw.dim_employee WHERE [employee_key]=-1)
BEGIN
 SET IDENTITY_INSERT dw.dim_employee ON;
 INSERT dw.dim_employee ([employee_key],[employee_id],[contract_type],[hire_date],[home_hub_id],[declared_role]) VALUES (-1,N'UNKNOWN',NULL,NULL,NULL,NULL);
 SET IDENTITY_INSERT dw.dim_employee OFF;
END;

IF NOT EXISTS(SELECT 1 FROM dw.dim_employee WHERE [employee_key]=-2)
BEGIN
 SET IDENTITY_INSERT dw.dim_employee ON;
 INSERT dw.dim_employee ([employee_key],[employee_id],[contract_type],[hire_date],[home_hub_id],[declared_role]) VALUES (-2,N'N/A',NULL,NULL,NULL,NULL);
 SET IDENTITY_INSERT dw.dim_employee OFF;
END;

UPDATE d SET [contract_type]=s.[contract_type],[hire_date]=s.[hire_date],[home_hub_id]=s.[home_hub_id],[declared_role]=s.[declared_role] FROM dw.dim_employee d JOIN transform.p_dim_employee s ON d.[employee_id] COLLATE Latin1_General_100_BIN2 = s.[employee_id] COLLATE Latin1_General_100_BIN2 WHERE d.[employee_key]>0;

INSERT dw.dim_employee ([employee_id],[contract_type],[hire_date],[home_hub_id],[declared_role]) SELECT s.[employee_id],s.[contract_type],s.[hire_date],s.[home_hub_id],s.[declared_role] FROM transform.p_dim_employee s WHERE NOT EXISTS(SELECT 1 FROM dw.dim_employee d WHERE d.[employee_id] COLLATE Latin1_General_100_BIN2 = s.[employee_id] COLLATE Latin1_General_100_BIN2);

IF NOT EXISTS(SELECT 1 FROM dw.dim_role WHERE [role_key]=-1)
BEGIN
 SET IDENTITY_INSERT dw.dim_role ON;
 INSERT dw.dim_role ([role_key],[role_code]) VALUES (-1,N'UNKNOWN');
 SET IDENTITY_INSERT dw.dim_role OFF;
END;

IF NOT EXISTS(SELECT 1 FROM dw.dim_role WHERE [role_key]=-2)
BEGIN
 SET IDENTITY_INSERT dw.dim_role ON;
 INSERT dw.dim_role ([role_key],[role_code]) VALUES (-2,N'N/A');
 SET IDENTITY_INSERT dw.dim_role OFF;
END;

INSERT dw.dim_role ([role_code]) SELECT s.[role_code] FROM transform.p_dim_role s WHERE NOT EXISTS(SELECT 1 FROM dw.dim_role d WHERE d.[role_code] COLLATE Latin1_General_100_BIN2 = s.[role_code] COLLATE Latin1_General_100_BIN2);

IF NOT EXISTS(SELECT 1 FROM dw.dim_task_type WHERE [task_type_key]=-1)
BEGIN
 SET IDENTITY_INSERT dw.dim_task_type ON;
 INSERT dw.dim_task_type ([task_type_key],[task_type_code]) VALUES (-1,N'UNKNOWN');
 SET IDENTITY_INSERT dw.dim_task_type OFF;
END;

IF NOT EXISTS(SELECT 1 FROM dw.dim_task_type WHERE [task_type_key]=-2)
BEGIN
 SET IDENTITY_INSERT dw.dim_task_type ON;
 INSERT dw.dim_task_type ([task_type_key],[task_type_code]) VALUES (-2,N'N/A');
 SET IDENTITY_INSERT dw.dim_task_type OFF;
END;

INSERT dw.dim_task_type ([task_type_code]) SELECT s.[task_type_code] FROM transform.p_dim_task_type s WHERE NOT EXISTS(SELECT 1 FROM dw.dim_task_type d WHERE d.[task_type_code] COLLATE Latin1_General_100_BIN2 = s.[task_type_code] COLLATE Latin1_General_100_BIN2);

IF NOT EXISTS(SELECT 1 FROM dw.dim_shipment_status WHERE [shipment_status_key]=-1)
BEGIN
 SET IDENTITY_INSERT dw.dim_shipment_status ON;
 INSERT dw.dim_shipment_status ([shipment_status_key],[status_code]) VALUES (-1,N'UNKNOWN');
 SET IDENTITY_INSERT dw.dim_shipment_status OFF;
END;

IF NOT EXISTS(SELECT 1 FROM dw.dim_shipment_status WHERE [shipment_status_key]=-2)
BEGIN
 SET IDENTITY_INSERT dw.dim_shipment_status ON;
 INSERT dw.dim_shipment_status ([shipment_status_key],[status_code]) VALUES (-2,N'N/A');
 SET IDENTITY_INSERT dw.dim_shipment_status OFF;
END;

INSERT dw.dim_shipment_status ([status_code]) SELECT s.[status_code] FROM transform.p_dim_shipment_status s WHERE NOT EXISTS(SELECT 1 FROM dw.dim_shipment_status d WHERE d.[status_code] COLLATE Latin1_General_100_BIN2 = s.[status_code] COLLATE Latin1_General_100_BIN2);

IF NOT EXISTS(SELECT 1 FROM dw.dim_trip_type WHERE [trip_type_key]=-1)
BEGIN
 SET IDENTITY_INSERT dw.dim_trip_type ON;
 INSERT dw.dim_trip_type ([trip_type_key],[trip_type_code]) VALUES (-1,N'UNKNOWN');
 SET IDENTITY_INSERT dw.dim_trip_type OFF;
END;

IF NOT EXISTS(SELECT 1 FROM dw.dim_trip_type WHERE [trip_type_key]=-2)
BEGIN
 SET IDENTITY_INSERT dw.dim_trip_type ON;
 INSERT dw.dim_trip_type ([trip_type_key],[trip_type_code]) VALUES (-2,N'N/A');
 SET IDENTITY_INSERT dw.dim_trip_type OFF;
END;

INSERT dw.dim_trip_type ([trip_type_code]) SELECT s.[trip_type_code] FROM transform.p_dim_trip_type s WHERE NOT EXISTS(SELECT 1 FROM dw.dim_trip_type d WHERE d.[trip_type_code] COLLATE Latin1_General_100_BIN2 = s.[trip_type_code] COLLATE Latin1_General_100_BIN2);

IF NOT EXISTS(SELECT 1 FROM dw.dim_shift_status WHERE [shift_status_key]=-1)
BEGIN
 SET IDENTITY_INSERT dw.dim_shift_status ON;
 INSERT dw.dim_shift_status ([shift_status_key],[shift_status_code]) VALUES (-1,N'UNKNOWN');
 SET IDENTITY_INSERT dw.dim_shift_status OFF;
END;

IF NOT EXISTS(SELECT 1 FROM dw.dim_shift_status WHERE [shift_status_key]=-2)
BEGIN
 SET IDENTITY_INSERT dw.dim_shift_status ON;
 INSERT dw.dim_shift_status ([shift_status_key],[shift_status_code]) VALUES (-2,N'N/A');
 SET IDENTITY_INSERT dw.dim_shift_status OFF;
END;

INSERT dw.dim_shift_status ([shift_status_code]) SELECT s.[shift_status_code] FROM transform.p_dim_shift_status s WHERE NOT EXISTS(SELECT 1 FROM dw.dim_shift_status d WHERE d.[shift_status_code] COLLATE Latin1_General_100_BIN2 = s.[shift_status_code] COLLATE Latin1_General_100_BIN2);

IF NOT EXISTS(SELECT 1 FROM dw.dim_visit_type WHERE [visit_type_key]=-1)
BEGIN
 SET IDENTITY_INSERT dw.dim_visit_type ON;
 INSERT dw.dim_visit_type ([visit_type_key],[visit_type_code],[requires_sorting]) VALUES (-1,N'UNKNOWN',NULL);
 SET IDENTITY_INSERT dw.dim_visit_type OFF;
END;

IF NOT EXISTS(SELECT 1 FROM dw.dim_visit_type WHERE [visit_type_key]=-2)
BEGIN
 SET IDENTITY_INSERT dw.dim_visit_type ON;
 INSERT dw.dim_visit_type ([visit_type_key],[visit_type_code],[requires_sorting]) VALUES (-2,N'N/A',NULL);
 SET IDENTITY_INSERT dw.dim_visit_type OFF;
END;

UPDATE d SET [requires_sorting]=s.[requires_sorting] FROM dw.dim_visit_type d JOIN transform.p_dim_visit_type s ON d.[visit_type_code] COLLATE Latin1_General_100_BIN2 = s.[visit_type_code] COLLATE Latin1_General_100_BIN2 WHERE d.[visit_type_key]>0;

INSERT dw.dim_visit_type ([visit_type_code],[requires_sorting]) SELECT s.[visit_type_code],s.[requires_sorting] FROM transform.p_dim_visit_type s WHERE NOT EXISTS(SELECT 1 FROM dw.dim_visit_type d WHERE d.[visit_type_code] COLLATE Latin1_General_100_BIN2 = s.[visit_type_code] COLLATE Latin1_General_100_BIN2);

IF NOT EXISTS(SELECT 1 FROM dw.dim_task_state WHERE [task_state_key]=-1)
BEGIN
 SET IDENTITY_INSERT dw.dim_task_state ON;
 INSERT dw.dim_task_state ([task_state_key],[task_status],[delivery_outcome],[failure_reason],[return_reason],[transfer_direction]) VALUES (-1,N'UNKNOWN',N'UNKNOWN',N'UNKNOWN',N'UNKNOWN',N'UNKNOWN');
 SET IDENTITY_INSERT dw.dim_task_state OFF;
END;

IF NOT EXISTS(SELECT 1 FROM dw.dim_task_state WHERE [task_state_key]=-2)
BEGIN
 SET IDENTITY_INSERT dw.dim_task_state ON;
 INSERT dw.dim_task_state ([task_state_key],[task_status],[delivery_outcome],[failure_reason],[return_reason],[transfer_direction]) VALUES (-2,N'N/A',N'N/A',N'N/A',N'N/A',N'N/A');
 SET IDENTITY_INSERT dw.dim_task_state OFF;
END;

INSERT dw.dim_task_state ([task_status],[delivery_outcome],[failure_reason],[return_reason],[transfer_direction]) SELECT s.[task_status],s.[delivery_outcome],s.[failure_reason],s.[return_reason],s.[transfer_direction] FROM transform.p_dim_task_state s WHERE NOT EXISTS(SELECT 1 FROM dw.dim_task_state d WHERE d.[task_status] COLLATE Latin1_General_100_BIN2 = s.[task_status] COLLATE Latin1_General_100_BIN2 AND d.[delivery_outcome] COLLATE Latin1_General_100_BIN2 = s.[delivery_outcome] COLLATE Latin1_General_100_BIN2 AND d.[failure_reason] COLLATE Latin1_General_100_BIN2 = s.[failure_reason] COLLATE Latin1_General_100_BIN2 AND d.[return_reason] COLLATE Latin1_General_100_BIN2 = s.[return_reason] COLLATE Latin1_General_100_BIN2 AND d.[transfer_direction] COLLATE Latin1_General_100_BIN2 = s.[transfer_direction] COLLATE Latin1_General_100_BIN2);
