-- One row per day: Tijuana River discharge in cubic feet per second.
select
    cast(date as date)      as date,
    cast(flow_cfs as double) as flow_cfs,
    approval_status
from {{ source('processed', 'river_flow') }}
