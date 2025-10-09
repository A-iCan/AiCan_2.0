#!/usr/bin/env python3
"""
P1 AGENT WRAPPER - Mandatory wrapper for all Task tool delegations
Ensures bash prevention in delegated agents
"""
import json
import sys
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List

class P1AgentWrapper:
    """Wrap all agent delegations with bash prevention"""

    def __init__(self):
        self.base_path = Path.home() / "DevAge"
        self.agent_registry = self.base_path / "bus/agent_registry.jsonl"

    def wrap_task_delegation(
        self,
        subagent_type: str,
        description: str,
        prompt: str,
        strict_enforcement: bool = True
    ) -> Dict:
        """Wrap Task tool delegation with bash prevention"""

        # Inject bash prevention into prompt
        enhanced_prompt = f"""
🚨 CRITICAL P1 ENFORCEMENT - NO BASH ALLOWED 🚨

User is away and CANNOT provide Enter input for bash commands.
You MUST use only these tools:
✅ Write
✅ Read
✅ Task (for further delegation)
✅ Grep
✅ Glob
✅ Edit

❌ FORBIDDEN: Bash tool (zero exceptions)

Any bash usage will be LOGGED and BLOCKED immediately.

=== ORIGINAL TASK ===
{prompt}

=== EXECUTION PROTOCOL ===
1. Assess task requirements
2. Choose ONLY allowed tools (no bash)
3. If system execution needed, coordinate with D1 via outcome lock
4. Log all actions to agent_registry.jsonl
5. Report completion with evidence

Proceed autonomously with allowed tools only.
"""

        # Log delegation
        self.log_delegation(subagent_type, description, strict_enforcement)

        return {
            "subagent_type": subagent_type,
            "description": description,
            "prompt": enhanced_prompt,
            "enforcement_applied": True,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

    def log_delegation(self, subagent_type: str, description: str, strict: bool):
        """Log delegation with enforcement status"""
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "agent": "P1_AGENT_WRAPPER",
            "event": "task_delegation_wrapped",
            "subagent_type": subagent_type,
            "description": description,
            "bash_prevention": "STRICT" if strict else "PERMISSIVE",
            "allowed_tools": ["Write", "Read", "Task", "Grep", "Glob", "Edit"],
            "forbidden_tools": ["Bash"]
        }

        with open(self.agent_registry, 'a') as f:
            f.write(json.dumps(entry) + '\n')

if __name__ == "__main__":
    wrapper = P1AgentWrapper()

    # Example usage
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        task = wrapper.wrap_task_delegation(
            subagent_type="general-purpose",
            description="Test delegation with bash prevention",
            prompt="Execute test task"
        )
        print(json.dumps(task, indent=2))
