WITH fixture AS (
SELECT * FROM (VALUES (1,N'A',N'one','QUARANTINED'),(2,N'A',N'one','DUPLICATE'),
(3,N'A',N'two','QUARANTINED'),(4,NULL,N'no identity','QUARANTINED'),
(5,N'B',N'valid','KEEP'),(6,N'C',N'equal','KEEP'),(7,N'C',N'equal','DUPLICATE')) f(_raw_row_id,id,payload,expected)),
lexical AS (SELECT *,HASHBYTES('SHA2_256',CONCAT(id,N'|',payload)) fingerprint FROM fixture),
dedup AS (SELECT *,ROW_NUMBER() OVER(PARTITION BY fingerprint ORDER BY _raw_row_id) _duplicate_rank FROM lexical),
keyed AS (SELECT *,SUM(CASE WHEN _duplicate_rank=1 THEN 1 ELSE 0 END) OVER(PARTITION BY id) _key_versions FROM dedup),
classified AS (SELECT n.*,{{ v31_disposition(['id']) }} actual FROM keyed n)
SELECT * FROM classified WHERE actual<>expected
