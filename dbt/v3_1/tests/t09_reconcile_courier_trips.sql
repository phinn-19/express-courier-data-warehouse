SELECT N'courier_trips' source_table FROM (SELECT COUNT_BIG(*) n FROM {{ v31_snapshot_source('courier_trips') }} r) raw_count
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('stg_courier_trips') }}) kept
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('nrm_courier_trips') }} WHERE _base_disposition='DUPLICATE') dup
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('rejected_rows') }} WHERE source_table=N'courier_trips') quarantined
WHERE raw_count.n<>kept.n+dup.n+quarantined.n
