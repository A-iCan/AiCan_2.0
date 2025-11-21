#!/usr/bin/env python3
"""
Verify monetization evidence exists and is valid for Guardrail 0.

This script checks that:
1. experiment_results.jsonl exists at DevAge/monetization/_generated/experiment_results.jsonl
2. Contains at least one valid entry
3. Has at least one entry within the last 72 hours (configurable)

Exit codes:
  0: Evidence validated
  1: Evidence missing or invalid
  10: Evidence exists but stale (warning only if --allow-empty)
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

# Configuration
DEVAGE_ROOT = Path(os.environ.get("DEVAGE_ROOT", Path(__file__).resolve().parents[1]))
JSONL_PATH = DEVAGE_ROOT / "monetization" / "_generated" / "experiment_results.jsonl"
MIN_ENTRIES = 1
RECENT_HOURS = 72


def load_jsonl_entries() -> list:
    """Load and parse JSONL entries."""
    if not JSONL_PATH.exists():
        return []
    
    entries = []
    try:
        with JSONL_PATH.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                    entries.append(entry)
                except json.JSONDecodeError as exc:
                    print(f"[WARN] Skipping invalid JSON line: {exc}", file=sys.stderr)
    except Exception as exc:
        print(f"[ERROR] Failed to read {JSONL_PATH}: {exc}", file=sys.stderr)
        return []
    
    return entries


def parse_timestamp(ts_str: str) -> datetime:
    """Parse ISO timestamp string to datetime."""
    try:
        if ts_str.endswith("Z"):
            ts_str = ts_str[:-1] + "+00:00"
        dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except (ValueError, AttributeError):
        return datetime.now(timezone.utc)


def validate_entries(entries: list, allow_empty: bool = False, recent_hours: int = 72) -> tuple[bool, str]:
    """
    Validate entries meet requirements.
    Returns (is_valid, message)
    """
    if not entries:
        if allow_empty:
            return True, "[WARN] No monetization entries found (allow-empty enabled)"
        return False, "[LOSS] Structured log exists but contains no entries."
    
    # Check for required fields
    valid_entries = []
    for i, entry in enumerate(entries):
        if not isinstance(entry, dict):
            continue
        if "experiment_id" not in entry:
            continue
        if "samples" not in entry or not isinstance(entry["samples"], dict):
            continue
        if "contacted" not in entry["samples"]:
            continue
        if entry["samples"]["contacted"] <= 0:
            continue
        valid_entries.append(entry)
    
    if not valid_entries:
        if allow_empty:
            return True, "[WARN] No valid monetization entries found (allow-empty enabled)"
        return False, "[LOSS] All entries invalid (missing required fields or contacted <= 0)."
    
    # Check for recent entries
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=recent_hours)
    recent_entries = []
    
    for entry in valid_entries:
        ts_str = entry.get("ts") or entry.get("timestamp")
        if not ts_str:
            continue
        try:
            ts = parse_timestamp(ts_str)
            if ts >= cutoff:
                recent_entries.append(entry)
        except Exception:
            continue
    
    if not recent_entries:
        if allow_empty:
            return True, f"[WARN] No entries within last {recent_hours}h (allow-empty enabled)"
        return False, f"[LOSS] No monetization entries within last {recent_hours} hours."
    
    # Summary
    total_contacted = sum(e.get("samples", {}).get("contacted", 0) for e in recent_entries)
    total_revenue = sum(e.get("metrics", {}).get("revenue_total", 0) for e in recent_entries)
    
    return True, (
        f"[OK ] Monetization evidence validated.\n"
        f"   Recent entries: {len(recent_entries)}/{len(valid_entries)} (last {recent_hours}h)\n"
        f"   Total leads contacted: {total_contacted}\n"
        f"   Total revenue: ${total_revenue:.2f}"
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify monetization evidence for Guardrail 0"
    )
    parser.add_argument(
        "--allow-empty",
        action="store_true",
        help="Treat missing/empty evidence as warning instead of failure",
    )
    parser.add_argument(
        "--recent-hours",
        type=int,
        default=RECENT_HOURS,
        help=f"Hours window for 'recent' entries (default: {RECENT_HOURS})",
    )
    args = parser.parse_args()
    
    # Check file existence
    if not JSONL_PATH.exists():
        msg = f"[LOSS] Structured log not found: {JSONL_PATH}"
        if args.allow_empty:
            print(msg + " (allow-empty enabled, treating as warning)", file=sys.stderr)
            return 0
        print(msg, file=sys.stderr)
        return 1
    
    # Load and validate
    entries = load_jsonl_entries()
    is_valid, message = validate_entries(entries, allow_empty=args.allow_empty, recent_hours=args.recent_hours)
    
    if is_valid:
        print(message)
        return 0
    else:
        print(message, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

