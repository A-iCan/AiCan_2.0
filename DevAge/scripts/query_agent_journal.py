#!/usr/bin/env python3
"""
Query Agent Journal

Utility script to query and display agent journal entries.
Used for debugging, reporting, and scientific analysis.
"""
import argparse
import sys
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional

try:
    from aican.utils.db_connector import (
        get_session,
        AgentLog,
        get_last_agent_state,
        get_experiment_logs,
        get_correlated_logs,
    )
    import json
except ImportError:
    print("❌ Error: Agent journaling not available. Install SQLAlchemy: pip install sqlalchemy", file=sys.stderr)
    sys.exit(1)


def format_log_entry(log: AgentLog, verbose: bool = False) -> str:
    """Format a log entry for display."""
    lines = [
        f"ID: {log.id}",
        f"  Agent: {log.agent_id}",
        f"  Action: {log.action_type}",
        f"  Status: {log.status}",
        f"  Timestamp: {log.timestamp}",
    ]
    
    if log.experiment_id:
        lines.append(f"  Experiment: {log.experiment_id}")
    
    if log.correlation_id:
        lines.append(f"  Correlation: {log.correlation_id}")
    
    if log.monetization_impact is not None:
        lines.append(f"  Monetization Impact: ${log.monetization_impact:.2f}")
    
    if log.technical_metric:
        lines.append(f"  Technical Metrics: {json.dumps(log.technical_metric, indent=4)}")
    
    if log.notes:
        lines.append(f"  Notes: {log.notes}")
    
    if log.error_message:
        lines.append(f"  Error: {log.error_message}")
    
    if verbose and log.action_detail:
        lines.append(f"  Detail: {json.dumps(log.action_detail, indent=4)}")
    
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Query Agent Journal entries"
    )
    parser.add_argument(
        "--agent-id",
        help="Filter by agent ID"
    )
    parser.add_argument(
        "--experiment-id",
        help="Filter by experiment ID"
    )
    parser.add_argument(
        "--correlation-id",
        help="Filter by correlation ID"
    )
    parser.add_argument(
        "--action-type",
        help="Filter by action type"
    )
    parser.add_argument(
        "--status",
        help="Filter by status (SUCCESS, FAILED, PENDING)"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=50,
        help="Limit number of results (default: 50)"
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Show full details including action_detail"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output as JSON"
    )
    parser.add_argument(
        "--last-state",
        help="Get last successful state for agent ID"
    )
    
    args = parser.parse_args()
    
    session = get_session()
    
    # Special case: get last state
    if args.last_state:
        log = get_last_agent_state(args.last_state)
        if log:
            if args.json:
                print(json.dumps(log.to_dict(), indent=2))
            else:
                print(format_log_entry(log, args.verbose))
        else:
            print(f"❌ No successful state found for agent: {args.last_state}")
            sys.exit(1)
        return
    
    # Build query
    query = session.query(AgentLog)
    
    if args.agent_id:
        query = query.filter(AgentLog.agent_id == args.agent_id)
    
    if args.experiment_id:
        query = query.filter(AgentLog.experiment_id == args.experiment_id)
    
    if args.correlation_id:
        query = query.filter(AgentLog.correlation_id == args.correlation_id)
    
    if args.action_type:
        query = query.filter(AgentLog.action_type == args.action_type)
    
    if args.status:
        query = query.filter(AgentLog.status == args.status)
    
    # Order by timestamp (newest first)
    query = query.order_by(AgentLog.timestamp.desc())
    
    # Limit results
    logs = query.limit(args.limit).all()
    
    if not logs:
        print("No log entries found matching criteria.")
        return
    
    # Output results
    if args.json:
        print(json.dumps([log.to_dict() for log in logs], indent=2))
    else:
        print(f"Found {len(logs)} log entries:\n")
        for log in logs:
            print(format_log_entry(log, args.verbose))
            print()


if __name__ == "__main__":
    main()

