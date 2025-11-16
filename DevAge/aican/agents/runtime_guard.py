from __future__ import annotations

import json
import subprocess
import time
from dataclasses import dataclass
from typing import Dict, List


@dataclass
class AgentRuntimeStatus:
	name: str
	expected_process_hint: str
	is_running: bool
	last_checked_at: float
	evidence: Dict[str, str]


def _ps_contains(hint: str) -> bool:
	try:
		out = subprocess.run(["ps", "aux"], text=True, capture_output=True, check=True).stdout
		return hint in out
	except Exception:
		return False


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
	hints = [
		("gmail_product_agent", "gmail_product_agent.py"),
		("product_agent_h59", "product_agent_h59.py"),
		("notion_integration_agent", "notion_integration_agent.py"),
		("email_agent", "email_agent_persistent.py"),
	]
	return [check_agent(name, hint) for name, hint in hints]


if __name__ == "__main__":
	statuses = check_core_agents()
	print(json.dumps([s.__dict__ for s in statuses], indent=2))
	# Exit non-zero if any core agent expected to be running is not
	if any(not s.is_running for s in statuses):
		raise SystemExit(1)


