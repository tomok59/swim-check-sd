-- One row per calendar day with every environmental driver and its rolling
-- versions. Days with no data stay as NULLs (the model can handle gaps).
-- Later, station_day joins this table to each station's samples.

with days as (
    select cast(d as date) as date
    from generate_series(
        cast('{{ var("history_start") }}' as date),
        current_date + interval 3 day,
        interval 1 day
    ) as t(d)
),

joined as (
    select
        days.date,
        f.flow_cfs,
        r.precip_mm,
        r.wind_speed_max_kmh,
        r.wind_dir_deg,
        t.tide_range_m,
        t.high_tide_m,
        c.v_mean_ms,
        c.u_mean_ms,
        c.radar_valid_cells
    from days
    left join {{ ref('stg_river_flow') }}  f using (date)
    left join {{ ref('stg_rain') }}        r using (date)
    left join {{ ref('stg_tides_daily') }} t using (date)
    left join {{ ref('stg_currents') }}    c using (date)
)

select
    *,
    -- rain over the last 3 and 7 days, today included
    sum(precip_mm) over (order by date rows between 2 preceding and current row) as precip_3d_mm,
    sum(precip_mm) over (order by date rows between 6 preceding and current row) as precip_7d_mm,
    -- river flow: yesterday, 3-day average, and whether the river is flowing at all
    lag(flow_cfs) over (order by date)                                            as flow_lag1_cfs,
    avg(flow_cfs) over (order by date rows between 2 preceding and current row)   as flow_3d_mean_cfs,
    flow_cfs > 1                                                                  as river_flowing,
    -- currents: average northward flow over the last 2 days
    avg(v_mean_ms) over (order by date rows between 1 preceding and current row)  as v_2d_mean_ms
from joined
order by date
