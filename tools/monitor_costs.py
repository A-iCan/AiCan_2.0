#!/usr/bin/env python3
"""
Real-time cost monitoring dashboard
Run: python3 tools/monitor_costs.py
"""

import sys
sys.path.insert(0, '.')

from aican.monetization.cost_logger import get_cost_logger
from datetime import datetime, timedelta, timezone

def main():
    logger = get_cost_logger()

    print("=" * 60)
    print("P0 MONETIZATION - COST DASHBOARD")
    print("=" * 60)
    print()

    # Overall summary
    summary = logger.get_usage_summary()

    print("📊 OVERALL METRICS")
    print(f"  Total Spend: ${summary['total_cost_usd']:.4f}")
    print(f"  Total Calls: {summary['total_calls']:,}")
    print(f"  Total Tokens: {summary['total_tokens']:,}")
    print()

    # By model
    print("🤖 BY MODEL")
    for model, stats in summary['by_model'].items():
        avg_cost = stats['cost'] / stats['calls'] if stats['calls'] > 0 else 0
        print(f"  {model}")
        print(f"    Cost: ${stats['cost']:.4f}")
        print(f"    Calls: {stats['calls']}")
        print(f"    Avg: ${avg_cost:.4f}/call")
    print()

    # By agent
    if summary['by_agent']:
        print("🤖 BY AGENT")
        for agent, stats in summary['by_agent'].items():
            print(f"  {agent}: ${stats['cost']:.4f} ({stats['calls']} calls)")
        print()

    # Last 24 hours
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    recent = logger.get_usage_summary(since=since)

    print("⏰ LAST 24 HOURS")
    print(f"  Spend: ${recent['total_cost_usd']:.4f}")
    print(f"  Calls: {recent['total_calls']}")
    print()

    print("=" * 60)
    print(f"Log file: {logger.log_path}")
    print(f"Updated: {datetime.now().isoformat()}")
    print("=" * 60)

if __name__ == "__main__":
    main()
