SELECT N'pickup_tasks' source_table FROM (SELECT COUNT_BIG(*) n FROM {{ v31_snapshot_source('pickup_tasks') }} r) raw_count
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('stg_pickup_tasks') }}) kept
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('nrm_pickup_tasks') }} WHERE _base_disposition='DUPLICATE') dup
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('rejected_rows') }} WHERE source_table=N'pickup_tasks') quarantined
WHERE raw_count.n<>kept.n+dup.n+quarantined.n
