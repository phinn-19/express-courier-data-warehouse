{{ config(materialized='table', schema='transform', pre_hook=v31_t10_binding(), as_columnstore=false) }}
SELECT t.hub_id,CASE WHEN t._q_hub_name='VALID' THEN t.hub_name END hub_name,CASE WHEN t._q_city_id='VALID' THEN t.city_id END city_id,CASE WHEN c._q_city_name='VALID' THEN c.city_name END city_name
FROM {{ source('v31_t10_stg', 'hubs') }} t LEFT JOIN {{ source('v31_t10_stg', 'cities') }} c ON t.city_id=c.city_id AND t._q_city_id='VALID' AND c._q_city_id='VALID'
WHERE t._q_hub_id='VALID' AND t.hub_id IS NOT NULL
