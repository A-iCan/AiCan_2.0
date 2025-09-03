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
        lines.append(
            f"- {phase}: count={stats['count']}, avg_s={stats['avg_s']:.3f}, max_s={stats['max_s']:.3f}"
        )
    return "\n".join(lines)


def build_approval_summary_text(
    db: OrchestratorMetricsDB,
    last_n: int = 100,
    env: str | None = None,
    status: str | None = None,
) -> str:
    summary = db.approval_summary_last_n(last_n=last_n)
    lines = ["Approval Summary (last_n=%d)" % last_n]
    for k_env, stats in summary.items():
        if env and str(k_env) != env:
            continue
        # If filtering by status, compute match
        if status and status not in {"approved", "denied", "escalated"}:
            continue
        if status:
            if stats.get(status, 0) <= 0:
                continue
        lines.append(
            f"- {k_env}: events={stats['events']}, approved={stats['approved']}, denied={stats['denied']}, escalated={stats['escalated']}"
        )
    return "\n".join(lines)


def main(argv: Any = None) -> int:
    parser = argparse.ArgumentParser(description="Orchestrator metrics CLI")
    parser.add_argument(
        "command",
        choices=["phase", "approval", "json", "approval-events", "approval-report"],
        help="Summary type",
    )
    parser.add_argument(
        "--last",
        dest="last_n",
        type=int,
        default=100,
        help="Number of recent records to consider",
    )
    parser.add_argument(
        "--env",
        dest="env",
        type=str,
        default=None,
        help="Filter approvals by environment",
    )
    parser.add_argument(
        "--status",
        dest="status",
        type=str,
        default=None,
        help="Filter approvals by status (approved|denied|escalated)",
    )
    args = parser.parse_args(argv)

    db = OrchestratorMetricsDB()
    if args.command == "phase":
        print(build_phase_summary_text(db, args.last_n))
    elif args.command == "approval":
        print(
            build_approval_summary_text(
                db, args.last_n, env=args.env, status=args.status
            )
        )
    elif args.command == "approval-events":
        events = db.approval_events_last_n(
            last_n=args.last_n, env=args.env, status=args.status
        )
        print(json.dumps(events, indent=2, ensure_ascii=False))
    elif args.command == "approval-report":
        report = db.recent_approvals_with_phase(last_n=args.last_n)
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        out: Dict[str, Any] = {
            "phase": db.summary(last_n=args.last_n),
            "approval": db.approval_summary_last_n(last_n=args.last_n),
        }
        # Include filtered approval view if any filter provided
        if args.env or args.status:
            out["approval_filtered"] = build_approval_summary_text(
                db, args.last_n, env=args.env, status=args.status
            )
        print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
