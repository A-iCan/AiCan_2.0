#!/usr/bin/env python3
"""
monetization_log_aggregator.py

Reads DevAge/monetization/_generated/monetization_log_*.csv and produces:
- Aggregated metrics per (experiment_id, channel)
- Sorted scoreboard by revenue_per_hour (default)
- Optional CSV export

Usage:
    python3 scripts/monetization_log_aggregator.py

Optional flags:
    python3 scripts/monetization_log_aggregator.py \
        --logs-dir DevAge/monetization/_generated \
        --top-n 10 \
        --min-executions 1 \
        --output-csv DevAge/monetization/_generated/scoreboard_latest.csv
"""

from __future__ import annotations

import argparse
import csv
import glob
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, Iterable, List, Tuple


DEFAULT_LOGS_DIR = Path("DevAge/monetization/_generated")


@dataclass
class ExperimentAggregate:
    experiment_id: str
    channel: str
    executions: int = 0
    total_hours: float = 0.0
    total_revenue: float = 0.0
    total_deals: int = 0
    runs_with_revenue: int = 0

    @property
    def revenue_per_hour(self) -> float:
        if self.total_hours <= 0:
            return 0.0
        return self.total_revenue / self.total_hours

    @property
    def revenue_per_execution(self) -> float:
        if self.executions <= 0:
            return 0.0
        return self.total_revenue / self.executions

    @property
    def hit_rate(self) -> float:
        if self.executions <= 0:
            return 0.0
        return self.runs_with_revenue / self.executions

    def to_dict(self) -> Dict[str, object]:
        d = asdict(self)
        d["revenue_per_hour"] = self.revenue_per_hour
        d["revenue_per_execution"] = self.revenue_per_execution
        d["hit_rate"] = self.hit_rate
        return d


def _safe_float(value: str | None, *, default: float = 0.0) -> float:
    try:
        if value is None:
            return default
        value = str(value).strip()
        if not value:
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _safe_int(value: str | None, *, default: int = 0) -> int:
    try:
        if value is None:
            return default
        value = str(value).strip()
        if not value:
            return default
        return int(float(value))
    except (TypeError, ValueError):
        return default


def load_log_rows(logs_dir: Path) -> List[Dict[str, str]]:
    """
    Load all monetization_log_*.csv rows from logs_dir.
    Expected header: date,experiment_id,channel,time_spent_hours,deals_closed,revenue_realized,notes
    """
    logs_dir = logs_dir.expanduser().resolve()
    pattern = str(logs_dir / "monetization_log_*.csv")
    paths = sorted(glob.glob(pattern))

    rows: List[Dict[str, str]] = []
    for path_str in paths:
        path = Path(path_str)
        with path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                if not any((v or "").strip() for v in row.values()):
                    continue
                rows.append(row)
    return rows


def aggregate_experiments(rows: Iterable[Dict[str, str]]) -> List[ExperimentAggregate]:
    aggregates: Dict[Tuple[str, str], ExperimentAggregate] = {}

    for row in rows:
        experiment_id = (row.get("experiment_id") or "").strip()
        channel = (row.get("channel") or "").strip()
        if not experiment_id:
            continue

        key = (experiment_id, channel)
        if key not in aggregates:
            aggregates[key] = ExperimentAggregate(experiment_id=experiment_id, channel=channel)

        agg = aggregates[key]

        hours = _safe_float(row.get("time_spent_hours"), default=0.0)
        revenue = _safe_float(row.get("revenue_realized"), default=0.0)
        deals = _safe_int(row.get("deals_closed"), default=0)

        agg.executions += 1
        agg.total_hours += hours
        agg.total_revenue += revenue
        agg.total_deals += deals
        if revenue > 0:
            agg.runs_with_revenue += 1

    return list(aggregates.values())


def sort_aggregates(
    aggregates: List[ExperimentAggregate],
    *,
    sort_by: str = "revenue_per_hour",
) -> List[ExperimentAggregate]:
    def metric(agg: ExperimentAggregate) -> float:
        if sort_by == "revenue_per_execution":
            return agg.revenue_per_execution
        if sort_by == "total_revenue":
            return agg.total_revenue
        if sort_by == "hit_rate":
            return agg.hit_rate
        return agg.revenue_per_hour

    return sorted(
        aggregates,
        key=lambda a: (
            metric(a),
            a.revenue_per_execution,
            a.total_revenue,
            a.executions,
        ),
        reverse=True,
    )


def print_scoreboard(aggregates: List[ExperimentAggregate], *, top_n: int = 10) -> None:
    if not aggregates:
        print("⚠️  No monetization log data found yet.")
        print("    Run experiments and log outcomes in monetization_log_*.csv first.")
        return

    headers = [
        "rank",
        "experiment_id",
        "channel",
        "execs",
        "hours",
        "revenue",
        "rev/hr",
        "rev/exec",
        "deals",
        "hit_rate",
    ]
    header_line = "{:<4}  {:<24}  {:<12}  {:>5}  {:>7}  {:>9}  {:>9}  {:>9}  {:>6}  {:>8}".format(
        *[h.upper() for h in headers]
    )
    print(header_line)
    print("-" * len(header_line))

    for idx, agg in enumerate(aggregates[:top_n], start=1):
        print(
            "{:<4}  {:<24}  {:<12}  {:>5d}  {:>7.2f}  {:>9.2f}  {:>9.2f}  {:>9.2f}  {:>6d}  {:>8.2f}".format(
                idx,
                agg.experiment_id[:24],
                (agg.channel or "")[:12],
                agg.executions,
                agg.total_hours,
                agg.total_revenue,
                agg.revenue_per_hour,
                agg.revenue_per_execution,
                agg.total_deals,
                agg.hit_rate,
            )
        )


def write_csv(aggregates: List[ExperimentAggregate], output_path: Path) -> None:
    if not aggregates:
        return
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "experiment_id",
        "channel",
        "executions",
        "total_hours",
        "total_revenue",
        "total_deals",
        "runs_with_revenue",
        "revenue_per_hour",
        "revenue_per_execution",
        "hit_rate",
    ]
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for agg in aggregates:
            writer.writerow(agg.to_dict())


def parse_args(argv: List[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Aggregate monetization_log_*.csv into a ranked scoreboard."
    )
    parser.add_argument(
        "--logs-dir",
        type=Path,
        default=DEFAULT_LOGS_DIR,
        help=f"Directory containing monetization_log_*.csv (default: {DEFAULT_LOGS_DIR})",
    )
    parser.add_argument(
        "--top-n",
        type=int,
        default=10,
        help="Number of top experiments to display (default: 10).",
    )
    parser.add_argument(
        "--min-executions",
        type=int,
        default=1,
        help="Minimum executions required to include an experiment.",
    )
    parser.add_argument(
        "--sort-by",
        choices=["revenue_per_hour", "revenue_per_execution", "total_revenue", "hit_rate"],
        default="revenue_per_hour",
        help="Sort metric for ranking.",
    )
    parser.add_argument(
        "--output-csv",
        type=Path,
        default=None,
        help="Optional path to write the scoreboard as CSV.",
    )
    return parser.parse_args(argv)


def main(argv: List[str] | None = None) -> None:
    args = parse_args(argv)
    rows = load_log_rows(args.logs_dir)
    aggregates = aggregate_experiments(rows)
    aggregates = [a for a in aggregates if a.executions >= args.min_executions]
    aggregates = sort_aggregates(aggregates, sort_by=args.sort_by)

    print_scoreboard(aggregates, top_n=args.top_n)

    if args.output_csv is not None:
        write_csv(aggregates, args.output_csv)
        print(f"\n📁 Scoreboard written to: {args.output_csv}")


if __name__ == "__main__":
    main()

