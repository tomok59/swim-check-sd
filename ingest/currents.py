"""Daily ocean surface currents off the Tijuana River mouth, from HF radar.

Dataset: ucsdHfrW6, US West Coast, 6 km, hourly, near real time (2012 to now),
served by NOAA CoastWatch ERDDAP.
https://coastwatch.pfeg.noaa.gov/erddap/info/ucsdHfrW6/index.html

water_u = eastward speed (m/s), water_v = northward speed (m/s).
The coast here runs roughly north-south, so water_v is the alongshore current:
positive values carry the river plume north toward Imperial Beach and Coronado.

    python -m ingest.currents                  # backfill, one request per month
    python -m ingest.currents --start 2026-12-01
"""

from __future__ import annotations

import argparse
import datetime as dt
import io
from urllib.parse import quote

import pandas as pd
import requests

from ingest.common import HISTORY_START, USER_AGENT, today, upsert_parquet

ERDDAP = "https://coastwatch.pfeg.noaa.gov/erddap/griddap/ucsdHfrW6.csv"

# Box of ocean just off the border and the river mouth.
LAT_MIN, LAT_MAX = 32.50, 32.72
LON_MIN, LON_MAX = -117.30, -117.12


def fetch_hourly(start: dt.date, end: dt.date) -> pd.DataFrame:
    t0 = f"{start.isoformat()}T00:00:00Z"
    # Asking past the newest radar hour is an error, so near today use "last".
    utc_today = dt.datetime.now(dt.timezone.utc).date()
    t1 = "last" if end >= utc_today - dt.timedelta(days=1) else f"{end.isoformat()}T23:00:00Z"
    dims = f"[({t0}):1:({t1})][({LAT_MIN}):1:({LAT_MAX})][({LON_MIN}):1:({LON_MAX})]"
    query = f"water_u{dims},water_v{dims}"
    url = f"{ERDDAP}?{quote(query, safe=',')}"
    r = requests.get(url, timeout=300, headers={"User-Agent": USER_AGENT})
    if r.status_code == 404:          # ERDDAP's answer when no data matches
        return pd.DataFrame()
    r.raise_for_status()
    # Row 2 of an ERDDAP CSV holds the units, so skip it.
    return pd.read_csv(io.StringIO(r.text), skiprows=[1])


def to_daily(hourly: pd.DataFrame) -> pd.DataFrame:
    if hourly.empty:
        return pd.DataFrame()
    hourly["date"] = pd.to_datetime(hourly["time"]).dt.tz_convert("America/Los_Angeles").dt.date
    daily = hourly.groupby("date").agg(
        u_mean_ms=("water_u", "mean"),
        v_mean_ms=("water_v", "mean"),
        valid_cells=("water_v", "count"),
    ).reset_index()
    return daily


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", default=HISTORY_START)
    parser.add_argument("--end", default=today())
    args = parser.parse_args()

    start = dt.date.fromisoformat(args.start)
    end = dt.date.fromisoformat(args.end)
    print(f"Currents (HF radar): {start} to {end}")

    # Radar times are UTC and days here are local, so fetch one extra day at
    # each end and keep only full local days.
    frames = []
    month_start = start - dt.timedelta(days=1)
    fetch_end = end + dt.timedelta(days=1)
    while month_start <= fetch_end:
        next_month = (month_start.replace(day=1) + dt.timedelta(days=32)).replace(day=1)
        month_end = min(next_month - dt.timedelta(days=1), fetch_end)
        hourly = fetch_hourly(month_start, month_end)
        print(f"  {month_start} to {month_end}: {len(hourly):,} hourly cells")
        if not hourly.empty:
            frames.append(hourly)
        month_start = month_end + dt.timedelta(days=1)

    if not frames:
        print("  no data returned")
        return
    daily = to_daily(pd.concat(frames, ignore_index=True))
    daily = daily[(daily["date"] >= start) & (daily["date"] <= end)]
    upsert_parquet(daily, "currents", keys=["date"])


if __name__ == "__main__":
    main()
