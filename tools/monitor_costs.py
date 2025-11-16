#!/usr/bin/env python3
"""
Real-time cost monitoring dashboard
Reads costs.jsonl directly to avoid import issues
Run: python3 tools/monitor_costs.py
"""

import json
from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict
import sys
sys.path.insert(0, '.')

from aican.monetization.cost_logger import get_cost_logger
from datetime import datetime, timedelta

def main():
    log_path = Path("DevAge/metrics/costs.jsonl")

    if not log_path.exists():
        print("❌ No cost data found")
        print(f"   Expected: {log_path}")
        print("\n💡 Run: python3 aican/monetization/cost_logger.py")
        return

    # Read all entries
    entries = []
    with open(log_path) as f:
        for line in f:
            if line.strip():
                entries.append(json.loads(line))

    if not entries:
        print("❌ Cost log is empty")
        return

    # Aggregate data
    total_cost = 0.0
    total_calls = len(entries)
    total_tokens = 0
    by_model = defaultdict(lambda: {"cost": 0.0, "calls": 0, "tokens": 0})
    by_agent = defaultdict(lambda: {"cost": 0.0, "calls": 0})

    since_24h = datetime.now() - timedelta(hours=24)
    recent_cost = 0.0
    recent_calls = 0

    for entry in entries:
        cost = entry.get("cost_usd", 0.0)
        tokens_in = entry.get("tokens_input", 0)
        tokens_out = entry.get("tokens_output", 0)
        model = entry.get("model", "unknown")
        agent = entry.get("agent_id", "unknown")
        timestamp_str = entry.get("timestamp", "")

        # Parse timestamp and make timezone-naive for comparison
        timestamp = datetime.fromisoformat(timestamp_str).replace(tzinfo=None) if timestamp_str else datetime.min

        total_cost += cost
        total_tokens += tokens_in + tokens_out

        by_model[model]["cost"] += cost
        by_model[model]["calls"] += 1
        by_model[model]["tokens"] += tokens_in + tokens_out

        by_agent[agent]["cost"] += cost
        by_agent[agent]["calls"] += 1

        if timestamp >= since_24h:
            recent_cost += cost
            recent_calls += 1

    # Display
    print("=" * 60)
    print("P0 MONETIZATION - COST DASHBOARD")
    print("=" * 60)
    print()

    print("📊 OVERALL METRICS")
    print(f"  Total Spend: ${total_cost:.4f}")
    print(f"  Total Calls: {total_calls:,}")
    print(f"  Total Tokens: {total_tokens:,}")
    if total_calls > 0:
        print(f"  Avg Cost/Call: ${total_cost/total_calls:.4f}")
    print()

    print("🤖 BY MODEL")
    for model, stats in sorted(by_model.items(), key=lambda x: x[1]["cost"], reverse=True):
        avg_cost = stats["cost"] / stats["calls"] if stats["calls"] > 0 else 0
        print(f"  {model}")
        print(f"    Cost: ${stats['cost']:.4f}")
        print(f"    Calls: {stats['calls']}")
        print(f"    Tokens: {stats['tokens']:,}")
        print(f"    Avg: ${avg_cost:.4f}/call")
    print()

    if by_agent and len(by_agent) > 1:
        print("🤖 BY AGENT")
        for agent, stats in sorted(by_agent.items(), key=lambda x: x[1]["cost"], reverse=True):
            print(f"  {agent}: ${stats['cost']:.4f} ({stats['calls']} calls)")
        print()

    # Last 24 hours
    since = datetime.now() - timedelta(hours=24)
    recent = logger.get_usage_summary(since=since)

    print("⏰ LAST 24 HOURS")
    print(f"  Spend: ${recent_cost:.4f}")
    print(f"  Calls: {recent_calls}")
    print()

    print("=" * 60)
    print(f"Log file: {log_path}")
    print(f"Updated: {datetime.now().isoformat()}")
    print("=" * 60)

if __name__ == "__main__":
    main()
