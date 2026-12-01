SELECT N'hub_daily_capacity' source_table FROM (SELECT COUNT_BIG(*) n FROM {{ v31_snapshot_source('hub_daily_capacity') }} r) raw_count
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('stg_hub_daily_capacity') }}) kept
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('nrm_hub_daily_capacity') }} WHERE _base_disposition='DUPLICATE') dup
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('rejected_rows') }} WHERE source_table=N'hub_daily_capacity') quarantined
WHERE raw_count.n<>kept.n+dup.n+quarantined.n
