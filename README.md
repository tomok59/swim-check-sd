# Swim Check SD

A daily forecast of sewage-contamination risk at South Bay San Diego beaches,
built from public data on river flow, rain, tides and ocean currents.

> Experimental estimate for education only. Official San Diego County advisories
> and closures always take priority: check sdbeachinfo.com.

## Folder layout

```
swim-check-sd/
├── ingest/              one script per data source -> data/processed/*.parquet
│   ├── common.py        shared paths, locations, upsert helper
│   ├── beachwatch.py    state bacteria results, advisories, stations (run by hand)
│   ├── river_flow.py    Tijuana River discharge, USGS 11013500
│   ├── rain.py          rain and wind, Open-Meteo
│   ├── tides.py         high and low tides, NOAA 9410170
│   └── currents.py      HF radar surface currents, NOAA ERDDAP
├── transform/           dbt project: staging views and the daily_drivers table
├── data/
│   ├── raw/             big downloads (not in git)
│   └── processed/       filtered Parquet files (in git)
├── warehouse/           swim.duckdb, rebuilt by dbt (not in git)
├── config/stations.csv  the beach stations this project tracks
├── notebooks/           exploration
├── model/               training and scoring (week 2)
├── site/                the public website (week 3)
├── run_pipeline.py      runs every ingest script, then dbt
└── .github/workflows/daily.yml   runs the pipeline every morning
```

## Setup

```bash
python3.13 -m venv .venv            # needs Python 3.11+ (not Apple's built-in 3.9)
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
```

## Run

Always run from the repo root.

```bash
python -m ingest.beachwatch            # once: state bacteria data (large download)
python run_pipeline.py --backfill      # full history for the other sources, then dbt
python run_pipeline.py --daily         # last 7 days, then dbt
python run_pipeline.py --dbt-only      # rebuild models only
```

Look at the result:

```bash
duckdb warehouse/swim.duckdb "select * from daily_drivers order by date desc limit 10"
```

## Data sources

| Source | Script |
| --- | --- |
| California Beach Watch, State Water Resources Control Board (data.ca.gov) | `ingest/beachwatch.py` |
| USGS 11013500, Tijuana River near Nestor | `ingest/river_flow.py` |
| Open-Meteo historical and forecast API | `ingest/rain.py` |
| NOAA CO-OPS, station 9410170 San Diego | `ingest/tides.py` |
| HF radar surface currents (ucsdHfrW6), NOAA CoastWatch ERDDAP | `ingest/currents.py` |
