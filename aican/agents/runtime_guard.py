#!/usr/bin/env python3
"""
Agent Runtime Guard - P0 Runtime Verification

This module implements runtime verification for long-lived agents using
ps aux checks and process verification. Part of the truth-based guardrail
system to prevent "agents running" claims without evidence.

Based on AiCan Dev Scientific Method - Layer 1: Runtime verification

Usage:
    python3 -m aican.agents.runtime_guard

Exit codes:
    0: All P0 agents are running
    1: One or more P0 agents are NOT running
"""

from dataclasses import dataclass, asdict
from typing import List, Dict
import subprocess
import json
import time
import sys


@dataclass
class AgentRuntimeStatus:
    """Runtime status for a single agent"""
    name: str
    expected_process_hint: str  # e.g. "gmail_product_agent"
    is_running: bool
    last_checked_at: float
    evidence: Dict[str, str]


def _ps_contains(hint: str) -> bool:
    """
    Check if ps aux output contains the given hint.

    Uses subprocess.run instead of os.system for better error handling.
    """
    try:
        result = subprocess.run(
            ["ps", "aux"],
            text=True,
            capture_output=True,
            check=True,
        )
        return hint in result.stdout
    except subprocess.CalledProcessError as e:
        # ps aux failed - treat as not running
        return False


def check_agent(name: str, hint: str) -> AgentRuntimeStatus:
    """
    Check if a single agent is running.

    Args:
        name: Agent name (e.g., "gmail_product_agent")
        hint: Process hint to search for in ps aux

    Returns:
        AgentRuntimeStatus with evidence
    """
    running = _ps_contains(hint)
    return AgentRuntimeStatus(
        name=name,
        expected_process_hint=hint,
        is_running=running,
        last_checked_at=time.time(),
        evidence={"ps_hint": hint, "running": str(running)},
    )


def check_core_agents() -> List[AgentRuntimeStatus]:
    """
    Check all P0 KEEP agents from the KIO framework.

    These are the agents we expect to be running:
    - NotionIntegrationAgent
    - N8nAutomationAgent
    - ProductAgentH59
    - (GmailProductAgent when Google APIs configured)

    Returns:
        List of AgentRuntimeStatus for each P0 agent
    """
    # P0 agents from KEEP category (NNP ≥ 0.70)
    hints = [
        ("notion_integration_agent", "notion_integration_agent"),
        ("n8n_automation_agent", "n8n_automation_agent"),
        ("product_agent_h59", "product_agent_h59"),
        # Gmail agent requires Google API credentials
        # ("gmail_product_agent", "gmail_product_agent"),
    ]
    return [check_agent(name, hint) for name, hint in hints]


def main():
    """
    Main entry point for runtime guard.

    Checks all P0 agents and exits with non-zero if any are not running.
    """
    statuses = check_core_agents()

    # Pretty print status
    print(json.dumps([asdict(s) for s in statuses], indent=2))

    # Check if any P0 agents are not running
    not_running = [s for s in statuses if not s.is_running]

    if not_running:
        print("\n❌ AGENTS NOT RUNNING:", file=sys.stderr)
        for s in not_running:
            print(f"   - {s.name} (expected: {s.expected_process_hint})", file=sys.stderr)
        sys.exit(1)
    else:
        print("\n✅ All P0 agents are running")
        sys.exit(0)


if __name__ == "__main__":
    main()
