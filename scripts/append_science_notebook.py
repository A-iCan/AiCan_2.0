#!/usr/bin/env python3
"""
Append a single experiment run to the science notebook JSONL
for a given project (e.g. P001_MERGEPROOF).
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

import yaml  # ensure PyYAML is installed


def load_yaml(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--experiment-id", required=True)
    parser.add_argument("--baseline", required=True)
    parser.add_argument("--after", required=True)
    parser.add_argument("--time-hours", type=float, required=True)
    parser.add_argument("--customer", required=False)
    parser.add_argument("--note", required=False)
    args = parser.parse_args(argv)

    projects = load_yaml(Path("DevAge/monetization/PROJECTS.yaml"))
    project = projects["projects"].get(args.project_id)
    if project is None:
        raise SystemExit(f"Unknown project-id: {args.project_id}")

    notebook_path_str = project.get("science_notebook")
    if not notebook_path_str:
        raise SystemExit(f"Project {args.project_id} has no science_notebook configured")

    notebook_path = Path(notebook_path_str)
    notebook_path.parent.mkdir(parents=True, exist_ok=True)

    baseline = load_json(Path(args.baseline))
    after = load_json(Path(args.after))

    # Optional: load EV config for the experiment to compute ev_per_hour
    ev_per_hour = None
    try:
        experiments = load_yaml(Path("DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml"))
        exp = experiments["experiments"].get(args.experiment_id)
        if exp and "ev_per_hour" in exp:
            ev_per_hour = float(exp["ev_per_hour"])
    except FileNotFoundError:
        pass

    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "project_id": args.project_id,
        "experiment_id": args.experiment_id,
        "customer": args.customer,
        "note": args.note,
        "time_hours": args.time_hours,
        "ev_per_hour": ev_per_hour,
        "baseline": baseline,
        "after": after,
    }

    with notebook_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")

    print(f"Appended science record to {notebook_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
