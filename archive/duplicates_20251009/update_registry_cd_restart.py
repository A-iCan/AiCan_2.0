#!/usr/bin/env python3
import json
from pathlib import Path
from datetime import datetime, timezone

registry_file = Path.home() / "DevAge/s23g/bus/agent_registry.jsonl"

event = {
    "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
    "agent": "CC",
    "event": "cd_monitor_restart_coordination",
    "priority": "P1_HIGH",
    "coordination_id": "CD_MONITOR_RESTART_20251007_121330",
    "reason": "CD_Monitor_stopped_2055_pending_requests_not_processing",
    "delegation_target": "CD",
    "method": "AppleScript_P2_execution",
    "response_expected": "CD_TO_CC_RESTART_COMPLETE_20251007.json",
    "deadline": "2025-10-07T12:30:00Z"
}

with open(registry_file, 'a') as f:
    f.write(json.dumps(event) + '\n')

print("✅ Agent registry updated with CD Monitor restart coordination")
