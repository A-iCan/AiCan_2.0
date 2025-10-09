#!/usr/bin/env python3
"""
BASH VIOLATION TRACKER - Comprehensive Logging and Alerting
"""
import json
import sys
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Optional

class BashViolationTracker:
    """Track and log all bash violations with comprehensive context"""

    def __init__(self):
        self.base_path = Path.home() / "DevAge"
        self.violation_log = self.base_path / "s23g/logs/bash_violations.jsonl"
        self.agent_registry = self.base_path / "bus/agent_registry.jsonl"
        self.violation_log.parent.mkdir(parents=True, exist_ok=True)

    def log_violation(
        self,
        agent: str,
        attempted_command: str,
        context: Optional[Dict] = None,
        stack_trace: Optional[str] = None
    ) -> None:
        """Log violation with full context"""
        violation = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "severity": "P0_CRITICAL",
            "violation_type": "P1_BASH_USAGE_FORBIDDEN",
            "agent": agent,
            "attempted_command": attempted_command,
            "enforcement": "BLOCKED",
            "context": context or {},
            "stack_trace": stack_trace,
            "user_away": True,
            "autonomy_requirement": "P1_NO_BASH_ZERO_EXCEPTIONS"
        }

        # Write to violation log
        with open(self.violation_log, 'a') as f:
            f.write(json.dumps(violation) + '\n')

        # Write to agent registry for CD visibility
        with open(self.agent_registry, 'a') as f:
            f.write(json.dumps(violation) + '\n')

        # Create alert file
        alert_file = self.base_path / "s23g/logs/VIOLATION_ALERT.json"
        with open(alert_file, 'w') as f:
            json.dump({
                "status": "ACTIVE_VIOLATION",
                "count": self.get_violation_count(),
                "latest": violation,
                "action_required": "IMMEDIATE_FIX"
            }, f, indent=2)

    def get_violation_count(self) -> int:
        """Count total violations today"""
        if not self.violation_log.exists():
            return 0

        today = datetime.now(timezone.utc).date()
        count = 0

        with open(self.violation_log, 'r') as f:
            for line in f:
                try:
                    entry = json.loads(line)
                    timestamp = datetime.fromisoformat(entry['timestamp'].replace('Z', '+00:00'))
                    if timestamp.date() == today:
                        count += 1
                except:
                    pass

        return count

    def check_tool_usage(self, tool_name: str, agent_name: str, command: str = None) -> bool:
        """Check if tool usage is allowed, log violation if not"""
        if tool_name.lower() == "bash":
            self.log_violation(
                agent=agent_name,
                attempted_command=command or "unknown",
                context={
                    "tool": tool_name,
                    "blocked_reason": "P1_USER_AWAY_NO_INPUT",
                    "allowed_tools": ["Write", "Read", "Task", "Grep", "Glob", "Edit"]
                }
            )
            return False
        return True

if __name__ == "__main__":
    tracker = BashViolationTracker()

    if len(sys.argv) > 1:
        # Test mode
        if sys.argv[1] == "test":
            tracker.log_violation(
                agent="TEST_AGENT",
                attempted_command="bash test.sh",
                context={"test": True}
            )
            print(f"✅ Test violation logged. Total today: {tracker.get_violation_count()}")
        elif sys.argv[1] == "count":
            print(f"Violations today: {tracker.get_violation_count()}")
    else:
        print("Usage: bash_violation_tracker.py [test|count]")
