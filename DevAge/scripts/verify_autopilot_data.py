#!/usr/bin/env python3
"""
Verify Autopilot Can Read Consolidated Log

Checks if Monetization Autopilot can read the consolidated monetization log
and calculates basic metrics to verify data integrity.

Usage:
    python3 scripts/verify_autopilot_data.py
"""

from __future__ import annotations

import csv
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

REPO_ROOT = Path(__file__).resolve().parents[1]
SOP_LOG = REPO_ROOT / "monetization" / f"monetization_log_{datetime.now(timezone.utc).strftime('%Y%m')}.csv"
LEGACY_LOG = REPO_ROOT / "data" / "monetization" / "experiment_results.csv"


def read_sop_log(path: Path) -> List[Dict[str, str]]:
    """Read SOP format log."""
    if not path.exists():
        return []
    
    entries = []
    with path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            entries.append(row)
    return entries


def calculate_metrics(entries: List[Dict[str, str]]) -> Dict:
    """Calculate basic metrics from log entries."""
    by_experiment = defaultdict(lambda: {"sent": 0, "replied": 0, "meeting": 0, "revenue": 0.0, "hours": 0.0})
    
    for entry in entries:
        exp_id = entry.get("experiment_id", "").upper()
        stage = entry.get("stage", "").lower()
        revenue = float(entry.get("revenue", "0.0") or "0.0")
        hours = float(entry.get("time_spent_hours", "0.0") or "0.0")
        
        if exp_id:
            by_experiment[exp_id]["hours"] += hours
            by_experiment[exp_id]["revenue"] += revenue
            
            if stage == "sent":
                by_experiment[exp_id]["sent"] += 1
            elif "reply" in stage or "replied" in stage:
                by_experiment[exp_id]["replied"] += 1
            elif "meeting" in stage or "call" in stage:
                by_experiment[exp_id]["meeting"] += 1
    
    # Calculate EV per hour
    metrics = {}
    for exp_id, data in by_experiment.items():
        if data["hours"] > 0:
            ev_per_hour = data["revenue"] / data["hours"]
        else:
            ev_per_hour = 0.0
        
        metrics[exp_id] = {
            **data,
            "ev_per_hour": ev_per_hour,
            "reply_rate": data["replied"] / data["sent"] if data["sent"] > 0 else 0.0,
        }
    
    return metrics


def main() -> int:
    print("🔍 Verifying Autopilot Data Readiness\n")
    
    # Read SOP log
    sop_entries = read_sop_log(SOP_LOG)
    print(f"📊 SOP Log: {SOP_LOG}")
    print(f"   Entries: {len(sop_entries)}\n")
    
    if not sop_entries:
        print("❌ SOP log is empty - Autopilot cannot read data")
        return 1
    
    # Calculate metrics
    metrics = calculate_metrics(sop_entries)
    
    print("📈 Experiment Metrics:")
    print("-" * 80)
    for exp_id, data in sorted(metrics.items()):
        print(f"\n{exp_id}:")
        print(f"  Sent:      {data['sent']}")
        print(f"  Replied:   {data['replied']}")
        print(f"  Meetings:  {data['meeting']}")
        print(f"  Revenue:   ${data['revenue']:.2f}")
        print(f"  Hours:     {data['hours']:.2f}")
        print(f"  EV/Hour:   ${data['ev_per_hour']:.2f}")
        print(f"  Reply Rate: {data['reply_rate']*100:.1f}%")
    
    # Check for real sales data
    mp_entries = [e for e in sop_entries if "MP_CI_STARTER" in e.get("experiment_id", "").upper()]
    real_sales = [e for e in mp_entries if e.get("stage") == "sent"]
    
    print(f"\n✅ Real Sales Data:")
    print(f"   MP_CI_STARTER entries: {len(mp_entries)}")
    print(f"   Sent touches: {len(real_sales)}")
    
    if len(real_sales) >= 1:
        print(f"\n✅ Autopilot can read data (n≥1 condition met)")
        print(f"   Latest entry: {real_sales[-1].get('ts', 'unknown')}")
        return 0
    else:
        print(f"\n⚠️  No real sales data found (n=0)")
        return 1


if __name__ == "__main__":
    sys.exit(main())

