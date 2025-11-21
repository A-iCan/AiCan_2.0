#!/usr/bin/env python3
"""
Monetization experiment schema checker.

Validates markdown files inside experiments/monetization/ and writes a JSON
index for downstream automation. Intended to run inside Scientific Gate.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Dict, List

REQUIRED_FIELDS = [
    "**ID**",
    "**Title**",
    "**Owner**",
    "**Status**",
    "**Hypothesis**",
    "**Expected Value (EV)**",
    "**Experiment Design**",
    "**Metrics**",
    "**Results**",
]

STATUS_VALUES = {"draft", "running", "completed", "pruned"}
ID_REGEX = re.compile(r"\*\*ID\*\*:\s*(M-\d{8}-\d{3})")
STATUS_REGEX = re.compile(r"\*\*Status\*\*:\s*([A-Za-z]+)")


def parse_field(pattern: re.Pattern[str], text: str) -> str | None:
    match = pattern.search(text)
    if not match:
        return None
    return match.group(1).strip()


def check_file(path: Path) -> Dict[str, str | List[str]]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    errors: List[str] = []

    for marker in REQUIRED_FIELDS:
        if marker not in text:
            errors.append(f"{path.name}: missing field {marker}")

    exp_id = parse_field(ID_REGEX, text)
    if not exp_id:
        errors.append(f"{path.name}: invalid or missing ID (expected M-YYYYMMDD-###)")

    status = parse_field(STATUS_REGEX, text)
    if not status:
        errors.append(
            f"{path.name}: missing Status field (expected one of {sorted(STATUS_VALUES)})"
        )
    elif status.lower() not in STATUS_VALUES:
        errors.append(
            f"{path.name}: invalid Status '{status}' (expected one of {sorted(STATUS_VALUES)})"
        )

    return {
        "path": str(path),
        "id": exp_id or "",
        "status": status or "",
        "errors": errors,
    }


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    experiments_dir = repo_root / "experiments" / "monetization"

    if not experiments_dir.exists():
        print("experiments/monetization not found; skipping check.")
        return 0

    md_files = sorted(experiments_dir.glob("*.md"))
    if not md_files:
        print("No monetization experiment files found; skipping check.")
        return 0

    results = []
    all_errors: List[str] = []

    for md in md_files:
        if not md.name.startswith("M-"):
            continue  # skip README or other helper files
        res = check_file(md)
        results.append(res)
        all_errors.extend(res["errors"])

    index_path = experiments_dir / "index.json"
    with index_path.open("w", encoding="utf-8") as handle:
        json.dump(results, handle, indent=2, ensure_ascii=False)

    if all_errors:
        print("Monetization experiment schema check failed:")
        for err in all_errors:
            print(f" - {err}")
        return 1

    print("Monetization experiment schema check passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

