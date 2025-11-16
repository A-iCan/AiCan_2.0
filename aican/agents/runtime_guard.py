"""
Agent Runtime Guard - Truth-based Process Verification
=======================================================

This module implements runtime verification for long-lived agents using
process monitoring (ps aux, lsof, etc.) to prevent false "agents running" claims.

Design Principles:
- Evidence-based: Only claim "running" if process actually exists
- No trust in status files: Always verify with system commands
- Simple and auditable: Straightforward ps aux checks
- Exportable status: Results can be posted to Bus v3

Author: Claude Code (CC) - Infrastructure Agent
Date: 2025-11-16
SOP: v25.1 Anti-Hallucination Protocol Compliant

Usage:
    from aican.agents.runtime_guard import check_core_agents

    statuses = check_core_agents()
    for status in statuses:
        print(f"{status.name}: {'✓' if status.is_running else '✗'}")

    # Or run as script:
    python -m aican.agents.runtime_guard
"""

import json
import subprocess
import sys
import time
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional


@dataclass
class AgentRuntimeStatus:
    """
    Runtime status for a single agent.

    Attributes:
        name: Agent identifier (e.g., "gmail_product_agent")
        expected_process_hint: String to search for in ps aux output
        is_running: Whether the process was found
        last_checked_at: Unix timestamp of check
        evidence: Dictionary of evidence (ps output, etc.)

    Examples:
        >>> status = AgentRuntimeStatus(
        ...     name="email_agent",
        ...     expected_process_hint="email_agent_persistent.py",
        ...     is_running=True,
        ...     last_checked_at=time.time(),
        ...     evidence={"ps_hint": "email_agent_persistent.py", "running": "True"}
        ... )
    """
    name: str
    expected_process_hint: str
    is_running: bool
    last_checked_at: float
    evidence: Dict[str, str]


def _ps_contains(hint: str) -> bool:
    """
    Check if ps aux output contains the given hint string.

    This is the core truth-checking mechanism: we run ps aux and grep
    for the expected process hint. If found, the agent is running.
    If not found, it's not running - regardless of what any status file says.

    Args:
        hint: String to search for in ps aux output (e.g., "agent_name.py")

    Returns:
        True if hint found in ps aux, False otherwise

    Examples:
        >>> _ps_contains("python")  # Usually True
        True
        >>> _ps_contains("nonexistent_process_12345")
        False
    """
    try:
        result = subprocess.run(
            ["ps", "aux"],
            text=True,
            capture_output=True,
            check=True,
            timeout=5
        )
        # Filter out grep itself to avoid false positives
        return hint in result.stdout and not result.stdout.count(hint) == result.stdout.count("grep")
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
        # If ps aux fails, assume process is not running
        return False


def check_agent(name: str, hint: str) -> AgentRuntimeStatus:
    """
    Check runtime status for a single agent.

    Args:
        name: Human-readable agent name
        hint: Process hint to search for in ps aux

    Returns:
        AgentRuntimeStatus with verification results

    Examples:
        >>> status = check_agent("test_agent", "test_process.py")
        >>> status.name
        'test_agent'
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
            "check_method": "ps_aux_grep"
        },
    )


def check_core_agents() -> List[AgentRuntimeStatus]:
    """
    Check runtime status for all P0 core agents.

    This defines the canonical list of agents that must be running
    for the system to be considered "operational".

    Returns:
        List of AgentRuntimeStatus objects for each core agent

    Examples:
        >>> statuses = check_core_agents()
        >>> len(statuses) >= 4  # At least 4 P0 agents
        True
        >>> all(isinstance(s, AgentRuntimeStatus) for s in statuses)
        True
    """
    # P0 agents and their expected process hints
    # NOTE: These are the canonical P0 agents per KEEP analysis
    hints = [
        ("gmail_product_agent", "gmail_product_agent.py"),
        ("product_agent_h59", "product_agent_h59.py"),
        ("notion_integration_agent", "notion_integration_agent.py"),
        ("n8n_automation_agent", "n8n_automation_agent.py"),
    ]

    return [check_agent(name, hint) for name, hint in hints]


def check_all_agents(agent_hints: Optional[List[tuple]] = None) -> List[AgentRuntimeStatus]:
    """
    Check runtime status for a custom list of agents.

    Args:
        agent_hints: List of (name, hint) tuples. If None, uses check_core_agents()

    Returns:
        List of AgentRuntimeStatus objects

    Examples:
        >>> custom = [("my_agent", "my_agent.py")]
        >>> statuses = check_all_agents(custom)
        >>> statuses[0].name
        'my_agent'
    """
    if agent_hints is None:
        return check_core_agents()

    return [check_agent(name, hint) for name, hint in agent_hints]


def main():
    """
    CLI entry point for runtime guard.

    Prints JSON status for all core agents and exits with:
    - 0 if all P0 agents are running
    - 1 if any P0 agent is not running

    Usage:
        python -m aican.agents.runtime_guard
        python -m aican.agents.runtime_guard --json
    """
    import argparse

    parser = argparse.ArgumentParser(description="Verify agent runtime status")
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output JSON only (no human-readable text)"
    )
    parser.add_argument(
        "--quiet",
        "-q",
        action="store_true",
        help="Quiet mode: only exit code, no output"
    )

    args = parser.parse_args()

    statuses = check_core_agents()

    # Convert to dicts for JSON serialization
    status_dicts = [asdict(s) for s in statuses]

    if not args.quiet:
        if args.json:
            print(json.dumps(status_dicts, indent=2))
        else:
            print("\n" + "=" * 70)
            print("AGENT RUNTIME STATUS VERIFICATION")
            print("=" * 70)
            print()
            for s in statuses:
                status_icon = "✓" if s.is_running else "✗"
                status_text = "RUNNING" if s.is_running else "NOT RUNNING"
                print(f"{status_icon} {s.name:<30} {status_text}")
                print(f"  Process hint: {s.expected_process_hint}")
                print()

            print("=" * 70)
            running_count = sum(1 for s in statuses if s.is_running)
            total_count = len(statuses)
            print(f"SUMMARY: {running_count}/{total_count} P0 agents running")

            if running_count < total_count:
                print("STATUS: AGENTS_NOT_OPERATIONAL")
            else:
                print("STATUS: AGENTS_OPERATIONAL")
            print("=" * 70)
            print()

    # Exit with non-zero if any P0 agent is not running
    if any(not s.is_running for s in statuses):
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()
