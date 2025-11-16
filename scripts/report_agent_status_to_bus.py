#!/usr/bin/env python3
"""
Report Agent Runtime Status to Bus v3
======================================

This script integrates runtime_guard with the Bus v3 messaging system
to provide evidence-based agent status reporting.

Design Principles:
- Single source of truth: Runtime guard determines status
- Bus as coordination layer: All status flows through Bus v3
- Evidence-based: Only post what ps aux confirms
- Idempotent: Safe to run repeatedly

Author: Claude Code (CC) - Infrastructure Agent
Date: 2025-11-16
SOP: v25.1 Anti-Hallucination Protocol Compliant

Usage:
    ./scripts/report_agent_status_to_bus.py
    ./scripts/report_agent_status_to_bus.py --dry-run
    ./scripts/report_agent_status_to_bus.py --custom-agents '[(\"my_agent\", \"my_agent.py\")]'
"""

import argparse
import json
import sys
import time
import uuid
from pathlib import Path

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

# Import runtime_guard directly to avoid __init__.py dependency issues
import importlib.util
spec = importlib.util.spec_from_file_location(
    "runtime_guard",
    Path(__file__).parent.parent / "aican" / "agents" / "runtime_guard.py"
)
runtime_guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runtime_guard)
check_core_agents = runtime_guard.check_core_agents
check_all_agents = runtime_guard.check_all_agents

# Import bus components directly to avoid __init__.py dependency issues
spec_bus = importlib.util.spec_from_file_location(
    "message_v3",
    Path(__file__).parent.parent / "aican" / "bus" / "message_v3.py"
)
message_v3 = importlib.util.module_from_spec(spec_bus)
spec_bus.loader.exec_module(message_v3)

BusMessageV3 = message_v3.BusMessageV3
BusWriter = message_v3.BusWriter
Directive = message_v3.Directive
DirectiveKind = message_v3.DirectiveKind
MessageStatus = message_v3.MessageStatus
Pointer = message_v3.Pointer
PointerType = message_v3.PointerType
Result = message_v3.Result
new_message = message_v3.new_message


def create_status_message(
    agent_name: str,
    is_running: bool,
    process_hint: str,
    evidence: dict,
    correlation_id: str,
) -> BusMessageV3:
    """
    Create a Bus v3 message for agent runtime status.

    Args:
        agent_name: Name of the agent
        is_running: Whether agent is running
        process_hint: Process hint used for verification
        evidence: Evidence dictionary from runtime guard
        correlation_id: Correlation ID for this status report batch

    Returns:
        BusMessageV3 message ready to be written to bus

    Examples:
        >>> msg = create_status_message(
        ...     agent_name="test_agent",
        ...     is_running=True,
        ...     process_hint="test.py",
        ...     evidence={"ps_hint": "test.py"},
        ...     correlation_id="test-123"
        ... )
        >>> msg.agent
        'CG_AGENT_RUNTIME_GUARD'
    """
    # Determine priority: P0 for core agents, P1 for others
    priority = 9 if agent_name in {
        "gmail_product_agent",
        "product_agent_h59",
        "notion_integration_agent",
        "n8n_automation_agent"
    } else 5

    # Create pointer to this script for transparency
    pointers = [
        Pointer(
            type=PointerType.FILE,
            url="file:scripts/report_agent_status_to_bus.py",
            label="Agent Status Reporter",
            meta={"agent_name": agent_name}
        )
    ]

    # Create directive for status sync
    directive = Directive(
        kind=DirectiveKind.SYNC_STATUS,
        payload={
            "agent_name": agent_name,
            "check_type": "runtime_process_verification"
        }
    )

    # Create result with evidence
    result = Result(
        summary=f"{agent_name}: {'RUNNING' if is_running else 'NOT_RUNNING'}",
        pointers=[],
        error=None if is_running else f"Process not found: {process_hint}",
        error_code=None if is_running else "AGENT_NOT_RUNNING",
        metrics={
            "is_running": is_running,
            "process_hint": process_hint,
            **evidence
        }
    )

    # Create message
    msg = new_message(
        role="CG",
        agent="CG_AGENT_RUNTIME_GUARD",
        priority=priority,
        pointers=pointers,
        directive=directive,
        correlation_id=correlation_id,
        metadata={
            "agent_name": agent_name,
            "is_running": is_running,
            "process_hint": process_hint,
            "timestamp": time.time()
        }
    )

    # Update with result
    status = MessageStatus.COMPLETED if is_running else MessageStatus.FAILED
    return msg.update_status(status, result)


def report_status_to_bus(
    agent_hints=None,
    dry_run: bool = False,
    bus_path: Path = Path("DevAge/bus/message_bus.jsonl")
) -> dict:
    """
    Check all agents and report status to Bus v3.

    Args:
        agent_hints: Optional list of (name, hint) tuples. None = use core agents
        dry_run: If True, print messages but don't write to bus
        bus_path: Path to bus JSONL file

    Returns:
        Dictionary with summary statistics

    Examples:
        >>> summary = report_status_to_bus(dry_run=True)
        >>> "total_agents" in summary
        True
    """
    # Check agent runtime status
    if agent_hints is None:
        statuses = check_core_agents()
    else:
        statuses = check_all_agents(agent_hints)

    # Generate correlation ID for this batch
    correlation_id = f"agent-status-{uuid.uuid4()}"

    # Create messages for each agent
    messages = []
    for status in statuses:
        msg = create_status_message(
            agent_name=status.name,
            is_running=status.is_running,
            process_hint=status.expected_process_hint,
            evidence=status.evidence,
            correlation_id=correlation_id
        )
        messages.append(msg)

    # Write to bus (or print if dry run)
    if dry_run:
        print("\n" + "=" * 70)
        print("DRY RUN - Would write the following messages to bus:")
        print("=" * 70 + "\n")
        for msg in messages:
            print(json.dumps(msg.to_dict(), indent=2))
            print()
    else:
        writer = BusWriter(bus_path=bus_path)
        writer.write_batch(messages)

    # Summary statistics
    running_count = sum(1 for s in statuses if s.is_running)
    total_count = len(statuses)

    summary = {
        "correlation_id": correlation_id,
        "total_agents": total_count,
        "running_agents": running_count,
        "not_running_agents": total_count - running_count,
        "operational": running_count == total_count,
        "messages_written": len(messages),
        "bus_path": str(bus_path) if not dry_run else None,
        "dry_run": dry_run
    }

    return summary


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Report agent runtime status to Bus v3",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print messages without writing to bus"
    )
    parser.add_argument(
        "--bus-path",
        type=Path,
        default=Path("DevAge/bus/message_bus.jsonl"),
        help="Path to bus JSONL file (default: DevAge/bus/message_bus.jsonl)"
    )
    parser.add_argument(
        "--custom-agents",
        type=str,
        help="Custom agent hints as Python literal: '[(\"name\", \"hint.py\"), ...]'"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output summary as JSON"
    )

    args = parser.parse_args()

    # Parse custom agents if provided
    agent_hints = None
    if args.custom_agents:
        try:
            import ast
            agent_hints = ast.literal_eval(args.custom_agents)
        except Exception as e:
            print(f"Error parsing --custom-agents: {e}", file=sys.stderr)
            sys.exit(2)

    # Report status
    summary = report_status_to_bus(
        agent_hints=agent_hints,
        dry_run=args.dry_run,
        bus_path=args.bus_path
    )

    # Output summary
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        if not args.dry_run:
            print("\n" + "=" * 70)
            print("AGENT STATUS REPORTED TO BUS")
            print("=" * 70)
            print(f"Correlation ID: {summary['correlation_id']}")
            print(f"Total agents:   {summary['total_agents']}")
            print(f"Running:        {summary['running_agents']}")
            print(f"Not running:    {summary['not_running_agents']}")
            print(f"Operational:    {'YES' if summary['operational'] else 'NO'}")
            print(f"Messages:       {summary['messages_written']}")
            print(f"Bus path:       {summary['bus_path']}")
            print("=" * 70 + "\n")

    # Exit with error if not operational (unless dry run)
    if not args.dry_run and not summary['operational']:
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()
