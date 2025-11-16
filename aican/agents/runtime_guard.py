# P0: runtime verification for long-lived agents
from dataclasses import dataclass
from typing import List, Dict
import subprocess
import json
import time

@dataclass
class AgentRuntimeStatus:
    name: str
    expected_process_hint: str
    is_running: bool
    last_checked_at: float
    evidence: Dict[str, str]

def _ps_contains(hint: str) -> bool:
    # Check if a process containing the hint is running
    out = subprocess.run(
        ["ps", "aux"],
        text=True,
        capture_output=True,
    ).stdout
    return hint in out

def check_agent(name: str, hint: str) -> AgentRuntimeStatus:
    running = _ps_contains(hint)
    return AgentRuntimeStatus(
        name=name,
        expected_process_hint=hint,
        is_running=running,
        last_checked_at=time.time(),
        evidence={"ps_hint": hint, "running": str(running)},
    )

def check_core_agents() -> List[AgentRuntimeStatus]:
    # HINTS must match the actual deployment script names (e.g., nohup python3 email_agent_persistent.py)
    hints = [
        ("gmail_product_agent", "gmail_product_agent.py"),
        ("product_agent_h59", "product_agent_h59.py"),
        ("notion_integration_agent", "notion_integration_agent.py"),
        ("master_orchestrator", "master_taa_agent.py"),
    ]
    return [check_agent(name, hint) for name, hint in hints]

if __name__ == "__main__":
    statuses = check_core_agents()
    print(json.dumps([s.__dict__ for s in statuses], indent=2))
    # CRITICAL: Exit non-zero if any P0 agent is not running
    if any(not s.is_running and s.name in ("gmail_product_agent", "master_orchestrator") for s in statuses):
        raise SystemExit(1)
