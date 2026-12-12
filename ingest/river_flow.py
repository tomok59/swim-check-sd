"""Daily mean discharge of the Tijuana River from the USGS Water Data API.

Gauge: USGS 11013500, Tijuana River near Nestor, CA.
https://waterdata.usgs.gov/monitoring-location/USGS-11013500/

    python -m ingest.river_flow                 # backfill from HISTORY_START
    python -m ingest.river_flow --start 2026-12-01

Optional: a free USGS API key raises the rate limit. Put it in the
API_USGS_PAT environment variable (see the dataretrieval README).
"""

from __future__ import annotations

import argparse

import pandas as pd
from dataretrieval import waterdata

from ingest.common import HISTORY_START, today, upsert_parquet

SITE = "USGS-11013500"
DISCHARGE = "00060"   # discharge, cubic feet per second
DAILY_MEAN = "00003"


def fetch(start: str, end: str) -> pd.DataFrame:
    df, _ = waterdata.get_daily(
        monitoring_location_id=SITE,
        parameter_code=DISCHARGE,
        statistic_id=DAILY_MEAN,
        time=[start, end],
        skip_geometry=True,
    )
    if df.empty:
        return pd.DataFrame(columns=["date", "site", "flow_cfs", "approval_status"])
    out = pd.DataFrame({
        "date": pd.to_datetime(df["time"]).dt.date,
        "site": SITE,
        "flow_cfs": pd.to_numeric(df["value"], errors="coerce"),
        "approval_status": df.get("approval_status"),
    })
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", default=HISTORY_START)
    parser.add_argument("--end", default=today())
    args = parser.parse_args()

    print(f"River flow {SITE}: {args.start} to {args.end}")
    df = fetch(args.start, args.end)
    print(f"  fetched {len(df):,} days")
    upsert_parquet(df, "river_flow", keys=["site", "date"])


if __name__ == "__main__":
    main()
