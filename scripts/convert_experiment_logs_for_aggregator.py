#!/usr/bin/env python3
"""
Convert experiment_results.csv to monetization_log_*.csv format for aggregator.

Bridge script to convert log_experiment_result.py output to aggregator input format.
"""

import csv
from datetime import datetime
from pathlib import Path

RESULTS_PATH = Path("data/monetization/experiment_results.csv")
OUTPUT_DIR = Path("DevAge/monetization/_generated")
OUTPUT_FILE = OUTPUT_DIR / f"monetization_log_{datetime.now().strftime('%Y%m%d')}.csv"


def convert_logs() -> None:
    """Convert experiment_results.csv to aggregator format."""
    if not RESULTS_PATH.exists():
        print(f"⚠️  No experiment results found at {RESULTS_PATH}")
        return
    
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    # Read experiment results
    with open(RESULTS_PATH) as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    
    if not rows:
        print("⚠️  No experiment data to convert")
        return
    
    # Convert to aggregator format
    # Input: timestamp_utc,experiment_id,channel,outcome,revenue_usd,hours,notes
    # Output: date,experiment_id,channel,time_spent_hours,deals_closed,revenue_realized,notes
    output_rows = []
    for row in rows:
        # Parse timestamp to get date
        ts = row.get("timestamp_utc", "")
        try:
            dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            date = dt.strftime("%Y-%m-%d")
        except:
            date = datetime.now().strftime("%Y-%m-%d")
        
        # Map fields
        output_row = {
            "date": date,
            "experiment_id": row.get("experiment_id", ""),
            "channel": row.get("channel", ""),
            "time_spent_hours": row.get("hours", "0"),
            "deals_closed": "1" if row.get("outcome", "").lower() in ["closed", "won", "deal"] else "0",
            "revenue_realized": row.get("revenue_usd", "0"),
            "notes": row.get("notes", ""),
        }
        output_rows.append(output_row)
    
    # Write to aggregator format
    file_exists = OUTPUT_FILE.exists()
    with open(OUTPUT_FILE, "a" if file_exists else "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["date", "experiment_id", "channel", "time_spent_hours", "deals_closed", "revenue_realized", "notes"]
        )
        if not file_exists:
            writer.writeheader()
        writer.writerows(output_rows)
    
    print(f"✅ Converted {len(output_rows)} rows to {OUTPUT_FILE}")


if __name__ == "__main__":
    convert_logs()

