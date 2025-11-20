#!/usr/bin/env python3
"""
validate_jsonl_schema.py

GUARD: Validates JSONL schema before verification to catch issues early.
Prevents invalid entries from accumulating in the log.

Usage:
    python3 scripts/validate_jsonl_schema.py [--fix]
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

LOG_PATH = Path("DevAge/monetization/_generated/experiment_results.jsonl")

REQUIRED_ROOT_KEYS = {"ts", "experiment_id", "channel", "metrics", "samples"}
REQUIRED_METRIC_KEYS = {
    "response_rate",
    "meeting_rate",
    "deal_rate",
    "revenue_per_contact",
    "revenue_total",
}
REQUIRED_SAMPLE_KEYS = {
    "contacted",
    "responded",
    "calls",
    "deals",
    "time_spent_hours",
}


def validate_timestamp(ts: str) -> bool:
    """Validate timestamp has timezone."""
    if not isinstance(ts, str):
        return False
    return "+" in ts or ts.endswith("Z") or ts.endswith("+00:00")


def validate_entry(entry: Dict[str, Any], line_no: int) -> tuple[bool, str]:
    """Validate a single entry. Returns (is_valid, error_message)."""
    # Check required root keys
    missing = REQUIRED_ROOT_KEYS - entry.keys()
    if missing:
        return False, f"Line {line_no}: Missing keys: {missing}"
    
    # Check timestamp format
    ts = entry.get("ts", "")
    if not validate_timestamp(ts):
        return False, f"Line {line_no}: Invalid timestamp (missing timezone): {ts}"
    
    # Check metrics
    metrics = entry.get("metrics", {})
    missing_metrics = REQUIRED_METRIC_KEYS - metrics.keys()
    if missing_metrics:
        return False, f"Line {line_no}: Missing metric keys: {missing_metrics}"
    
    # Check samples
    samples = entry.get("samples", {})
    missing_samples = REQUIRED_SAMPLE_KEYS - samples.keys()
    if missing_samples:
        return False, f"Line {line_no}: Missing sample keys: {missing_samples}"
    
    return True, ""


def main() -> int:
    """Validate JSONL file schema."""
    if not LOG_PATH.exists():
        print(f"[OK ] Log file doesn't exist yet: {LOG_PATH}", file=sys.stderr)
        return 0
    
    valid_entries: List[str] = []
    invalid_count = 0
    
    with LOG_PATH.open("r", encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, start=1):
            raw = line.strip()
            if not raw:
                continue
            
            try:
                entry = json.loads(raw)
            except json.JSONDecodeError as exc:
                print(f"[FAIL] Line {line_no}: Invalid JSON: {exc}", file=sys.stderr)
                invalid_count += 1
                continue
            
            is_valid, error = validate_entry(entry, line_no)
            if is_valid:
                valid_entries.append(raw)
            else:
                print(f"[FAIL] {error}", file=sys.stderr)
                invalid_count += 1
    
    if invalid_count > 0:
        print(f"\n[FAIL] Found {invalid_count} invalid entries out of {len(valid_entries) + invalid_count} total", file=sys.stderr)
        
        # Option to fix: rewrite with only valid entries
        if "--fix" in sys.argv:
            print("[FIX ] Rewriting log with only valid entries...", file=sys.stderr)
            with LOG_PATH.open("w", encoding="utf-8") as fh:
                for entry in valid_entries:
                    fh.write(entry + "\n")
            print(f"[OK ] Rewrote log with {len(valid_entries)} valid entries", file=sys.stderr)
            return 0
        else:
            print("[HINT] Run with --fix to automatically remove invalid entries", file=sys.stderr)
            return 1
    
    print(f"[OK ] All {len(valid_entries)} entries are valid", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())

