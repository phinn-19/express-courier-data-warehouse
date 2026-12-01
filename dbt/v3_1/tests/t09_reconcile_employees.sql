SELECT N'employees' source_table FROM (SELECT COUNT_BIG(*) n FROM {{ v31_snapshot_source('employees') }} r) raw_count
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('stg_employees') }}) kept
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('nrm_employees') }} WHERE _base_disposition='DUPLICATE') dup
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('rejected_rows') }} WHERE source_table=N'employees') quarantined
WHERE raw_count.n<>kept.n+dup.n+quarantined.n
