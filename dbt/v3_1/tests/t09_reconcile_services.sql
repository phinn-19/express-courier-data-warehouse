SELECT N'services' source_table FROM (SELECT COUNT_BIG(*) n FROM {{ v31_snapshot_source('services') }} r) raw_count
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('stg_services') }}) kept
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('nrm_services') }} WHERE _base_disposition='DUPLICATE') dup
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('rejected_rows') }} WHERE source_table=N'services') quarantined
WHERE raw_count.n<>kept.n+dup.n+quarantined.n
