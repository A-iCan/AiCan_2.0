#!/usr/bin/env python3
"""
log_outcome.py

Simplified logging wrapper for experiment outcomes.
Reduces human error in CSV logging, ensuring the Bayesian feedback loop receives accurate data.
"""

import csv
import argparse
import sys
from datetime import datetime
from pathlib import Path
import yaml

# Paths
GENERATED_DIR = Path("DevAge/monetization/_generated")
CONFIG_PATH = Path("DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml")


def get_experiment_info(experiment_id: str) -> dict:
    """Get experiment channel and description from config."""
    try:
        with CONFIG_PATH.open("r") as f:
            data = yaml.safe_load(f)
        
        experiments = data.get("mergeproof", {}).get("experiments", [])
        exp = next((e for e in experiments if e.get("id") == experiment_id), {})
        
        return {
            "channel": exp.get("channel", experiment_id),
            "description": exp.get("description", ""),
        }
    except Exception as e:
        print(f"[WARNING] Could not load config: {e}", file=sys.stderr)
        return {
            "channel": experiment_id.split('_')[0] if '_' in experiment_id else experiment_id,
            "description": f"Outcome for {experiment_id}",
        }


def log_outcome(
    experiment_id: str,
    time_spent_hours: float,
    leads_contacted: int = 0,
    leads_responded: int = 0,
    calls_booked: int = 0,
    deals_closed: int = 0,
    revenue_realized: float = 0.0,
    notes: str = "",
):
    """Appends actual outcome data to today's CSV log file."""
    # Find today's log file
    today_str = datetime.now().strftime("%Y%m%d")
    log_file = GENERATED_DIR / f"monetization_log_{today_str}.csv"
    
    if not log_file.exists():
        print(f"[ERROR] Log file not found: {log_file}")
        print(f"[INFO] Run 'python3 scripts/monetization_sprint.py' first to generate today's log file.")
        return False
    
    # Get experiment info
    exp_info = get_experiment_info(experiment_id)
    
    # Read existing header to match format
    with log_file.open("r") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
    
    if not fieldnames:
        # Fallback to standard format
        fieldnames = [
            "date",
            "experiment_id",
            "channel",
            "time_spent_hours",
            "deals_closed",
            "revenue_realized",
            "notes",
        ]
    
    # Append outcome
    with log_file.open("a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        
        row = {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "experiment_id": experiment_id,
            "channel": exp_info["channel"],
            "time_spent_hours": time_spent_hours,
            "deals_closed": deals_closed,
            "revenue_realized": revenue_realized,
            "notes": notes,
        }
        
        # Add optional fields if they exist in schema
        if "leads_contacted" in fieldnames:
            row["leads_contacted"] = leads_contacted
        if "leads_responded" in fieldnames:
            row["leads_responded"] = leads_responded
        if "calls_booked" in fieldnames:
            row["calls_booked"] = calls_booked
        
        writer.writerow(row)
    
    print(f"✅ [LOGGING SUCCESS] Outcome for {experiment_id} logged to {log_file.name}")
    print(f"   Time: {time_spent_hours}h | Contacted: {leads_contacted} | Responded: {leads_responded} | Calls: {calls_booked} | Deals: {deals_closed} | Revenue: ${revenue_realized:.2f}")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Log experiment outcomes to CSV for Bayesian learning."
    )
    parser.add_argument("--id", required=True, help="Experiment ID (e.g., LINKEDIN_DMS)")
    parser.add_argument("--time", type=float, required=True, help="Time spent in hours")
    parser.add_argument("--contacted", type=int, default=0, help="Number of leads contacted")
    parser.add_argument("--responded", type=int, default=0, help="Number of leads who responded")
    parser.add_argument("--calls", type=int, default=0, help="Number of calls booked")
    parser.add_argument("--deals", type=int, default=0, help="Number of deals closed")
    parser.add_argument("--revenue", type=float, default=0.0, help="Total revenue realized ($)")
    parser.add_argument("--notes", type=str, default="", help="Any notes or observations")
    
    args = parser.parse_args()
    
    success = log_outcome(
        experiment_id=args.id,
        time_spent_hours=args.time,
        leads_contacted=args.contacted,
        leads_responded=args.responded,
        calls_booked=args.calls,
        deals_closed=args.deals,
        revenue_realized=args.revenue,
        notes=args.notes,
    )
    
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())

