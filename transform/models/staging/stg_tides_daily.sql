-- One row per day: tide range (highest high minus lowest low) and the highest tide.
-- Big ranges (spring tides) flush the estuary harder.
select
    cast(time as date)                                         as date,
    max(height_m) filter (where type = 'H')
      - min(height_m) filter (where type = 'L')                as tide_range_m,
    max(height_m) filter (where type = 'H')                    as high_tide_m
from {{ source('processed', 'tides_hilo') }}
group by 1
