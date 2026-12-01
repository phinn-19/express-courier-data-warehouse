SELECT N'sort_tasks' source_table FROM (SELECT COUNT_BIG(*) n FROM {{ v31_snapshot_source('sort_tasks') }} r) raw_count
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('stg_sort_tasks') }}) kept
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('nrm_sort_tasks') }} WHERE _base_disposition='DUPLICATE') dup
CROSS JOIN (SELECT COUNT_BIG(*) n FROM {{ ref('rejected_rows') }} WHERE source_table=N'sort_tasks') quarantined
WHERE raw_count.n<>kept.n+dup.n+quarantined.n
