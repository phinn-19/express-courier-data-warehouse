SELECT N'transfer_tasks' source_table FROM (SELECT COUNT_BIG(*) n FROM {{ v31_snapshot_source('transfer_tasks') }} r) raw_count
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('stg_transfer_tasks') }}) kept
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('nrm_transfer_tasks') }} WHERE _base_disposition='DUPLICATE') dup
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('rejected_rows') }} WHERE source_table=N'transfer_tasks') quarantined
WHERE raw_count.n<>kept.n+dup.n+quarantined.n
