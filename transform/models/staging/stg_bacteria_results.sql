-- TEMPLATE: turn this on during week 1, day 6 (Dec 16).
-- 1. Run `python -m ingest.beachwatch`; it prints the real column names.
-- 2. Replace every <COLUMN> below with the matching name, in double quotes.
-- 3. Delete the config line underneath, then run the pipeline with --dbt-only.
{{ config(enabled=false) }}

select
    "<STATION ID COLUMN>"                         as station_id,
    cast("<SAMPLE DATE COLUMN>" as date)          as sample_date,
    "<ANALYTE / BACTERIA TYPE COLUMN>"            as analyte,       -- keep Enterococcus
    "<METHOD COLUMN>"                             as method,        -- culture vs ddPCR
    try_cast("<RESULT VALUE COLUMN>" as double)   as result_value,
    "<UNIT COLUMN>"                               as unit,
    -- State standard: >104 per 100 mL (culture) or >1,413 DNA copies per 100 mL (ddPCR)
    case
        when "<METHOD COLUMN>" ilike '%pcr%' then try_cast("<RESULT VALUE COLUMN>" as double) > 1413
        else try_cast("<RESULT VALUE COLUMN>" as double) > 104
    end                                           as exceeds_standard
from {{ source('processed', 'beachwatch_results') }}
where "<ANALYTE / BACTERIA TYPE COLUMN>" ilike '%entero%'
