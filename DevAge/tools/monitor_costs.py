#!/usr/bin/env python3
"""
Simple cost/event monitor for E1 experiments.

- Tails the main bus file and prints any entries that include cost fields
  (cost_estimate, actual_cost) or an experiment.id matching E1.
- Intended as a lightweight, local observability tool during the beta.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Dict, Any, Iterable


BUS_PATH = Path(os.environ.get("AICAN_BUS_PATH", "/Users/nguythe/DevAge/bus/message_bus.jsonl"))


def iter_lines(path: Path) -> Iterable[str]:
    if not path.exists():
        print(f"[monitor_costs] Bus file not found: {path}", file=sys.stderr)
        return []
    with path.open("r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            yield line


def interesting(entry: Dict[str, Any]) -> bool:
    exp = entry.get("experiment") or {}
    cost_est = entry.get("cost_estimate")
    actual_cost = entry.get("actual_cost")
    if cost_est is not None or actual_cost is not None:
        return True
    if isinstance(exp, dict) and str(exp.get("id", "")).startswith("E1"):
        return True
    return False


def main() -> None:
    print(f"[monitor_costs] Scanning {BUS_PATH} for E1 and cost events...")
    count = 0
    for line in iter_lines(BUS_PATH):
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(entry, dict):
            continue
        if interesting(entry):
            count += 1
            print(json.dumps(entry, indent=2))
    print(f"[monitor_costs] Done. Found {count} E1/cost-related entries.")


if __name__ == "__main__":
    main()


