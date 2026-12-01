SELECT N'areas' source_table FROM (SELECT COUNT_BIG(*) n FROM {{ v31_snapshot_source('areas') }} r) raw_count
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('stg_areas') }}) kept
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('nrm_areas') }} WHERE _base_disposition='DUPLICATE') dup
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('rejected_rows') }} WHERE source_table=N'areas') quarantined
WHERE raw_count.n<>kept.n+dup.n+quarantined.n
