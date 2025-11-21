#!/usr/bin/env python3
"""
CLI helper to append monetization experiment executions.

Default output: data/monetization/experiment_results.csv
Set MONETIZATION_RESULTS_PATH to override (useful for tests).
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

DEFAULT_OUTPUT = Path("data/monetization/experiment_results.csv")
CSV_HEADER = [
    "timestamp_utc",
    "experiment_id",
    "channel",
    "outcome",
    "revenue_usd",
    "hours",
    "notes",
]


def _determine_output_path(explicit: str | None) -> Path:
    if explicit:
        return Path(explicit)
    env_path = os.environ.get("MONETIZATION_RESULTS_PATH")
    if env_path:
        return Path(env_path)
    return DEFAULT_OUTPUT


def _ensure_parent_dir(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def _write_row(path: Path, row: Dict[str, str]) -> None:
    _ensure_parent_dir(path)
    file_exists = path.exists()
    with path.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_HEADER)
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)


def _build_row(args: argparse.Namespace) -> Dict[str, str]:
    timestamp = datetime.now(timezone.utc).isoformat()
    revenue = f"{float(args.revenue):.2f}"
    hours = f"{float(args.hours):.2f}"
    return {
        "timestamp_utc": timestamp,
        "experiment_id": args.experiment_id,
        "channel": args.channel,
        "outcome": args.outcome,
        "revenue_usd": revenue,
        "hours": hours,
        "notes": args.notes,
    }


def parse_args(argv: List[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Log a monetization experiment execution.")
    parser.add_argument("--experiment-id", required=True)
    parser.add_argument("--channel", required=True)
    parser.add_argument("--outcome", required=True)
    parser.add_argument("--revenue", type=float, default=0.0)
    parser.add_argument("--hours", type=float, default=0.0)
    parser.add_argument("--notes", default="")
    parser.add_argument("--output", help="Optional override for CSV output path.")
    return parser.parse_args(argv)


def main(argv: List[str] | None = None) -> int:
    args = parse_args(argv)
    row = _build_row(args)
    output_path = _determine_output_path(args.output)
    _write_row(output_path, row)
    print(f"[logged] {row['experiment_id']} → {output_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

