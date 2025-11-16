#!/usr/bin/env python3
"""
Agent Status → Bus Reporter (Layer 2 of 4-layer guardrail system)

This script:
1. Runs runtime_guard.py to get agent runtime status
2. Converts status to Bus Message v3 format
3. Writes to message bus for cross-agent visibility

Usage:
    python3 scripts/report_agent_status_to_bus.py

Output:
    - Appends BusMessageV3 to .aican/message_bus.jsonl
    - Reports agent health status (P0 KEEP agents running or not)

Part of the anti-hallucination guardrail system to provide
single source of truth for "agents are running" claims.
"""

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

# Add project root to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from aican.bus.message_v3 import BusMessageV3, MessageStatus, DirectiveKind, Directive, Pointer, PointerType


# Bus file location
BUS_FILE = Path(".aican/message_bus.jsonl")


def run_runtime_guard() -> Dict:
    """
    Run runtime_guard.py and capture agent status.

    Returns:
        Dict with agent statuses from runtime_guard
    """
    try:
        result = subprocess.run(
            ["python3", "-m", "aican.agents.runtime_guard"],
            capture_output=True,
            text=True,
            check=False  # Don't raise on non-zero exit (expected when agents not running)
        )

        # Parse JSON output
        statuses = json.loads(result.stdout)
        return {
            "statuses": statuses,
            "all_running": result.returncode == 0,
            "exit_code": result.returncode
        }
    except json.JSONDecodeError as e:
        print(f"ERROR: Failed to parse runtime_guard output: {e}", file=sys.stderr)
        print(f"Raw output: {result.stdout}", file=sys.stderr)
        return {
            "statuses": [],
            "all_running": False,
            "exit_code": 1,
            "error": str(e)
        }
    except Exception as e:
        print(f"ERROR: Failed to run runtime_guard: {e}", file=sys.stderr)
        return {
            "statuses": [],
            "all_running": False,
            "exit_code": 1,
            "error": str(e)
        }


def create_bus_message(guard_result: Dict) -> BusMessageV3:
    """
    Convert runtime_guard result to Bus Message v3 format.

    Args:
        guard_result: Output from run_runtime_guard()

    Returns:
        BusMessageV3 instance
    """
    statuses = guard_result["statuses"]
    all_running = guard_result["all_running"]

    # Count running vs not running
    running_count = sum(1 for s in statuses if s.get("is_running", False))
    total_count = len(statuses)

    # Create message content
    if all_running:
        status = MessageStatus.COMPLETED
        message = f"✅ All P0 KEEP agents running ({total_count}/{total_count})"
    else:
        status = MessageStatus.FAILED
        not_running = [s["name"] for s in statuses if not s.get("is_running", False)]
        message = f"❌ P0 agents NOT running ({running_count}/{total_count}): {', '.join(not_running)}"

    # Create timestamp
    now = datetime.now(timezone.utc).isoformat()
    correlation_id = f"agent_status_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"

    # Create Bus Message v3 with correct schema
    bus_msg = BusMessageV3(
        schema="v3",
        role="guardrail",
        agent="runtime_guard",
        priority=0,  # High priority for agent health
        correlation_id=correlation_id,
        idempotency_key=correlation_id,  # Use same as correlation_id for uniqueness
        created_at=now,
        updated_at=now,
        status=status,
        pointers=[
            Pointer(
                type=PointerType.FILE,
                url="aican/agents/runtime_guard.py",
                label="check_core_agents()",
                meta={"line_number": 77}
            )
        ],
        directive=Directive(
            kind=DirectiveKind.SYNC_STATUS,
            payload={
                "message": message,
                "agent_statuses": statuses,
                "all_running": all_running,
                "running_count": running_count,
                "total_count": total_count
            }
        ),
        metadata={
            "source": "scripts/report_agent_status_to_bus.py",
            "layer": "guardrail_layer_2",
            "exit_code": guard_result["exit_code"]
        }
    )

    return bus_msg


def write_to_bus(bus_msg: BusMessageV3):
    """
    Write Bus Message v3 to message bus file.

    Args:
        bus_msg: BusMessageV3 instance
    """
    # Ensure bus directory exists
    BUS_FILE.parent.mkdir(parents=True, exist_ok=True)

    # Convert to JSON (dict) - Bus Message v3 schema
    msg_dict = {
        "schema": bus_msg.schema,
        "role": bus_msg.role,
        "agent": bus_msg.agent,
        "priority": bus_msg.priority,
        "correlation_id": bus_msg.correlation_id,
        "idempotency_key": bus_msg.idempotency_key,
        "created_at": bus_msg.created_at,
        "updated_at": bus_msg.updated_at,
        "status": bus_msg.status.value if hasattr(bus_msg.status, 'value') else str(bus_msg.status),
        "pointers": [
            {
                "type": p.type.value if hasattr(p.type, 'value') else str(p.type),
                "url": p.url,
                "label": p.label,
                "meta": p.meta
            }
            for p in bus_msg.pointers
        ],
        "directive": {
            "kind": bus_msg.directive.kind.value if hasattr(bus_msg.directive.kind, 'value') else str(bus_msg.directive.kind),
            "payload": bus_msg.directive.payload
        },
        "result": bus_msg.result if bus_msg.result else None,
        "metadata": bus_msg.metadata
    }

    # Append to bus file (JSONL format)
    with open(BUS_FILE, 'a') as f:
        f.write(json.dumps(msg_dict) + '\n')

    print(f"✓ Bus message written to {BUS_FILE}")


def main():
    """
    Main entry point.

    1. Run runtime_guard to check agent status
    2. Convert to Bus Message v3
    3. Write to message bus
    """
    print("=" * 80)
    print("AGENT STATUS → BUS REPORTER (Layer 2 Guardrail)")
    print("=" * 80)
    print()

    # Step 1: Run runtime guard
    print("1. Running runtime_guard.py to check P0 KEEP agents...")
    guard_result = run_runtime_guard()

    statuses = guard_result["statuses"]
    all_running = guard_result["all_running"]

    print(f"   Checked {len(statuses)} agents")
    print(f"   Status: {'✅ ALL RUNNING' if all_running else '❌ SOME NOT RUNNING'}")
    print()

    # Step 2: Create Bus Message
    print("2. Creating Bus Message v3...")
    bus_msg = create_bus_message(guard_result)
    print(f"   Correlation ID: {bus_msg.correlation_id}")
    print(f"   Status: {bus_msg.status}")
    print(f"   Message: {bus_msg.directive.payload.get('message', 'N/A')}")
    print()

    # Step 3: Write to bus
    print("3. Writing to message bus...")
    write_to_bus(bus_msg)
    print()

    print("=" * 80)
    print(f"REPORT COMPLETE: Agent status reported to Bus v3")
    print("=" * 80)

    # Exit with runtime_guard exit code
    sys.exit(guard_result["exit_code"])


if __name__ == "__main__":
    main()
