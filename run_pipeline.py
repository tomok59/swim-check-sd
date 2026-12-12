"""Run every ingest script, then rebuild the dbt models.

    python run_pipeline.py --daily      # last 7 days (what GitHub Actions runs)
    python run_pipeline.py --backfill   # full history from HISTORY_START
    python run_pipeline.py --dbt-only   # just rebuild the models

Beach Watch is not included: run `python -m ingest.beachwatch` by hand, since
its files are large and the state refreshes them rarely.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from ingest.common import HISTORY_START, days_ago

ROOT = Path(__file__).resolve().parent
SOURCES = ["river_flow", "rain", "tides", "currents"]


def run(cmd: list[str]) -> bool:
    print("\n$", " ".join(cmd), flush=True)
    return subprocess.run(cmd, cwd=ROOT).returncode == 0


def main() -> None:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--daily", action="store_true")
    mode.add_argument("--backfill", action="store_true")
    mode.add_argument("--dbt-only", action="store_true")
    args = parser.parse_args()

    failed = []
    if not args.dbt_only:
        start = days_ago(7) if args.daily else HISTORY_START
        for name in SOURCES:
            cmd = [sys.executable, "-m", f"ingest.{name}", "--start", start]
            if name == "rain" and args.daily:
                cmd.append("--daily")
            if not run(cmd):
                failed.append(name)   # keep going; report at the end

    dbt = ["dbt", "build", "--project-dir", "transform", "--profiles-dir", "transform"]
    if not run(dbt):
        failed.append("dbt")

    if failed:
        print(f"\nFAILED: {', '.join(failed)}")
        sys.exit(1)
    print("\nAll steps finished.")


if __name__ == "__main__":
    main()
