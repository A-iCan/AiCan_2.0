#!/usr/bin/env python3
import json
from pathlib import Path
from datetime import datetime, timezone

registry_file = Path.home() / "DevAge/s23g/bus/agent_registry.jsonl"

event = {
    "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
    "agent": "CC",
    "event": "cd_monitor_start_user_command_coordination",
    "priority": "P0_CRITICAL",
    "coordination_id": "CD_MONITOR_START_20251007_121940",
    "user_directive": "EXPLICIT_USER_APPROVED_COMMAND",
    "command": "cd ~/DevAge/s23g && python3 tools/cd_dispatch_tool.py --mode=monitor --agent=CD --bridge=claude &",
    "delegation_target": "CD",
    "method": "AppleScript_P2_execution",
    "execution_context": "iTerm P2 vertical split pane",
    "response_expected": "CD_TO_CC_MONITOR_START_COMPLETE_20251007.json",
    "deadline": "2025-10-07T12:30:00Z",
    "blocked_tasks": [
        "TAA_v2_Phase2_execution",
        "2055_pending_coordination_requests",
        "CC_CD_communication_resumption"
    ],
    "impact": "CRITICAL_PATH_BLOCKER_RESOLUTION"
}

with open(registry_file, 'a') as f:
    f.write(json.dumps(event) + '\n')

print("✅ Agent registry updated with CD Monitor START coordination (user-approved command)")
