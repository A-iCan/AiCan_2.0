#!/usr/bin/env python3
"""
Log monetization experiment outcomes to CSV for Bayesian feedback loop.
Usage: python scripts/log_outcome.py --id EXPERIMENT_ID --contacted N --responded N --calls N --time HOURS --notes "notes"
"""
import argparse
import csv
import json
import os
from datetime import datetime
from pathlib import Path

# Configuration
DEVAGE_ROOT = Path(os.environ.get("DEVAGE_ROOT", Path(__file__).resolve().parents[1]))
CSV_FILE = DEVAGE_ROOT / "monetization" / "_generated" / f"monetization_log_{datetime.now().strftime('%Y%m%d')}.csv"
CONFIG_PATH = DEVAGE_ROOT / "monetization" / "EXPERIMENTS_MERGEPROOF.yaml"


def _default_experiments():
    """Fallback metadata if config is missing."""
    return {
        "experiments": [
            {
                "id": "LINKEDIN_DMS",
                "channel": "LinkedIn DMs – warm",
                "baseline_ev_per_hour": 720.0,
                "expected_revenue_per_conversion": 1000.0,
                "default_time_hours": 1.5,
                "aliases": [],
                "type": "dm",
            },
            {
                "id": "WARM_EMAIL",
                "channel": "Warm email outreach",
                "baseline_ev_per_hour": 500.0,
                "expected_revenue_per_conversion": 1000.0,
                "default_time_hours": 2.0,
                "aliases": [],
                "type": "outreach",
            },
            {
                "id": "HN_SHOW_MERGEPROOF",
                "channel": "Hacker News – Show HN: MergeProof",
                "baseline_ev_per_hour": 415.8,
                "expected_revenue_per_conversion": 1200.0,
                "default_time_hours": 2.0,
                "aliases": ["HN_SHOW", "HN_SHOW_AUDIT"],
                "type": "post",
            },
        ]
    }


def load_experiment_config():
    """Load experiment metadata with alias support."""
    data = _default_experiments()
    if CONFIG_PATH.exists():
        try:
            with CONFIG_PATH.open("r", encoding="utf-8") as fp:
                data = json.load(fp)
        except json.JSONDecodeError as exc:
            print(f"⚠️  Warning: Could not parse {CONFIG_PATH}: {exc}. Falling back to defaults.")
    experiments = {}
    for exp in data.get("experiments", []):
        entry = {
            "id": exp["id"],
            "name": exp.get("channel", exp["id"]),
            "platform": exp.get("channel", exp["id"]),
            "type": exp.get("type", "outreach"),
            "ev_per_hour": exp.get("baseline_ev_per_hour", 0.0),
            "expected_revenue_per_conversion": exp.get("expected_revenue_per_conversion", 1000.0),
        }
        experiments[entry["id"]] = entry
        for alias in exp.get("aliases", []):
            experiments[alias] = entry
    return experiments


EXPERIMENT_METADATA = load_experiment_config()


def load_existing_data():
    """Load existing CSV data to determine rank."""
    if not CSV_FILE.exists():
        return []

    rows = []
    with open(CSV_FILE, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return rows


def calculate_rank(canonical_id, existing_rows):
    """Calculate rank based on EV/hour."""
    ev_per_hour = EXPERIMENT_METADATA.get(canonical_id, {}).get("ev_per_hour", 0)

    # Get all unique EV/hour values and sort descending
    ev_values = [
        EXPERIMENT_METADATA.get(row.get("experiment_id", ""), {}).get("ev_per_hour", 0)
        for row in existing_rows
        if row.get("experiment_id")
    ]
    ev_values.append(ev_per_hour)
    ev_values = sorted(set(ev_values), reverse=True)

    return ev_values.index(ev_per_hour) + 1


def log_outcome(experiment_id, contacted, responded, calls, time_hours, notes):
    """Log experiment outcome to CSV."""
    metadata = EXPERIMENT_METADATA.get(experiment_id)
    if metadata is None:
        available = sorted({entry["id"] for entry in EXPERIMENT_METADATA.values()})
        print(f"⚠️  Warning: Unknown experiment_id: {experiment_id}")
        print(f"Available (including aliases): {available}")
        return False
    canonical_id = metadata["id"]

    # Load existing data
    existing_rows = load_existing_data()

    # Calculate metrics
    response_rate = (responded / contacted * 100) if contacted > 0 else 0
    call_rate = (calls / contacted * 100) if contacted > 0 else 0

    # Estimate revenue (conservative: 50% close rate on calls)
    estimated_deals = calls * 0.5  # 50% close rate
    estimated_revenue = estimated_deals * metadata.get("expected_revenue_per_conversion", 1000.0)

    # Calculate rank
    rank = calculate_rank(canonical_id, existing_rows)

    # Prepare row
    timestamp = datetime.now().isoformat()
    row = {
        "timestamp": timestamp,
        "experiment_id": canonical_id,
        "experiment_name": metadata["name"],
        "platform": metadata["platform"],
        "type": metadata["type"],
        "time_hours": time_hours,
        "reach": contacted,  # contacted = reach for outreach
        "ctr": response_rate / 100,  # response rate as CTR proxy
        "conversion_rate": call_rate / 100,  # call rate as conversion proxy
        "expected_clicks": responded,
        "expected_conversions": calls,
        "expected_revenue": estimated_revenue,
        "ev_per_hour": metadata["ev_per_hour"],
        "rank": rank,
        "executed": "YES",
        "actual_clicks": responded,
        "actual_conversions": calls,
        "actual_revenue": estimated_revenue,
        "notes": notes,
    }

    # Ensure CSV file exists with headers
    file_exists = CSV_FILE.exists()
    fieldnames = [
        "timestamp",
        "experiment_id",
        "experiment_name",
        "platform",
        "type",
        "time_hours",
        "reach",
        "ctr",
        "conversion_rate",
        "expected_clicks",
        "expected_conversions",
        "expected_revenue",
        "ev_per_hour",
        "rank",
        "executed",
        "actual_clicks",
        "actual_conversions",
        "actual_revenue",
        "notes",
    ]

    # Write row
    CSV_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(CSV_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)

    print(f"✅ Logged outcome for {canonical_id}:")
    print(f"   - Contacted: {contacted}")
    print(f"   - Responded: {responded} ({response_rate:.1f}%)")
    print(f"   - Calls: {calls} ({call_rate:.1f}%)")
    print(f"   - Time: {time_hours}h")
    print(f"   - Estimated Revenue: ${estimated_revenue:.2f}")
    print(f"   - CSV: {CSV_FILE}")

    return True


def main():
    parser = argparse.ArgumentParser(description="Log monetization experiment outcomes")
    parser.add_argument("--id", required=True, help="Experiment ID or alias (e.g., LINKEDIN_DMS)")
    parser.add_argument("--contacted", type=int, required=True, help="Number of contacts reached")
    parser.add_argument("--responded", type=int, default=0, help="Number of responses")
    parser.add_argument("--calls", type=int, default=0, help="Number of calls booked")
    parser.add_argument("--time", type=float, required=True, help="Time spent in hours")
    parser.add_argument("--notes", default="", help="Notes about the experiment")

    args = parser.parse_args()

    success = log_outcome(
        experiment_id=args.id,
        contacted=args.contacted,
        responded=args.responded,
        calls=args.calls,
        time_hours=args.time,
        notes=args.notes,
    )

    exit(0 if success else 1)


if __name__ == "__main__":
    main()

