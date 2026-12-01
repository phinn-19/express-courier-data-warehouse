WITH samples AS (
SELECT N' tÊn  kHU vỰc 1 ' raw_value,N'Tên Khu Vực 1' expected
UNION ALL SELECT N'Khu Vực 2',N'Khu Vực 2'
UNION ALL SELECT NULL,NULL), parsed AS (
SELECT *,{{ v31_area_name('raw_value') }} actual FROM samples)
SELECT * FROM parsed WHERE actual<>expected COLLATE Latin1_General_100_BIN2
OR (actual IS NULL AND expected IS NOT NULL) OR (actual IS NOT NULL AND expected IS NULL)
