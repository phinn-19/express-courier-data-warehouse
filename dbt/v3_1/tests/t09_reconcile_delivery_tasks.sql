SELECT N'delivery_tasks' source_table FROM (SELECT COUNT_BIG(*) n FROM {{ v31_snapshot_source('delivery_tasks') }} r) raw_count
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('stg_delivery_tasks') }}) kept
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('nrm_delivery_tasks') }} WHERE _base_disposition='DUPLICATE') dup
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('rejected_rows') }} WHERE source_table=N'delivery_tasks') quarantined
WHERE raw_count.n<>kept.n+dup.n+quarantined.n
