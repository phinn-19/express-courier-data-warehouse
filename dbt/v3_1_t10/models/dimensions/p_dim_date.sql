{{ config(materialized='table', schema='transform', pre_hook=v31_t10_binding(), as_columnstore=false) }}
WITH digits AS (SELECT n FROM (VALUES (0),(1),(2),(3),(4),(5),(6),(7),(8),(9)) d(n)),
calendar AS (SELECT CONVERT(date,DATEADD(day,a.n+10*b.n+100*c.n+1000*d.n,CONVERT(date,'20240101',112))) full_date
 FROM digits a CROSS JOIN digits b CROSS JOIN digits c CROSS JOIN digits d
 WHERE a.n+10*b.n+100*c.n+1000*d.n<DATEDIFF(day,CONVERT(date,'20240101',112),CONVERT(date,'20270101',112))),
weeks AS (SELECT full_date,DATEADD(day,-(DATEDIFF(day,CONVERT(date,'19000101',112),full_date)%7),full_date) week_start FROM calendar)
SELECT CONVERT(int,CONVERT(char(8),full_date,112)) date_key,full_date,DAY(full_date) [day],MONTH(full_date) [month],DATEPART(quarter,full_date) [quarter],YEAR(full_date) calendar_year,
 YEAR(DATEADD(day,3,week_start)) iso_year,DATEPART(iso_week,full_date) iso_week,week_start,
 CASE WHEN week_start>=CONVERT(date,'20240101',112) AND DATEADD(day,6,week_start)<CONVERT(date,'20260101',112) THEN 1 ELSE 0 END is_full_observed_week,
 CASE WHEN full_date<CONVERT(date,'20260101',112) THEN 1 ELSE 0 END is_observed_day FROM weeks
