"""High and low tide predictions for San Diego from the NOAA CO-OPS API.

Station 9410170, San Diego, San Diego Bay. Imperial Beach (9410120) is a
subordinate station of this one, with almost the same times.
https://tidesandcurrents.noaa.gov/api/

    python -m ingest.tides                  # backfill, one request per year
    python -m ingest.tides --start 2026-12-01
"""

from __future__ import annotations

import argparse
import datetime as dt

import pandas as pd
import requests

from ingest.common import HISTORY_START, upsert_parquet

API = "https://api.tidesandcurrents.noaa.gov/api/prod/datagetter"
STATION = "9410170"


def fetch(start: dt.date, end: dt.date) -> pd.DataFrame:
    params = {
        "product": "predictions",
        "interval": "hilo",
        "station": STATION,
        "begin_date": start.strftime("%Y%m%d"),
        "end_date": end.strftime("%Y%m%d"),
        "datum": "MLLW",
        "units": "metric",
        "time_zone": "lst_ldt",
        "format": "json",
        "application": "swim-check-sd",
    }
    r = requests.get(API, params=params, timeout=120)
    r.raise_for_status()
    body = r.json()
    if "error" in body:
        raise RuntimeError(body["error"])
    df = pd.DataFrame(body["predictions"])
    return pd.DataFrame({
        "time": pd.to_datetime(df["t"]),
        "height_m": pd.to_numeric(df["v"]),
        "type": df["type"],          # H = high, L = low
        "station": STATION,
    })


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", default=HISTORY_START)
    # Predictions exist for the future too; fetch a week ahead.
    parser.add_argument("--end", default=(dt.date.today() + dt.timedelta(days=7)).isoformat())
    args = parser.parse_args()

    start = dt.date.fromisoformat(args.start)
    end = dt.date.fromisoformat(args.end)
    print(f"Tides {STATION}: {start} to {end}")

    # The API caps how much one request can return, so ask a year at a time.
    chunks = []
    chunk_start = start
    while chunk_start <= end:
        chunk_end = min(dt.date(chunk_start.year, 12, 31), end)
        chunks.append(fetch(chunk_start, chunk_end))
        print(f"  {chunk_start} to {chunk_end}: {len(chunks[-1]):,} tides")
        chunk_start = chunk_end + dt.timedelta(days=1)

    upsert_parquet(pd.concat(chunks, ignore_index=True), "tides_hilo",
                   keys=["station", "time"])


if __name__ == "__main__":
    main()
