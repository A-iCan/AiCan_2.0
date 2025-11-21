#!/usr/bin/env python3
"""
Compute EV Report from Monetization Logs

Purpose: Aggregate monetization logs and generate EV report for analytics.

Usage:
    python3 scripts/compute_ev_report.py [--output-json report.json]

Output: Prints aggregated metrics and optionally writes JSON report.
"""

from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
LOG_DIR = BASE_DIR / "DevAge" / "monetization"


def aggregate_by_experiment_and_channel() -> dict[str, dict]:
    """Aggregate monetization logs by experiment_id and channel."""
    aggregated = defaultdict(lambda: defaultdict(lambda: {
        "outreach": 0,
        "replies": 0,
        "calls": 0,
        "deals": 0,
        "revenue": 0.0,
    }))
    
    # Find all log files
    log_files = sorted(LOG_DIR.glob("monetization_log_*.csv"))
    
    if not log_files:
        print("⚠️  No monetization log files found")
        return {}
    
    for log_file in log_files:
        try:
            with open(log_file, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    exp_id = row.get("experiment_id", "").strip()
                    channel = row.get("channel", "").strip()
                    
                    if not exp_id or not channel:
                        continue
                    
                    aggregated[exp_id][channel]["outreach"] += int(row.get("outreach", 0) or 0)
                    aggregated[exp_id][channel]["replies"] += int(row.get("replies", 0) or 0)
                    aggregated[exp_id][channel]["calls"] += int(row.get("calls", 0) or 0)
                    aggregated[exp_id][channel]["deals"] += int(row.get("deals", 0) or 0)
                    aggregated[exp_id][channel]["revenue"] += float(row.get("revenue_usd", 0) or 0)
        except Exception as e:
            print(f"⚠️  Error reading {log_file}: {e}", file=sys.stderr)
    
    return {k: dict(v) for k, v in aggregated.items()}


def compute_conversion_metrics(aggregated: dict[str, dict]) -> dict[str, dict]:
    """Compute conversion and revenue metrics."""
    metrics = {}
    
    for exp_id, channels in aggregated.items():
        exp_total = {
            "outreach": 0,
            "replies": 0,
            "calls": 0,
            "deals": 0,
            "revenue": 0.0,
            "channels": {},
        }
        
        for channel, data in channels.items():
            exp_total["outreach"] += data["outreach"]
            exp_total["replies"] += data["replies"]
            exp_total["calls"] += data["calls"]
            exp_total["deals"] += data["deals"]
            exp_total["revenue"] += data["revenue"]
            
            if data["outreach"] > 0:
                exp_total["channels"][channel] = {
                    **data,
                    "reply_rate": data["replies"] / data["outreach"],
                    "call_rate": data["calls"] / data["outreach"],
                    "deal_rate": data["deals"] / data["outreach"],
                    "revenue_per_outreach": data["revenue"] / data["outreach"],
                }
        
        if exp_total["outreach"] > 0:
            metrics[exp_id] = {
                **exp_total,
                "reply_rate": exp_total["replies"] / exp_total["outreach"],
                "call_rate": exp_total["calls"] / exp_total["outreach"],
                "deal_rate": exp_total["deals"] / exp_total["outreach"],
                "revenue_per_outreach": exp_total["revenue"] / exp_total["outreach"],
            }
    
    return metrics


def main() -> int:
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Compute EV report from monetization logs"
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        help="Output path for JSON report",
    )
    args = parser.parse_args()
    
    print("=== COMPUTE EV REPORT ===\n")
    
    aggregated = aggregate_by_experiment_and_channel()
    
    if not aggregated:
        print("❌ No experiment data found")
        return 1
    
    metrics = compute_conversion_metrics(aggregated)
    
    print("📊 EV Report by Experiment:\n")
    
    for exp_id in sorted(metrics.keys()):
        data = metrics[exp_id]
        
        print(f"Experiment: {exp_id}")
        print(f"  Total Outreach: {data['outreach']}")
        print(f"  Total Replies: {data['replies']} ({data['reply_rate']:.1%})")
        print(f"  Total Calls: {data['calls']} ({data['call_rate']:.1%})")
        print(f"  Total Deals: {data['deals']} ({data['deal_rate']:.1%})")
        print(f"  Total Revenue: ${data['revenue']:.2f} (${data['revenue_per_outreach']:.2f}/outreach)")
        
        if data["channels"]:
            print("  By Channel:")
            for channel, ch_data in data["channels"].items():
                print(f"    {channel}:")
                print(f"      Outreach: {ch_data['outreach']}")
                print(f"      Deals: {ch_data['deals']} ({ch_data['deal_rate']:.1%})")
                print(f"      Revenue: ${ch_data['revenue']:.2f} (${ch_data['revenue_per_outreach']:.2f}/outreach)")
        print()
    
    # Write JSON if requested
    if args.output_json:
        report = {
            "timestamp": datetime.now().isoformat(),
            "experiments": metrics,
        }
        
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        with open(args.output_json, "w", encoding="utf-8") as f:
            json.dump(report, indent=2, fp=f)
        
        print(f"✅ EV report written to {args.output_json}")
    
    return 0


if __name__ == "__main__":
    from datetime import datetime
    sys.exit(main())

