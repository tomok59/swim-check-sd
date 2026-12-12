-- One row per day: rain and wind at the Tijuana River mouth.
select
    cast(date as date)                 as date,
    cast(precip_mm as double)          as precip_mm,
    cast(wind_speed_max_kmh as double) as wind_speed_max_kmh,
    cast(wind_dir_deg as double)       as wind_dir_deg,
    kind                               as rain_source   -- observed archive or recent model days
from {{ source('processed', 'rain') }}
