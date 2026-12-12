"""Daily rainfall near the Tijuana River mouth from Open-Meteo (no API key).

Past days come from the archive API; the next 3 days from the forecast API.
https://open-meteo.com/en/docs/historical-weather-api

    python -m ingest.rain                  # backfill + forecast
    python -m ingest.rain --start 2026-12-01

Note: Open-Meteo's free API is for non-commercial use.
"""

from __future__ import annotations

import argparse

import pandas as pd
import requests

from ingest.common import (HISTORY_START, RIVER_MOUTH_LAT, RIVER_MOUTH_LON,
                           USER_AGENT, days_ago, upsert_parquet)

ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"
FORECAST = "https://api.open-meteo.com/v1/forecast"
TZ = "America/Los_Angeles"
DAILY = "precipitation_sum,wind_speed_10m_max,wind_direction_10m_dominant"


def _get(url: str, params: dict) -> pd.DataFrame:
    r = requests.get(url, params=params, timeout=120, headers={"User-Agent": USER_AGENT})
    r.raise_for_status()
    daily = r.json()["daily"]
    return pd.DataFrame({
        "date": pd.to_datetime(daily["time"]).date,
        "precip_mm": daily["precipitation_sum"],
        "wind_speed_max_kmh": daily["wind_speed_10m_max"],
        "wind_dir_deg": daily["wind_direction_10m_dominant"],
    })


def fetch_history(start: str, end: str) -> pd.DataFrame:
    df = _get(ARCHIVE, {
        "latitude": RIVER_MOUTH_LAT, "longitude": RIVER_MOUTH_LON,
        "start_date": start, "end_date": end, "daily": DAILY, "timezone": TZ,
    })
    df["kind"] = "observed"
    return df


def fetch_recent_and_forecast() -> pd.DataFrame:
    """The last 7 days plus the next 3, from the forecast API.

    The archive lags several days behind today, so recent days come from here.
    """
    return _get(FORECAST, {
        "latitude": RIVER_MOUTH_LAT, "longitude": RIVER_MOUTH_LON,
        "daily": DAILY, "timezone": TZ, "past_days": 7, "forecast_days": 3,
    })


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", default=HISTORY_START,
                        help="first day of the archive backfill")
    parser.add_argument("--end", default=days_ago(5))
    parser.add_argument("--daily", action="store_true",
                        help="skip the archive; only recent days and the forecast")
    args = parser.parse_args()

    if not args.daily:
        print(f"Rain: archive {args.start} to {args.end}")
        upsert_parquet(fetch_history(args.start, args.end), "rain", keys=["date"])

    print("Rain: last 7 days + 3-day forecast")
    df = fetch_recent_and_forecast()
    now = pd.Timestamp.now(tz=TZ).date()
    recent = df[df["date"] < now].assign(kind="recent")
    upcoming = df[df["date"] >= now].assign(kind="forecast", issued=now)
    upsert_parquet(recent, "rain", keys=["date"])
    # Forecasts go in their own file so they never overwrite observations.
    upsert_parquet(upcoming, "rain_forecast", keys=["issued", "date"])


if __name__ == "__main__":
    main()
