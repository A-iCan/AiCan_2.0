"""
Runtime Guard - P0 process verification for the agent ecosystem.

Provides ps-based checks that can be invoked from CI, monitoring,
or other agents to verify that critical long-lived services are up.
"""

from dataclasses import dataclass, asdict
from typing import Dict, List, Tuple
import subprocess
import json
import time
import sys


@dataclass
class AgentRuntimeStatus:
    """Runtime status for a single agent."""

    name: str
    expected_process_hint: str
    is_running: bool
    last_checked_at: float
    evidence: Dict[str, str]
    p0_required: bool = False


def _ps_contains(hint: str) -> bool:
    """Return True if any process line contains the hint."""

    try:
        result = subprocess.run(
            ["ps", "aux"],
            capture_output=True,
            text=True,
            check=True,
            timeout=10,
        )
    except (subprocess.SubprocessError, subprocess.TimeoutExpired) as exc:
        print(f"Warning: ps aux failed: {exc}", file=sys.stderr)
        return False

    return hint in result.stdout


def check_agent(name: str, hint: str, p0_required: bool = False) -> AgentRuntimeStatus:
    """Check runtime status for a single agent process."""

    running = _ps_contains(hint)
    return AgentRuntimeStatus(
        name=name,
        expected_process_hint=hint,
        is_running=running,
        last_checked_at=time.time(),
        evidence={
            "check_method": "ps aux contains",
            "hint": hint,
            "running": str(running),
        },
        p0_required=p0_required,
    )


def check_core_agents() -> List[AgentRuntimeStatus]:
    """
    Check the curated set of core agents and services.

    Update the hints list when new persistent services are introduced.
    """

    hints: List[Tuple[str, str, bool]] = [
        ("OfferSlotEngineAPI", "offer_api_server.py", True),
        ("MasterTAAAgent", "master_taa_agent.py", True),
        ("GmailProductAgent", "gmail_product_agent_daemon.py", True),
        ("product_agent_h59", "product_agent_h59", True),
        ("notion_integration_agent", "notion_integration_agent", True),
        ("n8n_automation_agent", "n8n_automation_agent", False),
        ("email_agent", "email_agent", False),
        ("master_orchestrator", "master_orchestrator", False),
    ]

    return [check_agent(name, hint, p0) for name, hint, p0 in hints]


def get_operational_status() -> Dict[str, object]:
    """
    Aggregate core-agent runtime into an ecosystem status summary.
    """

    statuses = check_core_agents()
    p0_statuses = [s for s in statuses if s.p0_required]
    p1_statuses = [s for s in statuses if not s.p0_required]

    p0_running = sum(1 for s in p0_statuses if s.is_running)
    p1_running = sum(1 for s in p1_statuses if s.is_running)

    blockers = [s.name for s in p0_statuses if not s.is_running]
    operational = len(blockers) == 0

    return {
        "checked_at": time.time(),
        "operational": operational,
        "p0_agents_total": len(p0_statuses),
        "p0_agents_running": p0_running,
        "p1_agents_total": len(p1_statuses),
        "p1_agents_running": p1_running,
        "blockers": blockers,
        "agents": [asdict(s) for s in statuses],
    }


def main() -> None:
    """CLI entry point."""

    summary = get_operational_status()
    print(json.dumps(summary, indent=2))

    if summary["operational"]:
        print(
            f"\n✅ All P0 agents operational "
            f"({summary['p0_agents_running']}/{summary['p0_agents_total']})"
        )
        sys.exit(0)

    print("\n" + "=" * 70, file=sys.stderr)
    print("⚠️  CRITICAL: AGENTS NOT OPERATIONAL", file=sys.stderr)
    print("=" * 70, file=sys.stderr)
    print(
        f"\nP0 agents not running: {', '.join(summary['blockers'])}",
        file=sys.stderr,
    )
    print(
        f"\nRunning: "
        f"{summary['p0_agents_running']}/{summary['p0_agents_total']} P0 agents",
        file=sys.stderr,
    )
    print(
        "\nNote: Most AiCan agents are on-demand (not persistent processes).",
        file=sys.stderr,
    )
    print(
        "This check ensures critical daemons are alive; "
        "non-persistent agents will appear offline until invoked.",
        file=sys.stderr,
    )
    print("=" * 70 + "\n", file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    main()
