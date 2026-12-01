SELECT * FROM {{ ref('p_dim_shift_status') }} WHERE ([shift_status_code]=N'UNKNOWN') OR ([shift_status_code]=N'N/A')
