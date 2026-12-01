{{ config(materialized='table', schema='transform', pre_hook=v31_t10_binding(), as_columnstore=false) }}
SELECT t.area_id,CASE WHEN t._q_area_name='VALID' THEN t.area_name END area_name,CASE WHEN t._q_city_id='VALID' THEN t.city_id END city_id,CASE WHEN c._q_city_name='VALID' THEN c.city_name END city_name,CASE WHEN t._q_hub_id='VALID' THEN t.hub_id END assigned_hub_id,CASE WHEN h._q_hub_name='VALID' THEN h.hub_name END assigned_hub_name
FROM {{ source('v31_t10_stg', 'areas') }} t LEFT JOIN {{ source('v31_t10_stg', 'cities') }} c ON t.city_id=c.city_id AND t._q_city_id='VALID' AND c._q_city_id='VALID'
LEFT JOIN {{ source('v31_t10_stg', 'hubs') }} h ON t.hub_id=h.hub_id AND t._q_hub_id='VALID' AND h._q_hub_id='VALID'
WHERE t._q_area_id='VALID' AND t.area_id IS NOT NULL
