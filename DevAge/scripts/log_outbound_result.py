#!/usr/bin/env python3
"""
Log Outbound Sales Results

Logs send/reply/call results for MergeProof outbound experiments.
Updates Agent Journal with monetization metrics.

Usage:
    python3 scripts/log_outbound_result.py --experiment H0M-001 --sent 5 --replies 2 --calls 1
"""
import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

try:
    from aican.utils.db_connector import log_agent_action, ensure_db_initialized, get_experiment_logs
    JOURNALING_AVAILABLE = True
except ImportError:
    JOURNALING_AVAILABLE = False
    print("❌ Error: Agent journaling not available. Install SQLAlchemy: pip install sqlalchemy", file=sys.stderr)
    sys.exit(1)


def calculate_ev_per_hour(sent: int, replies: int, calls: int, deals: int = 0, hours: float = 2.0) -> float:
    """
    Calculate Expected Value per hour for outbound experiment.
    
    Assumptions:
    - Ticket size: $1,500 (Standard MergeProof audit)
    - Reply rate: replies / sent
    - Call-to-deal rate: 0.2 (20% of calls convert)
    - Time: hours spent on outreach
    """
    if sent == 0:
        return 0.0
    
    reply_rate = replies / sent
    call_rate = calls / replies if replies > 0 else 0.0
    deal_rate = deals / calls if calls > 0 else 0.0
    
    # Expected revenue
    expected_revenue = sent * reply_rate * call_rate * deal_rate * 1500.0
    
    # EV per hour
    ev_per_hour = expected_revenue / hours if hours > 0 else 0.0
    
    return ev_per_hour


def main():
    parser = argparse.ArgumentParser(
        description="Log outbound sales results for MergeProof experiments"
    )
    parser.add_argument(
        "--experiment",
        required=True,
        help="Experiment ID (e.g., H0M-001)"
    )
    parser.add_argument(
        "--sent",
        type=int,
        required=True,
        help="Number of emails/LinkedIn messages sent"
    )
    parser.add_argument(
        "--replies",
        type=int,
        default=0,
        help="Number of replies received"
    )
    parser.add_argument(
        "--calls",
        type=int,
        default=0,
        help="Number of calls scheduled/completed"
    )
    parser.add_argument(
        "--deals",
        type=int,
        default=0,
        help="Number of deals closed"
    )
    parser.add_argument(
        "--hours",
        type=float,
        default=2.0,
        help="Hours spent on outreach (default: 2.0)"
    )
    parser.add_argument(
        "--channel",
        default="linkedin_email",
        help="Channel used (linkedin, email, linkedin_email)"
    )
    
    args = parser.parse_args()
    
    # Initialize journaling
    ensure_db_initialized()
    
    # Calculate metrics
    reply_rate = args.replies / args.sent if args.sent > 0 else 0.0
    call_rate = args.calls / args.replies if args.replies > 0 else 0.0
    deal_rate = args.deals / args.calls if args.calls > 0 else 0.0
    ev_per_hour = calculate_ev_per_hour(args.sent, args.replies, args.calls, args.deals, args.hours)
    
    # Calculate monetization impact
    revenue_closed = args.deals * 1500.0  # $1.5k per audit
    monetization_impact = revenue_closed - (args.hours * 50.0)  # Net after time cost
    
    # Log to Agent Journal
    log_agent_action(
        agent_id="MERGEPROOF_OUTBOUND",
        action_type="OUTBOUND_RESULTS",
        status="SUCCESS",
        experiment_id=args.experiment,
        action_detail={
            "sent": args.sent,
            "replies": args.replies,
            "calls": args.calls,
            "deals": args.deals,
            "hours": args.hours,
            "channel": args.channel,
            "reply_rate": reply_rate,
            "call_rate": call_rate,
            "deal_rate": deal_rate,
        },
        monetization_impact=monetization_impact,
        technical_metric={
            "reply_rate": reply_rate,
            "call_rate": call_rate,
            "deal_rate": deal_rate,
            "ev_per_hour": ev_per_hour,
            "revenue_closed": revenue_closed,
        },
        correlation_id=args.experiment,
        notes=f"Outbound results for {args.experiment}: {args.sent} sent, {args.replies} replies, {args.calls} calls, {args.deals} deals",
    )
    
    # Print summary
    print(f"✅ Logged outbound results for {args.experiment}")
    print()
    print(f"📊 Metrics:")
    print(f"   Sent: {args.sent}")
    print(f"   Replies: {args.replies} ({reply_rate:.1%})")
    print(f"   Calls: {args.calls} ({call_rate:.1%} of replies)")
    print(f"   Deals: {args.deals} ({deal_rate:.1%} of calls)")
    print()
    print(f"💰 Monetization:")
    print(f"   Revenue Closed: ${revenue_closed:,.2f}")
    print(f"   EV/Hour: ${ev_per_hour:,.2f}")
    print(f"   Net Impact: ${monetization_impact:,.2f}")
    print()
    print(f"📝 Logged to Agent Journal (experiment: {args.experiment})")


if __name__ == "__main__":
    main()

