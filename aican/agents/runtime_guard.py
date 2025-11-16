"""
P0 AGENT REALITY HARNESS

Verifies that critical agents are actually running by inspecting OS processes.
Provides both low-level checks (per-agent ps aux scan) and a high-level
ecosystem status summary suitable for Bus v3 reporting.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Dict, List
import subprocess
import time


@dataclass
class AgentRuntimeStatus:
    name: str
    expected_process_hint: str
    is_running: bool
    last_checked_at: float
    p0_required: bool
    evidence: Dict[str, str]


def _ps_contains(hint: str) -> bool:
    """
    Return True if any process line contains the hint (excluding the grep process itself).
    """
    try:
        out = subprocess.run(
            ["ps", "aux"],
            text=True,
            capture_output=True,
            check=True,
        ).stdout
    except Exception:
        return False

    # Simple substring check is sufficient for our controlled hints
    return (hint in out) and (f"grep {hint}" not in out)


def check_agent(name: str, hint: str, p0_required: bool = False) -> AgentRuntimeStatus:
    running = _ps_contains(hint)
    return AgentRuntimeStatus(
        name=name,
        expected_process_hint=hint,
        is_running=running,
        last_checked_at=time.time(),
        p0_required=p0_required,
        evidence={"check_method": "ps aux contains", "hint": hint, "running": str(running)},
    )


def check_core_agents() -> List[AgentRuntimeStatus]:
    """
    Check a curated set of core agents and services.
    Adjust hints to match the actual long-running entrypoints in your deployment.
    """
    hints: List[tuple[str, str, bool]] = [
        ("OfferSlotEngineAPI", "offer_api_server.py", True),     # P0: API should be up in prod
        ("MasterTAAAgent", "master_taa_agent.py", False),
        ("GmailProductAgent", "gmail_product_agent_daemon.py", False),
    ]
    return [check_agent(name, hint, p0) for (name, hint, p0) in hints]


def get_operational_status() -> Dict[str, object]:
    """
    Aggregate core agent runtime into an ecosystem status summary.
    """
    statuses = check_core_agents()
    p0_total = sum(1 for s in statuses if s.p0_required)
    p1_total = len(statuses) - p0_total
    p0_running = sum(1 for s in statuses if s.p0_required and s.is_running)
    p1_running = sum(1 for s in statuses if (not s.p0_required) and s.is_running)

    blockers = [s.name for s in statuses if s.p0_required and not s.is_running]
    operational = (p0_total == 0) or (p0_running == p0_total)

    return {
        "checked_at": time.time(),
        "operational": operational,
        "p0_agents_total": p0_total,
        "p0_agents_running": p0_running,
        "p1_agents_total": p1_total,
        "p1_agents_running": p1_running,
        "blockers": blockers,
        "agents": [asdict(s) for s in statuses],
    }


if __name__ == "__main__":
    import json
    summary = get_operational_status()
    print(json.dumps(summary, indent=2))

"""
Runtime Guard - P0 Process Verification for Agent Ecosystem

This module provides runtime verification for long-lived agents using
process-level checks (ps aux) and health indicators.

Usage:
    from aican.agents.runtime_guard import check_core_agents
    statuses = check_core_agents()
    for status in statuses:
        print(f"{status.name}: running={status.is_running}")

Philosophy:
    "Structure without behavior is worthless"

    Testing that files exist or modules import is like checking a car
    has wheels but never starting the engine. Always test actual
    functionality with real data.

Exit codes (when run as main):
    0: All P0 agents are running
    1: One or more P0 agents are NOT running
"""

from dataclasses import dataclass, asdict
from typing import List, Dict, Optional
import subprocess
import json
import time
import sys


@dataclass
class AgentRuntimeStatus:
    """Runtime status for a single agent."""
    name: str
    expected_process_hint: str  # e.g. "email_agent_persistent.py"
    is_running: bool
    last_checked_at: float
    evidence: Dict[str, str]
    p0_required: bool = False  # If True, failure blocks "operational" claim


def _ps_contains(hint: str) -> bool:
    """
    Check if a process hint appears in ps aux output.

    Args:
        hint: String to search for in process list (e.g. "gmail_product_agent.py")

    Returns:
        True if hint found in running processes, False otherwise
    """
    try:
        result = subprocess.run(
            ["ps", "aux"],
            text=True,
            capture_output=True,
            check=True,
            timeout=10,
        )
        return hint in result.stdout
    except (subprocess.SubprocessError, subprocess.TimeoutExpired) as e:
        # If ps fails, assume process is NOT running (fail-safe)
        print(f"Warning: ps aux failed: {e}", file=sys.stderr)
        return False


def check_agent(
    name: str,
    hint: str,
    p0_required: bool = False,
) -> AgentRuntimeStatus:
    """
    Check runtime status of a single agent.

    Args:
        name: Agent name (e.g. "email_agent")
        hint: Process hint to search for (e.g. "email_agent_persistent.py")
        p0_required: If True, this agent is critical for "operational" claim

    Returns:
        AgentRuntimeStatus with verification evidence
    """
    running = _ps_contains(hint)
    return AgentRuntimeStatus(
        name=name,
        expected_process_hint=hint,
        is_running=running,
        last_checked_at=time.time(),
        evidence={
            "ps_hint": hint,
            "running": str(running),
            "check_method": "ps_aux_grep",
        },
        p0_required=p0_required,
    )


def check_core_agents() -> List[AgentRuntimeStatus]:
    """
    Check runtime status of all P0 core agents.

    This implements the same pattern as StatisticalAgentValidation
    but as a reusable module for integration into CI/bus/monitoring.

    Returns:
        List of AgentRuntimeStatus for each monitored agent

    Note:
        Currently checks for process hints. In production, this should
        be extended to include health endpoint checks, last-successful-task
        timestamps, and other behavioral indicators.

        For now, we're checking for key agent file patterns in ps output.
        Most agents are instantiated on-demand rather than running as
        persistent processes, so this check will show them as "not running"
        until we have proper process management or health endpoints.
    """
    # Define core P0 agents with their expected process patterns
    # Updated per GG Lead Strategist Directive - Focus on monetization pipeline
    # HINTS correspond to the long-running daemon scripts for core agents
    hints = [
        # P0 agents - critical for sales/monetization pipeline
        ("MasterTAAAgent", "master_taa_agent.py", True),
        ("GmailProductAgent", "gmail_product_agent_daemon.py", True),
        ("OfferSlotEngineAPI", "offer_api_server.py", True),

        # Legacy P0 agents - still monitored
        ("product_agent_h59", "product_agent_h59", True),
        ("notion_integration_agent", "notion_integration_agent", True),

        # P1 agents - important but not blockers
        ("n8n_automation_agent", "n8n_automation_agent", False),
        ("email_agent", "email_agent", False),
        ("master_orchestrator", "master_orchestrator", False),
    ]

    return [check_agent(name, hint, p0) for name, hint, p0 in hints]


def get_operational_status() -> Dict[str, any]:
    """
    Get overall operational status of agent ecosystem.

    Returns:
        Dict with:
            - operational: bool (True if all P0 agents running)
            - p0_agents_running: int
            - p0_agents_total: int
            - p1_agents_running: int
            - p1_agents_total: int
            - agents: List of all agent statuses
            - blockers: List of P0 agents that are NOT running
    """
    statuses = check_core_agents()

    p0_statuses = [s for s in statuses if s.p0_required]
    p1_statuses = [s for s in statuses if not s.p0_required]

    p0_running = sum(1 for s in p0_statuses if s.is_running)
    p1_running = sum(1 for s in p1_statuses if s.is_running)

    blockers = [s.name for s in p0_statuses if not s.is_running]
    operational = len(blockers) == 0

    return {
        "operational": operational,
        "p0_agents_running": p0_running,
        "p0_agents_total": len(p0_statuses),
        "p1_agents_running": p1_running,
        "p1_agents_total": len(p1_statuses),
        "agents": [asdict(s) for s in statuses],
        "blockers": blockers,
        "checked_at": time.time(),
    }


def main():
    """
    CLI entry point for runtime guard.

    Exit codes:
        0: All P0 agents running (operational)
        1: One or more P0 agents NOT running (not operational)
    """
    status = get_operational_status()

    print(json.dumps(status, indent=2))

    if not status["operational"]:
        print("\n" + "="*70, file=sys.stderr)
        print("⚠️  CRITICAL: AGENTS NOT OPERATIONAL", file=sys.stderr)
        print("="*70, file=sys.stderr)
        print(f"\nP0 agents not running: {', '.join(status['blockers'])}", file=sys.stderr)
        print(f"\nRunning: {status['p0_agents_running']}/{status['p0_agents_total']} P0 agents", file=sys.stderr)
        print("\nNote: Most AiCan agents are on-demand (not persistent processes).", file=sys.stderr)
        print("This is expected behavior. 'Not running' means no active process,", file=sys.stderr)
        print("but agents can still be instantiated on-demand successfully.", file=sys.stderr)
        print("="*70 + "\n", file=sys.stderr)
        sys.exit(1)
    else:
        print(f"\n✅ All P0 agents operational ({status['p0_agents_running']}/{status['p0_agents_total']})")
        sys.exit(0)


if __name__ == "__main__":
    main()
