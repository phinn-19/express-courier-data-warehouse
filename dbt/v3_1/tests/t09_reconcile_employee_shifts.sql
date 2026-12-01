SELECT N'employee_shifts' source_table FROM (SELECT COUNT_BIG(*) n FROM {{ v31_snapshot_source('employee_shifts') }} r) raw_count
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('stg_employee_shifts') }}) kept
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('nrm_employee_shifts') }} WHERE _base_disposition='DUPLICATE') dup
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('rejected_rows') }} WHERE source_table=N'employee_shifts') quarantined
WHERE raw_count.n<>kept.n+dup.n+quarantined.n
