#!/usr/bin/env python3
"""
verify_monetization_metrics.py

Scientific guardrail ensuring monetization experiments produce structured data
for the AiCan Dev Scientific Method. Validates:

1. Structured JSONL log exists (DevAge/monetization/_generated/experiment_results.jsonl)
2. At least MIN_ENTRIES entries exist within MAX_AGE_HOURS window
3. Each entry includes required metrics + sample counts

Exit codes:
    0 -> evidence present and valid
    1 -> missing/invalid data
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List

LOG_PATH = Path("DevAge/monetization/_generated/experiment_results.jsonl")
MIN_ENTRIES = 1
MAX_AGE_HOURS = 72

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


def parse_timestamp(value: str) -> datetime:
    """Parse ISO-8601 timestamps with optional trailing Z.
    
    GUARD: Handles multiple timestamp formats to prevent validation failures.
    """
    if not isinstance(value, str):
        raise ValueError(f"Timestamp must be string, got {type(value)}: {value}")
    
    # Normalize Z suffix
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    
    # GUARD: Ensure timezone is present
    if "+" not in value and not value.endswith("+00:00"):
        # Try to parse and add UTC timezone
        try:
            dt = datetime.fromisoformat(value)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt
        except ValueError:
            raise ValueError(f"Invalid timestamp format (missing timezone): {value}. Expected ISO-8601 with timezone.")
    
    return datetime.fromisoformat(value)


def load_entries() -> List[Dict[str, Any]]:
    """Load structured log entries from JSONL file."""
    if not LOG_PATH.exists():
        raise FileNotFoundError(f"Structured log not found: {LOG_PATH}")

    entries: List[Dict[str, Any]] = []
    with LOG_PATH.open("r", encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, start=1):
            raw = line.strip()
            if not raw:
                continue
            try:
                entry = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON on line {line_no}: {exc}") from exc
            entries.append(entry)

    if not entries:
        raise ValueError("Structured log exists but contains no entries.")
    return entries


def validate_entry(entry: Dict[str, Any]) -> None:
    """Ensure entry contains required fields + metrics."""
    missing = REQUIRED_ROOT_KEYS - entry.keys()
    if missing:
        raise ValueError(f"Entry missing keys: {missing}")

    metrics = entry["metrics"]
    samples = entry["samples"]

    missing_metrics = REQUIRED_METRIC_KEYS - metrics.keys()
    if missing_metrics:
        raise ValueError(f"Entry {entry['experiment_id']} missing metric keys: {missing_metrics}")

    missing_samples = REQUIRED_SAMPLE_KEYS - samples.keys()
    if missing_samples:
        raise ValueError(f"Entry {entry['experiment_id']} missing sample keys: {missing_samples}")

    contacted = samples.get("contacted", 0)
    if contacted <= 0:
        raise ValueError(f"Entry {entry['experiment_id']} has non-positive contacted count: {contacted}")


def main() -> int:
    try:
        entries = load_entries()
    except (FileNotFoundError, ValueError) as exc:
        print(f"[LOSS] Monetization evidence invalid: {exc}", file=sys.stderr)
        return 1

    cutoff = datetime.now(timezone.utc) - timedelta(hours=MAX_AGE_HOURS)
    recent: List[Dict[str, Any]] = []
    for entry in entries:
        try:
            ts = parse_timestamp(entry["ts"])
        except Exception as exc:  # pragma: no cover - defensive
            print(f"[LOSS] Entry {entry} has invalid timestamp: {exc}", file=sys.stderr)
            return 1

        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        if ts >= cutoff:
            recent.append(entry)

    if len(recent) < MIN_ENTRIES:
        print(
            f"[LOSS] Not enough recent monetization entries: {len(recent)} "
            f"(need >= {MIN_ENTRIES} within last {MAX_AGE_HOURS}h)",
            file=sys.stderr,
        )
        return 1

    try:
        for entry in recent:
            validate_entry(entry)
    except ValueError as exc:
        print(f"[LOSS] Monetization entry invalid: {exc}", file=sys.stderr)
        return 1

    unique_experiments = {entry["experiment_id"] for entry in recent}
    total_contacts = sum(entry["samples"]["contacted"] for entry in recent)

    print("[OK ] Monetization evidence validated.")
    print(f"     Recent entries: {len(recent)}")
    print(f"     Unique experiments: {len(unique_experiments)} -> {sorted(unique_experiments)}")
    print(f"     Total leads contacted: {total_contacts}")
    return 0


if __name__ == "__main__":
    sys.exit(main())


