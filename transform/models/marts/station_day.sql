-- TEMPLATE: turn this on after stg_bacteria_results works (Dec 16).
-- One row per station per sampling day: the label plus every driver.
-- This is the table the model trains on in week 2.
{{ config(enabled=false) }}

select
    b.station_id,
    b.sample_date,
    b.method,
    b.result_value,
    b.exceeds_standard,
    d.* exclude (date)
from {{ ref('stg_bacteria_results') }} b
left join {{ ref('daily_drivers') }} d
    on d.date = b.sample_date
