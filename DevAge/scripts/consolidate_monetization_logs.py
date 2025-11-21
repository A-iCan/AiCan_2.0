#!/usr/bin/env python3
"""
Consolidate Monetization Logs

Merges data from data/monetization/experiment_results.csv into
monetization/monetization_log_YYYYMM.csv to align with SOP requirements.

Usage:
    python3 scripts/consolidate_monetization_logs.py
"""

from __future__ import annotations

import csv
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

REPO_ROOT = Path(__file__).resolve().parents[1]
LEGACY_LOG = REPO_ROOT / "data" / "monetization" / "experiment_results.csv"
SOP_LOG = REPO_ROOT / "monetization" / f"monetization_log_{datetime.now(timezone.utc).strftime('%Y%m')}.csv"

# SOP required structure
SOP_HEADERS = ["ts", "experiment_id", "lead_id", "channel", "stage", "revenue", "time_spent_hours", "notes"]

# Legacy structure (from log_experiment_result.py)
LEGACY_HEADERS = ["timestamp_utc", "experiment_id", "channel", "outcome", "revenue_usd", "hours", "notes"]


def read_legacy_log(path: Path) -> List[Dict[str, str]]:
    """Read legacy log format."""
    if not path.exists():
        return []
    
    entries = []
    with path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            entries.append(row)
    return entries


def convert_to_sop_format(legacy_entry: Dict[str, str]) -> Dict[str, str]:
    """Convert legacy format to SOP format."""
    # Map legacy fields to SOP fields
    sop_entry = {
        "ts": legacy_entry.get("timestamp_utc", ""),
        "experiment_id": legacy_entry.get("experiment_id", ""),
        "lead_id": legacy_entry.get("experiment_id", "").lower().replace("_", "-"),  # Generate from experiment_id
        "channel": legacy_entry.get("channel", ""),
        "stage": legacy_entry.get("outcome", "sent"),  # outcome -> stage
        "revenue": legacy_entry.get("revenue_usd", "0.0"),
        "time_spent_hours": legacy_entry.get("hours", "0.0"),
        "notes": legacy_entry.get("notes", ""),
    }
    return sop_entry


def read_sop_log(path: Path) -> List[Dict[str, str]]:
    """Read existing SOP log (skip header)."""
    if not path.exists():
        return []
    
    entries = []
    with path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            entries.append(row)
    return entries


def write_sop_log(path: Path, entries: List[Dict[str, str]]) -> None:
    """Write SOP log with atomic write protocol."""
    path.parent.mkdir(parents=True, exist_ok=True)
    
    # Atomic write per SOP §5
    tmp_path = path.with_suffix(f".tmp.{Path(path).stat().st_ino if path.exists() else 0}")
    
    with tmp_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=SOP_HEADERS)
        writer.writeheader()
        for entry in entries:
            writer.writerow(entry)
    
    # Atomic move
    tmp_path.replace(path)


def main() -> int:
    print("🔄 Consolidating monetization logs...")
    print(f"   Legacy: {LEGACY_LOG}")
    print(f"   SOP:    {SOP_LOG}\n")
    
    # Read existing entries
    legacy_entries = read_legacy_log(LEGACY_LOG)
    sop_entries = read_sop_log(SOP_LOG)
    
    print(f"📊 Found {len(legacy_entries)} legacy entries")
    print(f"📊 Found {len(sop_entries)} existing SOP entries\n")
    
    # Convert legacy to SOP format
    converted = []
    for entry in legacy_entries:
        sop_entry = convert_to_sop_format(entry)
        converted.append(sop_entry)
    
    # Merge (avoid duplicates by timestamp + experiment_id)
    existing_keys = {(e["ts"], e["experiment_id"]) for e in sop_entries}
    new_entries = [e for e in converted if (e["ts"], e["experiment_id"]) not in existing_keys]
    
    if new_entries:
        print(f"✅ Adding {len(new_entries)} new entries to SOP log")
        all_entries = sop_entries + new_entries
        # Sort by timestamp
        all_entries.sort(key=lambda x: x["ts"])
        write_sop_log(SOP_LOG, all_entries)
        print(f"✅ Consolidated log written to: {SOP_LOG}")
        print(f"   Total entries: {len(all_entries)}")
    else:
        print("ℹ️  No new entries to add (all already in SOP log)")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())

