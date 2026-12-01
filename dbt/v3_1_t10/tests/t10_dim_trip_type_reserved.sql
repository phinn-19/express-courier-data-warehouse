SELECT * FROM {{ ref('p_dim_trip_type') }} WHERE ([trip_type_code]=N'UNKNOWN') OR ([trip_type_code]=N'N/A')
