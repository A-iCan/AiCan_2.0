#!/usr/bin/env python3
"""
Email Cost Analyzer - Simple CLI tool for analyzing email agent costs

Usage:
    python tools/email_cost_analyzer.py --user <email>
    python tools/email_cost_analyzer.py --platform
    python tools/email_cost_analyzer.py --export costs.csv

Author: AiCan Team
Date: 2025-11-16
"""

import argparse
import csv
import json
import sqlite3
import sys
from pathlib import Path
from typing import Any, Dict, List

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from aican.agents.email_monetization_agent import CostTracker, PricingModel


def print_user_report(user_email: str, tracker: CostTracker):
    """Print detailed user report"""
    stats = tracker.get_user_stats(user_email)

    if not stats:
        print(f"❌ No data found for user: {user_email}")
        return

    print("\n" + "=" * 80)
    print(f"📊 USER REPORT: {user_email}")
    print("=" * 80)
    print(f"Emails Processed: {stats.emails_processed}")
    print(f"Auto-Replies Sent: {stats.auto_replies_sent}")
    print(f"Drafts Created: {stats.drafts_created}")
    print()
    print(f"💵 Total Cost: ${stats.total_cost_usd:.4f}")
    print(f"💰 Total Revenue: ${stats.total_revenue_usd:.4f}")
    print(f"📈 Profit: ${stats.profit_usd:.4f}")
    print()
    print(f"Avg Cost/Email: ${stats.avg_cost_per_email:.4f}")
    print(f"Avg Revenue/Email: ${stats.avg_revenue_per_email:.4f}")
    print()
    print(f"Current Tier: {stats.current_tier.value}")
    print(f"Last Updated: {stats.last_updated}")
    print("=" * 80)


def print_platform_report(tracker: CostTracker):
    """Print platform-wide report"""
    stats = tracker.get_total_stats()

    print("\n" + "=" * 80)
    print("🌐 PLATFORM REPORT")
    print("=" * 80)
    print(f"Total Users: {stats['total_users']}")
    print(f"Total Emails Processed: {stats['total_emails_processed']}")
    print()
    print(f"💵 Total Cost: ${stats['total_cost_usd']:.2f}")
    print(f"💰 Total Revenue: ${stats['total_revenue_usd']:.2f}")
    print(f"📈 Total Profit: ${stats['total_profit_usd']:.2f}")
    print(f"📊 Profit Margin: {stats['profit_margin']:.1%}")
    print()
    print(f"Avg Cost/Email: ${stats['avg_cost_per_email']:.4f}")
    print(f"Avg Revenue/Email: ${stats['avg_revenue_per_email']:.4f}")
    print("=" * 80)


def export_costs_to_csv(output_file: str, tracker: CostTracker):
    """Export cost data to CSV"""
    db_path = tracker.db_path

    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT timestamp, user_email, action_type, cost_category,
                   model_name, tokens_input, tokens_output, cost_usd,
                   processing_time_ms, metadata
            FROM cost_entries
            ORDER BY timestamp DESC
        """
        )

        rows = cursor.fetchall()

    if not rows:
        print("❌ No cost data to export")
        return

    with open(output_file, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "Timestamp",
                "User",
                "Action",
                "Category",
                "Model",
                "Tokens In",
                "Tokens Out",
                "Cost USD",
                "Time (ms)",
                "Metadata",
            ]
        )
        writer.writerows(rows)

    print(f"✅ Exported {len(rows)} cost entries to {output_file}")


def list_all_users(tracker: CostTracker):
    """List all users in the system"""
    db_path = tracker.db_path

    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT user_email, emails_processed, total_cost_usd,
                   total_revenue_usd, profit_usd, current_tier
            FROM user_stats
            ORDER BY emails_processed DESC
        """
        )

        rows = cursor.fetchall()

    if not rows:
        print("❌ No users found")
        return

    print("\n" + "=" * 80)
    print("👥 ALL USERS")
    print("=" * 80)
    print(f"{'Email':<40} {'Emails':<10} {'Cost':<12} {'Revenue':<12} {'Profit':<12} {'Tier'}")
    print("-" * 80)

    for row in rows:
        email, emails, cost, revenue, profit, tier = row
        print(
            f"{email:<40} {emails:<10} ${cost:<11.4f} ${revenue:<11.4f} ${profit:<11.4f} {tier}"
        )

    print("=" * 80)


def main():
    parser = argparse.ArgumentParser(description="Analyze email agent costs and revenue")
    parser.add_argument("--user", "-u", help="Show report for specific user email")
    parser.add_argument("--platform", "-p", action="store_true", help="Show platform-wide report")
    parser.add_argument("--export", "-e", help="Export costs to CSV file")
    parser.add_argument("--list", "-l", action="store_true", help="List all users")
    parser.add_argument(
        "--db", default="data/cost_tracking.db", help="Path to cost tracking database"
    )

    args = parser.parse_args()

    # Initialize tracker
    tracker = CostTracker(db_path=args.db)

    # Execute commands
    if args.user:
        print_user_report(args.user, tracker)
    elif args.platform:
        print_platform_report(tracker)
    elif args.export:
        export_costs_to_csv(args.export, tracker)
    elif args.list:
        list_all_users(tracker)
    else:
        parser.print_help()
        print("\nℹ️  Use --user, --platform, --list, or --export to analyze costs")


if __name__ == "__main__":
    main()
