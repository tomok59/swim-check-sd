-- One row per day: mean surface current in the box off the river mouth.
-- v_mean_ms > 0 means water moving north, toward Imperial Beach and Coronado.
select
    cast(date as date)          as date,
    cast(u_mean_ms as double)   as u_mean_ms,
    cast(v_mean_ms as double)   as v_mean_ms,
    cast(valid_cells as integer) as radar_valid_cells
from {{ source('processed', 'currents') }}
