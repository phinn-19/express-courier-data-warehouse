WITH future_tasks AS (
    SELECT task_type, COUNT_BIG(*) AS n
    FROM {{ ref('p_fact_task') }}
    WHERE ready_at_effective >= CONVERT(date,'20260101',112)
    GROUP BY task_type
),
expected AS (
    SELECT task_type, n
    FROM (VALUES
        (N'SORT', 58),
        (N'DELIVERY', 33),
        (N'RETURN', 9),
        (N'TRANSFER', 5)
    ) v(task_type,n)
)
SELECT
    COALESCE(a.task_type,e.task_type) AS task_type,
    a.n AS actual_count,
    e.n AS expected_count
FROM future_tasks a
FULL OUTER JOIN expected e
    ON a.task_type COLLATE Latin1_General_100_BIN2
     = e.task_type COLLATE Latin1_General_100_BIN2
WHERE a.n IS NULL
   OR e.n IS NULL
   OR a.n <> e.n
