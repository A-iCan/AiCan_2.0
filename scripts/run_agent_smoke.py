#!/usr/bin/env python3
"""CLI wrapper around aican.health.agent_smoke.

Usage:

    python scripts/run_agent_smoke.py
    python scripts/run_agent_smoke.py --json

Exit codes:
    0 = all modules imported successfully
    1 = at least one import failed
"""

from __future__ import annotations

import argparse
import sys

from aican.health.agent_smoke import run_agent_smoke_checks, results_to_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run AiCan agent smoke checks.")
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print raw JSON (default is pretty JSON).",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    results = run_agent_smoke_checks()
    output = results_to_json(results)
    print(output)
    # If any import failed, we treat this as a failure for CI purposes.
    ok = all(r.import_ok for r in results.values())
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
