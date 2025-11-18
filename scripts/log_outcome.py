#!/usr/bin/env python3
"""
Log Monetization Experiment Outcome
Updates CSV log with actual results for adaptive loop

Usage:
    python3 scripts/log_outcome.py --id LINKEDIN_DMS_WARM --contacted 20 --responded 5 --calls 2 --deals 1 --revenue 1000 --time 1.5 --notes "Day 2 execution"
"""

import argparse
import csv
import sys
from datetime import datetime
from pathlib import Path

LOG_DIR = Path("DevAge/monetization/_generated")


def log_outcome(
    experiment_id: str,
    contacted: int,
    responded: int = 0,
    calls: int = 0,
    deals: int = 0,
    revenue: float = 0.0,
    time_spent: float = 0.0,
    notes: str = ""
):
    """Log experiment outcome to CSV."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    
    # Find or create today's log file
    today = datetime.now().strftime("%Y%m%d")
    log_file = LOG_DIR / f"monetization_log_{today}.csv"
    
    # Check if file exists and has header
    file_exists = log_file.exists()
    
    with open(log_file, 'a', newline='') as f:
        fieldnames = [
            "date",
            "experiment_id",
            "channel",
            "time_spent_hours",
            "leads_contacted",
            "responses_received",
            "calls_booked",
            "deals_closed",
            "revenue_realized",
            "notes",
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        
        if not file_exists:
            writer.writeheader()
        
        writer.writerow({
            "date": datetime.now().isoformat(),
            "experiment_id": experiment_id,
            "channel": experiment_id,  # Will be updated from config
            "time_spent_hours": time_spent,
            "leads_contacted": contacted,
            "responses_received": responded,
            "calls_booked": calls,
            "deals_closed": deals,
            "revenue_realized": revenue,
            "notes": notes,
        })
    
    print(f"✅ Logged outcome to {log_file}")
    print(f"   Experiment: {experiment_id}")
    print(f"   Contacted: {contacted}, Responded: {responded}, Calls: {calls}, Deals: {deals}")
    print(f"   Revenue: ${revenue:.2f}, Time: {time_spent}h")
    
    # Calculate conversion rates
    if contacted > 0:
        lead_to_call = calls / contacted
        call_to_deal = deals / calls if calls > 0 else 0
        print(f"   P(Lead→Call): {lead_to_call:.1%}")
        print(f"   P(Call→Deal): {call_to_deal:.1%}")
        print(f"   ⚠️  n={contacted} {'✅ (n≥30)' if contacted >= 30 else '⚠️  (n<30, need more samples)'}")


def main():
    parser = argparse.ArgumentParser(description="Log monetization experiment outcome")
    parser.add_argument("--id", required=True, help="Experiment ID")
    parser.add_argument("--contacted", type=int, required=True, help="Number of leads contacted")
    parser.add_argument("--responded", type=int, default=0, help="Number of responses received")
    parser.add_argument("--calls", type=int, default=0, help="Number of calls booked")
    parser.add_argument("--deals", type=int, default=0, help="Number of deals closed")
    parser.add_argument("--revenue", type=float, default=0.0, help="Revenue realized ($)")
    parser.add_argument("--time", type=float, required=True, help="Time spent (hours)")
    parser.add_argument("--notes", default="", help="Additional notes")
    
    args = parser.parse_args()
    
    log_outcome(
        experiment_id=args.id,
        contacted=args.contacted,
        responded=args.responded,
        calls=args.calls,
        deals=args.deals,
        revenue=args.revenue,
        time_spent=args.time,
        notes=args.notes,
    )


if __name__ == "__main__":
    main()
