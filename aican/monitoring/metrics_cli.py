"""Simple metrics CLI helpers for orchestrator summaries.

Can be used as a module or executed as a script.
"""
from __future__ import annotations

import argparse
import json
from typing import Any, Dict

from aican.monitoring.orchestrator_metrics import OrchestratorMetricsDB


def build_phase_summary_text(db: OrchestratorMetricsDB, last_n: int = 100) -> str:
    summary = db.summary(last_n=last_n)
    lines = ["Phase Summary (last_n=%d)" % last_n]
    for phase, stats in summary.items():
        lines.append(f"- {phase}: count={stats['count']}, avg_s={stats['avg_s']:.3f}, max_s={stats['max_s']:.3f}")
    return "\n".join(lines)


def build_approval_summary_text(db: OrchestratorMetricsDB, last_n: int = 100) -> str:
    summary = db.approval_summary_last_n(last_n=last_n)
    lines = ["Approval Summary (last_n=%d)" % last_n]
    for env, stats in summary.items():
        lines.append(
            f"- {env}: events={stats['events']}, approved={stats['approved']}, denied={stats['denied']}, escalated={stats['escalated']}"
        )
    return "\n".join(lines)


def main(argv: Any = None) -> int:
    parser = argparse.ArgumentParser(description="Orchestrator metrics CLI")
    parser.add_argument("command", choices=["phase", "approval", "json"], help="Summary type")
    parser.add_argument("--last", dest="last_n", type=int, default=100, help="Number of recent records to consider")
    args = parser.parse_args(argv)

    db = OrchestratorMetricsDB()
    if args.command == "phase":
        print(build_phase_summary_text(db, args.last_n))
    elif args.command == "approval":
        print(build_approval_summary_text(db, args.last_n))
    else:
        out: Dict[str, Any] = {
            "phase": db.summary(last_n=args.last_n),
            "approval": db.approval_summary_last_n(last_n=args.last_n),
        }
        print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

