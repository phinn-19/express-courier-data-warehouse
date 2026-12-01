SELECT N'cities' source_table FROM (SELECT COUNT_BIG(*) n FROM {{ v31_snapshot_source('cities') }} r) raw_count
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('stg_cities') }}) kept
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('nrm_cities') }} WHERE _base_disposition='DUPLICATE') dup
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('rejected_rows') }} WHERE source_table=N'cities') quarantined
WHERE raw_count.n<>kept.n+dup.n+quarantined.n
