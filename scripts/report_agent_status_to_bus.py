#!/usr/bin/env python3
"""
Report Agent Status to Bus v3

This script checks runtime status of core agents and reports it
to the Bus v3 coordination system using BusMessageV3 schema.

Usage:
    python scripts/report_agent_status_to_bus.py [--verbose]

Philosophy:
    "No claim of 'agents running' without bus evidence"

    This script creates an audit trail on the bus for every agent
    runtime check, making it impossible to claim agents are operational
    without verifiable bus messages backing that claim.

Author: Claude Code (CC) - Infrastructure Agent
Date: 2025-11-16
SOP: v25.1 Anti-Hallucination Protocol Compliant
"""

import sys
import argparse
import uuid
from pathlib import Path
from datetime import datetime, timezone

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from aican.agents.runtime_guard import check_core_agents, get_operational_status
from aican.bus.message_v3 import (
    BusMessageV3,
    BusWriter,
    Directive,
    DirectiveKind,
    Pointer,
    PointerType,
    Result,
    MessageStatus,
    new_message,
)


def report_to_bus(verbose: bool = False):
    """
    Check agent runtime and report status to bus.

    Args:
        verbose: If True, print detailed output

    Returns:
        0 if successful, 1 if failed
    """
    # Get operational status
    status = get_operational_status()

    # Generate correlation ID for this check
    correlation_id = f"agent-status-{uuid.uuid4()}"

    # Create bus writer
    writer = BusWriter()

    # Create pointer to runtime guard output
    file_pointer = Pointer(
        type=PointerType.FILE,
        url="file:DevAge/bus/message_bus.jsonl",
        label="Agent Runtime Status Log"
    )

    # Create messages for each agent
    messages = []

    for agent_data in status["agents"]:
        agent_name = agent_data["name"]
        is_running = agent_data["is_running"]
        p0_required = agent_data["p0_required"]

        # Determine priority: P0 agents get priority 8, P1 get priority 5
        priority = 8 if p0_required else 5

        # Determine status
        msg_status = MessageStatus.COMPLETED if is_running else MessageStatus.FAILED

        # Create directive
        directive = Directive(
            kind=DirectiveKind.VERIFY,
            payload={
                "check_type": "runtime_process",
                "agent_name": agent_name,
                "expected_hint": agent_data["expected_process_hint"],
            }
        )

        # Create result
        result = Result(
            summary=f"{agent_name}: running={is_running} (P0={p0_required})",
            pointers=[file_pointer],
            error=None if is_running else f"Process not found: {agent_data['expected_process_hint']}",
            error_code=None if is_running else "PROCESS_NOT_RUNNING",
            metrics={
                "is_running": is_running,
                "p0_required": p0_required,
                "last_checked_at": agent_data["last_checked_at"],
                "check_method": agent_data["evidence"]["check_method"],
            }
        )

        # Create message
        msg = new_message(
            role="CG",  # CG owns agent runtime verification
            agent="CG-AGENT-RUNTIME-GUARD",
            priority=priority,
            pointers=[file_pointer],
            directive=directive,
            correlation_id=correlation_id,
            metadata={
                "agent_name": agent_name,
                "is_running": is_running,
                "p0_required": p0_required,
                "operational_status": status["operational"],
            }
        )

        # Update message with result and status
        msg = msg.update_status(msg_status, result)

        messages.append(msg)

    # Create summary message for overall operational status
    summary_directive = Directive(
        kind=DirectiveKind.SYNC_STATUS,
        payload={
            "check_type": "agent_ecosystem_operational_status",
            "p0_agents_running": status["p0_agents_running"],
            "p0_agents_total": status["p0_agents_total"],
            "p1_agents_running": status["p1_agents_running"],
            "p1_agents_total": status["p1_agents_total"],
        }
    )

    summary_result = Result(
        summary=(
            f"Agent Ecosystem Status: "
            f"{'OPERATIONAL' if status['operational'] else 'NOT_OPERATIONAL'} | "
            f"P0: {status['p0_agents_running']}/{status['p0_agents_total']} | "
            f"P1: {status['p1_agents_running']}/{status['p1_agents_total']}"
        ),
        pointers=[file_pointer],
        error=None if status["operational"] else f"P0 blockers: {', '.join(status['blockers'])}",
        error_code=None if status["operational"] else "AGENTS_NOT_OPERATIONAL",
        metrics={
            "operational": status["operational"],
            "p0_agents_running": status["p0_agents_running"],
            "p0_agents_total": status["p0_agents_total"],
            "p1_agents_running": status["p1_agents_running"],
            "p1_agents_total": status["p1_agents_total"],
            "blockers": status["blockers"],
            "checked_at": status["checked_at"],
        }
    )

    summary_status = MessageStatus.COMPLETED if status["operational"] else MessageStatus.FAILED

    summary_msg = new_message(
        role="CG",
        agent="CG-AGENT-RUNTIME-GUARD",
        priority=9,  # Ecosystem status is always P9 (critical)
        pointers=[file_pointer],
        directive=summary_directive,
        correlation_id=correlation_id,
        metadata={
            "operational": status["operational"],
            "total_agents_checked": len(status["agents"]),
        }
    )

    summary_msg = summary_msg.update_status(summary_status, summary_result)

    messages.append(summary_msg)

    # Write all messages to bus
    writer.write_batch(messages)

    # Print output
    if verbose:
        print(f"✅ Reported {len(messages)} messages to bus")
        print(f"   Correlation ID: {correlation_id}")
        print(f"   Operational: {status['operational']}")
        print(f"   P0 agents: {status['p0_agents_running']}/{status['p0_agents_total']}")
        print(f"   P1 agents: {status['p1_agents_running']}/{status['p1_agents_total']}")

        if not status["operational"]:
            print(f"\n⚠️  Blockers: {', '.join(status['blockers'])}")
            print("\nNote: Most AiCan agents are on-demand (not persistent processes).")
            print("'Not running' is expected behavior for instantiated-on-demand agents.")
    else:
        # Minimal output for cron/CI
        print(f"agent_status_reported correlation_id={correlation_id} operational={status['operational']}")

    return 0 if status["operational"] else 1


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Report agent runtime status to Bus v3",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Print detailed output"
    )

    args = parser.parse_args()

    try:
        exit_code = report_to_bus(verbose=args.verbose)
        sys.exit(exit_code)
    except Exception as e:
        print(f"❌ Error reporting to bus: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
