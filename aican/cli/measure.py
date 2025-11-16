#!/usr/bin/env python3
"""
AiCan Measurement CLI
Terminal tool for analyzing usage, costs, and generating reports
"""

import sys
import json
from datetime import datetime, timedelta
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from aican.core.measurement import get_collector
from aican.core.model_router import get_router
from aican.core.monetization import get_monetization_manager, SubscriptionTier


def cmd_summary(args):
    """Show usage summary"""
    collector = get_collector()
    days = int(args[0]) if args else 7

    print(f"\n{'='*60}")
    print(f"AiCan Usage Summary (Last {days} Days)")
    print(f"{'='*60}\n")

    # Cost summary
    cost_summary = collector.get_cost_summary(days=days)
    print(f"💰 Cost Summary:")
    print(f"   Total Cost: ${cost_summary['total_cost_usd']:.2f}")
    print(f"   Daily Average: ${cost_summary['cost_per_day']:.2f}")
    print(f"   Period: {days} days\n")

    if cost_summary['by_model']:
        print(f"   By Model:")
        for model, cost in sorted(cost_summary['by_model'].items(), key=lambda x: -x[1]):
            print(f"      - {model}: ${cost:.2f}")
        print()

    # Usage distribution
    distribution = collector.get_usage_distribution(days=days)
    print(f"📊 Usage Distribution:")
    print(f"   Total Tokens: {distribution['total_tokens']:,}\n")

    if distribution['by_task_type']:
        print(f"   By Task Type:")
        for task, pct in sorted(distribution['by_task_type'].items(), key=lambda x: -x[1]):
            print(f"      - {task}: {pct:.1f}%")
        print()

    if distribution['by_model']:
        print(f"   By Model:")
        for model, pct in sorted(distribution['by_model'].items(), key=lambda x: -x[1]):
            print(f"      - {model}: {pct:.1f}%")
        print()


def cmd_daily(args):
    """Show daily metrics"""
    collector = get_collector()
    date = args[0] if args else datetime.now().strftime("%Y-%m-%d")

    metrics = collector.get_daily_metrics(date)

    if not metrics:
        print(f"No data found for {date}")
        return

    print(f"\n{'='*60}")
    print(f"AiCan Daily Metrics: {date}")
    print(f"{'='*60}\n")

    for model, metric in metrics.items():
        print(f"📈 {model}")
        print(f"   Requests: {metric.total_requests} (✅ {metric.successful_requests} / ❌ {metric.failed_requests})")
        print(f"   Tokens: {metric.total_input_tokens + metric.total_output_tokens:,}")
        print(f"      - Input: {metric.total_input_tokens:,}")
        print(f"      - Output: {metric.total_output_tokens:,}")
        print(f"   Cost: ${metric.total_cost_usd:.2f}")
        print(f"   Latency:")
        print(f"      - Average: {metric.avg_latency_ms:.0f}ms")
        print(f"      - P95: {metric.p95_latency_ms:.0f}ms")
        print(f"      - P99: {metric.p99_latency_ms:.0f}ms")
        print()


def cmd_route(args):
    """Test model routing"""
    if not args:
        print("Usage: measure.py route <task_type> [estimated_tokens]")
        print("\nTask types:")
        print("  High complexity: h0m_validation, taa_assessment, code_review, security_audit")
        print("  Medium complexity: coordination, integration, summarization, classification")
        print("  Low complexity: logging, monitoring, simple_query, formatting")
        return

    router = get_router()
    task_type = args[0]
    estimated_tokens = int(args[1]) if len(args) > 1 else 10_000

    decision = router.route(task_type, estimated_tokens)

    print(f"\n{'='*60}")
    print(f"Model Routing Decision")
    print(f"{'='*60}\n")
    print(f"Task Type: {task_type}")
    print(f"Estimated Tokens: {estimated_tokens:,}")
    print(f"\n✅ Selected Model: {decision.model_id}")
    print(f"   Tier: {decision.tier.value}")
    print(f"\n📝 Reasoning:")
    print(f"   {decision.reasoning}")

    if decision.fallback_chain:
        print(f"\n🔄 Fallback Chain:")
        for i, model_id in enumerate(decision.fallback_chain, 1):
            print(f"   {i}. {model_id}")

    # Cost estimate
    model_config = router.get_model_config(decision.model_id)
    if model_config:
        input_tokens = int(estimated_tokens * 0.7)  # Estimate 70% input
        output_tokens = int(estimated_tokens * 0.3)  # 30% output
        cost = router.estimate_cost(decision.model_id, input_tokens, output_tokens)
        print(f"\n💰 Estimated Cost: ${cost:.4f}")
    print()


def cmd_quota(args):
    """Check user quota"""
    if not args:
        print("Usage: measure.py quota <user_id>")
        return

    manager = get_monetization_manager()
    user_id = args[0]

    quota = manager.get_usage_quota(user_id)

    print(f"\n{'='*60}")
    print(f"User Quota: {user_id}")
    print(f"{'='*60}\n")
    print(f"Tier: {quota.tier.value.upper()}")
    print(f"Period: {quota.period_start[:10]} to {quota.period_end[:10]}\n")

    # Token usage
    usage_pct = (quota.tokens_used / quota.tokens_limit * 100) if quota.tokens_limit > 0 else 0
    print(f"📊 Token Usage:")
    print(f"   {quota.tokens_used:,} / {quota.tokens_limit:,} ({usage_pct:.1f}%)")

    # Progress bar
    bar_width = 40
    filled = int(bar_width * usage_pct / 100)
    bar = '█' * filled + '░' * (bar_width - filled)
    print(f"   [{bar}]\n")

    # Daily usage
    daily_pct = (quota.requests_today / quota.daily_request_limit * 100) if quota.daily_request_limit > 0 else 0
    print(f"📅 Today's Usage:")
    print(f"   {quota.requests_today:,} / {quota.daily_request_limit:,} ({daily_pct:.1f}%)\n")

    # Overage
    if quota.overage_tokens > 0:
        print(f"⚠️  Overage:")
        print(f"   Tokens: {quota.overage_tokens:,}")
        print(f"   Cost: ${quota.overage_cost_usd:.2f}\n")

    # Check if near limit
    if usage_pct > 90:
        print(f"🚨 WARNING: Usage is at {usage_pct:.1f}% of monthly quota!")
        if quota.tier == SubscriptionTier.FREE:
            print(f"   Consider upgrading to PRO for 50M tokens/month.\n")


def cmd_invoice(args):
    """Generate invoice"""
    if not args:
        print("Usage: measure.py invoice <user_id> [YYYY-MM]")
        return

    manager = get_monetization_manager()
    user_id = args[0]
    month = args[1] if len(args) > 1 else None

    invoice = manager.generate_invoice(user_id, month)

    print(f"\n{'='*60}")
    print(f"Invoice: {invoice['invoice_id']}")
    print(f"{'='*60}\n")
    print(f"User: {invoice['user_id']}")
    print(f"Period: {invoice['period']}")
    print(f"Tier: {invoice['tier'].upper()}\n")
    print(f"Base Fee: ${invoice['base_fee_usd']:.2f}")
    print(f"   Included Tokens: {invoice['tokens_included']:,}\n")
    print(f"Usage:")
    print(f"   Tokens Used: {invoice['tokens_used']:,}")
    print(f"   Overage Tokens: {invoice['overage_tokens']:,}")
    print(f"   Overage Fee: ${invoice['overage_fee_usd']:.2f}\n")
    print(f"{'='*60}")
    print(f"TOTAL: ${invoice['total_usd']:.2f}")
    print(f"{'='*60}\n")


def cmd_upgrade(args):
    """Upgrade user tier"""
    if len(args) < 2:
        print("Usage: measure.py upgrade <user_id> <tier>")
        print("\nTiers: free, pro, enterprise")
        return

    manager = get_monetization_manager()
    user_id = args[0]
    tier = SubscriptionTier(args[1].lower())

    success = manager.upgrade_tier(user_id, tier)

    if success:
        print(f"✅ User {user_id} upgraded to {tier.value.upper()}")
        # Show new quota
        cmd_quota([user_id])
    else:
        print(f"❌ Failed to upgrade user {user_id} to {tier.value}")


def cmd_help(args):
    """Show help"""
    print("\nAiCan Measurement CLI\n")
    print("Usage: python measure.py <command> [args]\n")
    print("Commands:")
    print("  summary [days]       - Show usage summary (default: 7 days)")
    print("  daily [YYYY-MM-DD]   - Show daily metrics (default: today)")
    print("  route <task_type>    - Test model routing decision")
    print("  quota <user_id>      - Check user quota")
    print("  invoice <user_id>    - Generate invoice for user")
    print("  upgrade <user_id> <tier> - Upgrade user tier")
    print("  help                 - Show this help\n")
    print("Examples:")
    print("  python measure.py summary 30")
    print("  python measure.py daily 2025-11-15")
    print("  python measure.py route h0m_validation")
    print("  python measure.py quota user-123")
    print("  python measure.py upgrade user-123 pro\n")


def main():
    """Main CLI entry point"""
    if len(sys.argv) < 2:
        cmd_help([])
        return

    command = sys.argv[1]
    args = sys.argv[2:]

    commands = {
        'summary': cmd_summary,
        'daily': cmd_daily,
        'route': cmd_route,
        'quota': cmd_quota,
        'invoice': cmd_invoice,
        'upgrade': cmd_upgrade,
        'help': cmd_help,
    }

    if command in commands:
        commands[command](args)
    else:
        print(f"Unknown command: {command}")
        cmd_help([])


if __name__ == '__main__':
    main()
