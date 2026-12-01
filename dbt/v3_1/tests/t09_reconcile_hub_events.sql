SELECT N'hub_events' source_table FROM (SELECT COUNT_BIG(*) n FROM {{ v31_snapshot_source('hub_events') }} r) raw_count
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('stg_hub_events') }}) kept
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('nrm_hub_events') }} WHERE _base_disposition='DUPLICATE') dup
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('rejected_rows') }} WHERE source_table=N'hub_events') quarantined
WHERE raw_count.n<>kept.n+dup.n+quarantined.n
