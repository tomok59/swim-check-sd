"""Shared paths, locations and helpers for every ingest script."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
RAW.mkdir(parents=True, exist_ok=True)
PROCESSED.mkdir(parents=True, exist_ok=True)

# Tijuana River mouth (approximate). Used for rain and as the centre of the
# ocean-current box.
RIVER_MOUTH_LAT = 32.556
RIVER_MOUTH_LON = -117.127

# How far back the backfill goes. Earlier years add little and slow things down.
HISTORY_START = "2015-01-01"

USER_AGENT = "swim-check-sd (student portfolio project)"


def today() -> str:
    return dt.date.today().isoformat()


def days_ago(n: int) -> str:
    return (dt.date.today() - dt.timedelta(days=n)).isoformat()


def upsert_parquet(df: pd.DataFrame, name: str, keys: list[str]) -> Path:
    """Merge new rows into data/processed/<name>.parquet.

    Rows with the same keys are replaced by the newer ones, so running a script
    twice never creates duplicates.
    """
    path = PROCESSED / f"{name}.parquet"
    if path.exists():
        old = pd.read_parquet(path)
        df = pd.concat([old, df], ignore_index=True)
    df = df.drop_duplicates(subset=keys, keep="last").sort_values(keys)
    df.to_parquet(path, index=False)
    print(f"  saved {len(df):,} rows -> {path.relative_to(ROOT)}")
    return path
