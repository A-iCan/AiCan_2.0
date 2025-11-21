#!/usr/bin/env python3
"""
Measure Monetization Experiments

Purpose: Compute observed rates and revenue for experiments with n≥30 outreach events.

Usage:
    python3 scripts/measure_monetization_experiments.py

Output: Prints aggregated metrics and recommends status updates.
"""

from __future__ import annotations

import csv
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
LOG_DIR = BASE_DIR / "DevAge" / "monetization"
MIN_N = 30  # Minimum sample size for statistical validity


def aggregate_logs() -> dict[str, dict]:
    """Aggregate monetization logs by experiment_id."""
    aggregated = defaultdict(lambda: {
        "outreach": 0,
        "replies": 0,
        "calls": 0,
        "deals": 0,
        "revenue": 0.0,
        "channels": set(),
    })
    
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
                    if not exp_id:
                        continue
                    
                    aggregated[exp_id]["outreach"] += int(row.get("outreach", 0) or 0)
                    aggregated[exp_id]["replies"] += int(row.get("replies", 0) or 0)
                    aggregated[exp_id]["calls"] += int(row.get("calls", 0) or 0)
                    aggregated[exp_id]["deals"] += int(row.get("deals", 0) or 0)
                    aggregated[exp_id]["revenue"] += float(row.get("revenue_usd", 0) or 0)
                    channel = row.get("channel", "").strip()
                    if channel:
                        aggregated[exp_id]["channels"].add(channel)
        except Exception as e:
            print(f"⚠️  Error reading {log_file}: {e}", file=sys.stderr)
    
    return {k: {**v, "channels": list(v["channels"])} for k, v in aggregated.items()}


def compute_metrics(aggregated: dict[str, dict]) -> dict[str, dict]:
    """Compute observed rates from aggregated data."""
    metrics = {}
    
    for exp_id, data in aggregated.items():
        outreach = data["outreach"]
        
        if outreach == 0:
            continue
        
        metrics[exp_id] = {
            **data,
            "reply_rate": data["replies"] / outreach if outreach > 0 else 0.0,
            "call_rate": data["calls"] / outreach if outreach > 0 else 0.0,
            "deal_rate": data["deals"] / outreach if outreach > 0 else 0.0,
            "revenue_per_outreach": data["revenue"] / outreach if outreach > 0 else 0.0,
            "has_sufficient_n": outreach >= MIN_N,
        }
    
    return metrics


def recommend_status(metrics: dict[str, dict]) -> dict[str, str]:
    """Recommend experiment status based on observed metrics."""
    recommendations = {}
    
    for exp_id, data in metrics.items():
        if not data["has_sufficient_n"]:
            recommendations[exp_id] = "INSUFFICIENT_DATA"
            continue
        
        deal_rate = data["deal_rate"]
        revenue_per_outreach = data["revenue_per_outreach"]
        
        # Simple heuristic: if deal rate > 0.05 (5%) or revenue > $30/outreach, recommend CANDIDATE
        if deal_rate >= 0.05 or revenue_per_outreach >= 30.0:
            recommendations[exp_id] = "CANDIDATE"
        # If deal rate < 0.01 (1%) and revenue < $10/outreach, recommend PRUNED
        elif deal_rate < 0.01 and revenue_per_outreach < 10.0:
            recommendations[exp_id] = "PRUNED"
        # Otherwise, keep running
        else:
            recommendations[exp_id] = "RUNNING"
    
    return recommendations


def main() -> int:
    print("=== MEASURE MONETIZATION EXPERIMENTS ===\n")
    
    aggregated = aggregate_logs()
    
    if not aggregated:
        print("❌ No experiment data found")
        return 1
    
    metrics = compute_metrics(aggregated)
    recommendations = recommend_status(metrics)
    
    print(f"📊 Aggregated Metrics (n≥{MIN_N} for statistical validity):\n")
    
    for exp_id in sorted(metrics.keys()):
        data = metrics[exp_id]
        rec = recommendations.get(exp_id, "UNKNOWN")
        
        print(f"Experiment: {exp_id}")
        print(f"  Outreach: {data['outreach']} {'✅' if data['has_sufficient_n'] else '⚠️ (n<' + str(MIN_N) + ')'}")
        print(f"  Replies: {data['replies']} ({data['reply_rate']:.1%})")
        print(f"  Calls: {data['calls']} ({data['call_rate']:.1%})")
        print(f"  Deals: {data['deals']} ({data['deal_rate']:.1%})")
        print(f"  Revenue: ${data['revenue']:.2f} (${data['revenue_per_outreach']:.2f}/outreach)")
        print(f"  Channels: {', '.join(data['channels']) or 'N/A'}")
        print(f"  Recommendation: {rec}")
        print()
    
    # Summary
    sufficient_n = [exp for exp, data in metrics.items() if data["has_sufficient_n"]]
    
    print(f"\n📈 Summary:")
    print(f"  Total experiments: {len(metrics)}")
    print(f"  With n≥{MIN_N}: {len(sufficient_n)}")
    print(f"  Recommended CANDIDATE: {sum(1 for r in recommendations.values() if r == 'CANDIDATE')}")
    print(f"  Recommended PRUNED: {sum(1 for r in recommendations.values() if r == 'PRUNED')}")
    print()
    
    if sufficient_n:
        print("✅ Experiments with sufficient n - ready for status updates")
        print("   Next: Open PRs updating EXPERIMENTS_MERGEPROOF.yaml with observed metrics")
    else:
        print("⚠️  No experiments have n≥30 yet - continue logging outcomes")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
