#!/usr/bin/env python3
"""
DevAge Subagent Scheduler CLI

Thin wrapper around aican_dev.dev_scientific_method so CU / local
automation can interact with the Dev Scientific Method loop using
simple shell commands and JSON.

Typical usage patterns (from repo root):

    # 1) Submit a new monetization experiment + task
    python -m scripts.devage_subagent_scheduler submit \
        --root .aican \
        --hypothesis "Cold outbound to X ICP with Y offer" \
        --ev-score 8.5 \
        --kind monetization.email \
        --payload-file devage/payloads/exp1.json

    # 2) Let a worker lease the next eligible task
    python -m scripts.devage_subagent_scheduler lease --root .aican

    # 3) Mark a task as completed and attach a short summary
    python -m scripts.devage_subagent_scheduler complete \
        --root .aican \
        --task-id <UUID> \
        --success \
        --summary "Sent 50 emails; 5 replies; 2 demos booked."

    # 4) Recompute losses for all experiments (for pruner or dashboards)
    python -m scripts.devage_subagent_scheduler losses --root .aican
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict

from aican_dev.dev_scientific_method import (
    DevAgeSubagentScheduler,
    LossFunction,
    submit_experiment_and_task,
    recompute_losses,
    ExperimentRegistry,
)


def _parse_payload(args: argparse.Namespace) -> Dict[str, Any]:
    if args.payload and args.payload_file:
        raise SystemExit("Use either --payload or --payload-file, not both.")

    if args.payload:
        try:
            return json.loads(args.payload)
        except json.JSONDecodeError as exc:
            raise SystemExit(f"Invalid JSON in --payload: {exc}")

    if args.payload_file:
        path = Path(args.payload_file)
        if not path.exists():
            raise SystemExit(f"--payload-file not found: {path}")
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise SystemExit(f"Invalid JSON in {path}: {exc}")

    return {}


def cmd_submit(args: argparse.Namespace) -> None:
    root = Path(args.root)
    payload = _parse_payload(args)
    exp, task = submit_experiment_and_task(
        root,
        hypothesis=args.hypothesis,
        ev_score=args.ev_score,
        kind=args.kind,
        payload=payload,
        tags=args.tag or [],
        owner=args.owner,
    )
    out = {
        "experiment": exp.to_dict(),
        "task": task.to_dict(),
    }
    json.dump(out, sys.stdout, indent=2)
    sys.stdout.write("\n")


def cmd_lease(args: argparse.Namespace) -> None:
    root = Path(args.root)
    scheduler = DevAgeSubagentScheduler(root / "scheduler")
    task = scheduler.lease_next_task()
    if not task:
        json.dump({"task": None}, sys.stdout)
    else:
        json.dump({"task": task.to_dict()}, sys.stdout, indent=2)
    sys.stdout.write("\n")


def cmd_complete(args: argparse.Namespace) -> None:
    root = Path(args.root)
    scheduler = DevAgeSubagentScheduler(root / "scheduler")
    task = scheduler.complete_task(
        task_id=args.task_id,
        success=args.success,
        summary=args.summary,
    )
    if not task:
        raise SystemExit(f"Task not found: {args.task_id}")
    json.dump({"task": task.to_dict()}, sys.stdout, indent=2)
    sys.stdout.write("\n")


def cmd_losses(args: argparse.Namespace) -> None:
    root = Path(args.root)
    lf = LossFunction()
    scored = recompute_losses(root, loss_fn=lf)
    # Emit minimal JSON for dashboards / pruner integration
    out = [
        {
            "experiment": exp.to_dict(),
            "loss": loss,
        }
        for exp, loss in scored
    ]
    json.dump(out, sys.stdout, indent=2)
    sys.stdout.write("\n")


def cmd_list(args: argparse.Namespace) -> None:
    root = Path(args.root)
    reg = ExperimentRegistry(root / "experiments")
    exps = reg.list_experiments(
        stage=args.stage,
        status=args.status,
        tag=args.tag,
    )
    out = [e.to_dict() for e in exps]
    json.dump(out, sys.stdout, indent=2)
    sys.stdout.write("\n")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="devage_subagent_scheduler",
        description="DevAge scheduler + Dev Scientific Method CLI",
    )
    p.add_argument(
        "--root",
        default=".aican",
        help="Root directory for Dev Scientific Method state (default: .aican)",
    )

    sub = p.add_subparsers(dest="command", required=True)

    # submit
    ps = sub.add_parser("submit", help="Submit a new experiment + task")
    ps.add_argument("--hypothesis", required=True)
    ps.add_argument("--ev-score", type=float, required=True)
    ps.add_argument("--kind", required=True)
    ps.add_argument("--tag", action="append", help="Tag for the experiment (repeatable)")
    ps.add_argument("--owner", help="Owner (human or agent id)")
    ps.add_argument(
        "--payload",
        help="Inline JSON payload for the task (mutually exclusive with --payload-file)",
    )
    ps.add_argument(
        "--payload-file",
        help="Path to JSON file containing payload (mutually exclusive with --payload)",
    )
    ps.set_defaults(func=cmd_submit)

    # lease
    pl = sub.add_parser("lease", help="Lease the next eligible task")
    pl.set_defaults(func=cmd_lease)

    # complete
    pc = sub.add_parser("complete", help="Mark a leased task as completed")
    pc.add_argument("--task-id", required=True)
    pc.add_argument(
        "--success",
        action="store_true",
        help="Mark task as succeeded (default is failed if flag omitted)",
    )
    pc.add_argument("--summary", help="Short free-text summary of the outcome")
    pc.set_defaults(func=cmd_complete)

    # losses
    ploss = sub.add_parser(
        "losses", help="Recompute loss for all experiments (CI + monetization)"
    )
    ploss.set_defaults(func=cmd_losses)

    # list
    pll = sub.add_parser("list", help="List experiments with optional filters")
    pll.add_argument("--stage", help="Filter by stage")
    pll.add_argument("--status", help="Filter by status")
    pll.add_argument("--tag", help="Filter by tag")
    pll.set_defaults(func=cmd_list)

    return p


def main(argv: Any = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()

