"""Download California Beach Watch files and keep only San Diego County rows.

Source: State Water Resources Control Board, on data.ca.gov
https://data.ca.gov/dataset/beach-water-quality-postings-and-closures

Run once for the history (the state refreshes these files rarely):
    python -m ingest.beachwatch                # all three files
    python -m ingest.beachwatch --only stations postings
    python -m ingest.beachwatch --skip-download   # re-filter files already in data/raw

The bacteria results file is about 1.6 GB, so the first download takes a while.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import duckdb
import requests

from ingest.common import PROCESSED, RAW, ROOT, USER_AGENT

CKAN = "https://data.ca.gov/api/3/action/resource_show"

# data.ca.gov resource ids for the Beach Watch dataset
RESOURCES = {
    "stations": "98e628ff-d012-4982-ad32-b9f9ad8ab524",
    "postings": "d5cd6a23-829c-426d-a63e-689a55a3db9c",
    "results": "7bd961cf-abe4-433b-8033-378161237ff3",
}


def download(name: str, resource_id: str) -> Path:
    """Look up the file's current URL, then stream it to data/raw/."""
    meta = requests.get(CKAN, params={"id": resource_id}, timeout=60,
                        headers={"User-Agent": USER_AGENT})
    meta.raise_for_status()
    url = meta.json()["result"]["url"]
    out = RAW / f"beachwatch_{name}.csv"
    print(f"  downloading {name} from {url}")
    with requests.get(url, stream=True, timeout=600,
                      headers={"User-Agent": USER_AGENT}) as r:
        r.raise_for_status()
        done = 0
        with open(out, "wb") as f:
            for chunk in r.iter_content(chunk_size=8 * 1024 * 1024):
                f.write(chunk)
                done += len(chunk)
                print(f"\r  {done / 1e6:,.0f} MB", end="", flush=True)
    print()
    return out


def filter_to_san_diego(name: str, csv_path: Path) -> None:
    """Keep San Diego rows and save them as Parquet (all columns as text).

    Types are cast later in the dbt staging models, once you have looked at
    the columns. Reading everything as text avoids type errors on a messy file.
    """
    con = duckdb.connect()
    src = f"read_csv('{csv_path.as_posix()}', all_varchar=true, ignore_errors=true)"
    cols = [r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {src}").fetchall()]
    print(f"  {name}: {len(cols)} columns")
    print("   ", ", ".join(cols))

    county_cols = [c for c in cols if "county" in c.lower()]
    out = PROCESSED / f"beachwatch_{name}.parquet"
    if county_cols:
        col = county_cols[0]
        query = f"""SELECT * FROM {src} WHERE "{col}" ILIKE '%san diego%'"""
        print(f"  filtering on column {col!r}")
    else:
        # No county column: keep everything for now, outside git, and filter
        # by station id in dbt once you know which stations you want.
        out = RAW / f"beachwatch_{name}_all.parquet"
        query = f"SELECT * FROM {src}"
        print("  WARNING: no county column found; saved unfiltered to data/raw/")

    con.execute(f"COPY ({query}) TO '{out.as_posix()}' (FORMAT parquet)")
    n = con.execute(f"SELECT count(*) FROM '{out.as_posix()}'").fetchone()[0]
    print(f"  saved {n:,} rows -> {out.relative_to(ROOT)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", nargs="+", choices=list(RESOURCES),
                        default=list(RESOURCES))
    parser.add_argument("--skip-download", action="store_true",
                        help="use files already in data/raw")
    args = parser.parse_args()

    for name in args.only:
        print(f"Beach Watch: {name}")
        csv_path = RAW / f"beachwatch_{name}.csv"
        if not args.skip_download:
            csv_path = download(name, RESOURCES[name])
        filter_to_san_diego(name, csv_path)


if __name__ == "__main__":
    main()
