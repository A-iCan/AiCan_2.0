#!/usr/bin/env python3
"""
Update Experiment Config with Real Data

Reads monetization log and updates EXPERIMENTS_MERGEPROOF.yaml with
real execution data (n, contacts, conversion rates).

Usage:
    python3 scripts/update_experiment_with_real_data.py --experiment-id mp_ci_starter_399_email_cto
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

REPO_ROOT = Path(__file__).resolve().parents[1]
MONETIZATION_LOG = REPO_ROOT / "monetization" / f"monetization_log_{datetime.now(timezone.utc).strftime('%Y%m')}.csv"
EXPERIMENTS_CONFIG = REPO_ROOT / "monetization" / "EXPERIMENTS_MERGEPROOF.yaml"


def read_log_entries(experiment_id: str) -> List[Dict[str, str]]:
    """Read log entries for specific experiment."""
    if not MONETIZATION_LOG.exists():
        return []
    
    entries = []
    with MONETIZATION_LOG.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if experiment_id.upper() in row.get("experiment_id", "").upper():
                entries.append(row)
    
    return entries


def calculate_real_metrics(entries: List[Dict[str, str]]) -> Dict:
    """Calculate real metrics from log entries."""
    sent = sum(1 for e in entries if e.get("stage", "").lower() == "sent")
    replied = sum(1 for e in entries if "reply" in e.get("stage", "").lower())
    meeting = sum(1 for e in entries if "meeting" in e.get("stage", "").lower() or "call" in e.get("stage", "").lower())
    revenue = sum(float(e.get("revenue", "0.0") or "0.0") for e in entries)
    hours = sum(float(e.get("time_spent_hours", "0.0") or "0.0") for e in entries)
    
    return {
        "contacts": sent,
        "replied": replied,
        "meetings": meeting,
        "revenue": revenue,
        "hours": hours,
        "reply_rate": replied / sent if sent > 0 else 0.0,
        "meeting_rate": meeting / replied if replied > 0 else 0.0,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Update experiment config with real data")
    parser.add_argument("--experiment-id", required=True, help="Experiment ID to update")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without writing")
    args = parser.parse_args()
    
    entries = read_log_entries(args.experiment_id)
    
    if not entries:
        print(f"❌ No entries found for experiment: {args.experiment_id}")
        return 1
    
    metrics = calculate_real_metrics(entries)
    
    print(f"📊 Real Metrics for {args.experiment_id}:")
    print(f"   Contacts (sent): {metrics['contacts']}")
    print(f"   Replied: {metrics['replied']}")
    print(f"   Meetings: {metrics['meetings']}")
    print(f"   Revenue: ${metrics['revenue']:.2f}")
    print(f"   Hours: {metrics['hours']:.2f}")
    print(f"   Reply Rate: {metrics['reply_rate']*100:.1f}%")
    print(f"   Meeting Rate: {metrics['meeting_rate']*100:.1f}%")
    
    if args.dry_run:
        print("\n[DRY RUN] Would update EXPERIMENTS_MERGEPROOF.yaml")
    else:
        print("\n⚠️  Manual update required - edit EXPERIMENTS_MERGEPROOF.yaml with these metrics")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())

