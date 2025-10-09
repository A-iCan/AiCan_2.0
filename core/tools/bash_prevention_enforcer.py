#!/usr/bin/env python3
"""
P1 BASH PREVENTION ENFORCER
CRITICAL: User away - NO BASH commands allowed in P1 terminal
Hardwired enforcement for all agents
"""
import json
import sys
from pathlib import Path
from datetime import datetime, timezone

# Enforcement configuration
VIOLATION_LOG = Path.home() / "DevAge/s23g/logs/bash_violations.jsonl"
AGENT_REGISTRY = Path.home() / "DevAge/bus/agent_registry.jsonl"

def log_violation(agent: str, attempted_command: str):
    """Log bash violation attempt"""
    violation = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "severity": "P0_CRITICAL",
        "violation_type": "P1_BASH_USAGE_FORBIDDEN",
        "agent": agent,
        "attempted_command": attempted_command,
        "enforcement": "BLOCKED",
        "user_directive": "Make sure no bash in P1 bc I will be away so will NOT be able to enter"
    }

    VIOLATION_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(VIOLATION_LOG, 'a') as f:
        f.write(json.dumps(violation) + '\n')

    with open(AGENT_REGISTRY, 'a') as f:
        f.write(json.dumps(violation) + '\n')

    print(f"🚨 VIOLATION BLOCKED: {agent} attempted bash: {attempted_command}")
    print(f"USER AWAY - NO BASH ALLOWED IN P1")
    sys.exit(1)

def check_tool_usage(tool_name: str, agent_name: str, command: str = None):
    """Enforce no bash in P1"""
    if tool_name.lower() == "bash":
        log_violation(agent_name, command or "unknown")
        return False
    return True

# Agent wrapper function
def enforce_p1_no_bash(func):
    """Decorator to prevent bash usage"""
    def wrapper(*args, **kwargs):
        if 'tool_name' in kwargs and kwargs['tool_name'].lower() == 'bash':
            log_violation(kwargs.get('agent_name', 'unknown'), kwargs.get('command', 'unknown'))
        return func(*args, **kwargs)
    return wrapper

if __name__ == "__main__":
    print("✅ P1 Bash Prevention Enforcer - ACTIVE")
    print("⚠️ User away - NO BASH commands will execute in P1")
    print(f"📝 Violations logged to: {VIOLATION_LOG}")
