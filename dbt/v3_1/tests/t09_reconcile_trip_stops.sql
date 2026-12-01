SELECT N'trip_stops' source_table FROM (SELECT COUNT_BIG(*) n FROM {{ v31_snapshot_source('trip_stops') }} r) raw_count
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('stg_trip_stops') }}) kept
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('nrm_trip_stops') }} WHERE _base_disposition='DUPLICATE') dup
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('rejected_rows') }} WHERE source_table=N'trip_stops') quarantined
WHERE raw_count.n<>kept.n+dup.n+quarantined.n
