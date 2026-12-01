SELECT N'hubs' source_table FROM (SELECT COUNT_BIG(*) n FROM {{ v31_snapshot_source('hubs') }} r) raw_count
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('stg_hubs') }}) kept
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('nrm_hubs') }} WHERE _base_disposition='DUPLICATE') dup
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('rejected_rows') }} WHERE source_table=N'hubs') quarantined
WHERE raw_count.n<>kept.n+dup.n+quarantined.n
