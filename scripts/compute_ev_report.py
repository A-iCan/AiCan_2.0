#!/usr/bin/env python3
"""
Compute a simple EV report from monetization logs.

Reads DevAge/monetization/monetization_log_*.csv and aggregates
by experiment_id and channel.

This is analytics-only and should NOT modify any configs.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Tuple


ROOT = Path(__file__).resolve().parents[1]
LOG_DIR = ROOT / "DevAge" / "monetization"


@dataclass
class AggRow:
    outreach: int = 0
    replies: int = 0
    calls: int = 0
    deals: int = 0
    revenue: float = 0.0


def _iter_logs():
    if not LOG_DIR.exists():
        return
    for path in sorted(LOG_DIR.glob("monetization_log_*.csv")):
        yield path


def compute_ev() -> Dict[Tuple[str, str], AggRow]:
    agg: Dict[Tuple[str, str], AggRow] = defaultdict(AggRow)

    for log_path in _iter_logs():
        try:
            with log_path.open(newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    exp = row.get("experiment_id") or row.get("experiment") or "UNKNOWN"
                    channel = row.get("channel") or "UNKNOWN"

                    key = (exp, channel)
                    ar = agg[key]

                    def _int(name: str) -> int:
                        try:
                            return int(row.get(name, 0) or 0)
                        except ValueError:
                            return 0

                    def _float(name: str) -> float:
                        try:
                            return float(row.get(name, 0.0) or 0.0)
                        except ValueError:
                            return 0.0

                    ar.outreach += _int("outreach")
                    ar.replies += _int("replies")
                    ar.calls += _int("calls")
                    ar.deals += _int("deals")
                    ar.revenue += _float("revenue")
        except Exception as e:
            # Skip corrupted logs
            continue

    return agg


def main() -> None:
    agg = compute_ev()
    if not agg:
        print("No monetization logs found under DevAge/monetization.")
        return

    print("Experiment EV Report")
    print("=" * 100)
    print(
        f"{'experiment_id':30} {'channel':15} "
        f"{'out':>5} {'rep':>5} {'call':>5} {'deal':>5} {'rev':>10} {'rev/out':>10}"
    )
    print("-" * 100)

    for (exp, channel), ar in sorted(agg.items()):
        rev_per_out = (ar.revenue / ar.outreach) if ar.outreach else 0.0
        print(
            f"{exp:30} {channel:15} "
            f"{ar.outreach:5d} {ar.replies:5d} {ar.calls:5d} {ar.deals:5d} "
            f"{ar.revenue:10.2f} {rev_per_out:10.2f}"
        )


if __name__ == "__main__":
    main()

