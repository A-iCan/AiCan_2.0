#!/usr/bin/env python3
"""
Log Monetization Experiment Outcomes

Purpose: Log outcomes from outbound experiments (outreach → replies → calls → deals).

Usage:
    python3 scripts/log_outcome.py \
        --experiment-id "WARM_EMAIL_PROOF" \
        --channel "email" \
        --outreach 40 \
        --replies 6 \
        --calls 3 \
        --deals 1 \
        --revenue 1500

Output: Appends to DevAge/monetization/monetization_log_YYYYMMDD.csv
"""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
LOG_DIR = BASE_DIR / "DevAge" / "monetization"
LOG_DIR.mkdir(parents=True, exist_ok=True)


def log_outcome(
    experiment_id: str,
    channel: str,
    outreach: int,
    replies: int = 0,
    calls: int = 0,
    deals: int = 0,
    revenue: float = 0.0,
    notes: str = "",
) -> None:
    """Log experiment outcome to CSV."""
    today_str = datetime.now().strftime("%Y%m%d")
    log_file = LOG_DIR / f"monetization_log_{today_str}.csv"

    # Check if file exists and has header
    file_exists = log_file.exists()
    
    with open(log_file, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        
        # Write header if new file
        if not file_exists:
            writer.writerow([
                "timestamp",
                "experiment_id",
                "channel",
                "outreach",
                "replies",
                "calls",
                "deals",
                "revenue_usd",
                "notes",
            ])
        
        # Write data row
        writer.writerow([
            datetime.now().isoformat(),
            experiment_id,
            channel,
            outreach,
            replies,
            calls,
            deals,
            revenue,
            notes,
        ])
    
    print(f"✅ Logged outcome to {log_file}")
    print(f"   Experiment: {experiment_id}")
    print(f"   Channel: {channel}")
    print(f"   Outreach: {outreach} | Replies: {replies} | Calls: {calls} | Deals: {deals}")
    print(f"   Revenue: ${revenue:.2f}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Log monetization experiment outcomes"
    )
    parser.add_argument("--experiment-id", required=True, help="Experiment ID from EXPERIMENTS_MERGEPROOF.yaml")
    parser.add_argument("--channel", required=True, help="Channel (email, linkedin, etc.)")
    parser.add_argument("--outreach", type=int, required=True, help="Number of outreach messages sent")
    parser.add_argument("--replies", type=int, default=0, help="Number of replies received")
    parser.add_argument("--calls", type=int, default=0, help="Number of calls scheduled/completed")
    parser.add_argument("--deals", type=int, default=0, help="Number of deals closed")
    parser.add_argument("--revenue", type=float, default=0.0, help="Total revenue in USD")
    parser.add_argument("--notes", type=str, default="", help="Optional notes")
    
    args = parser.parse_args()
    
    log_outcome(
        experiment_id=args.experiment_id,
        channel=args.channel,
        outreach=args.outreach,
        replies=args.replies,
        calls=args.calls,
        deals=args.deals,
        revenue=args.revenue,
        notes=args.notes,
    )
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
