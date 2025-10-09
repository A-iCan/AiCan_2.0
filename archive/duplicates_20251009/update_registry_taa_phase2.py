#!/usr/bin/env python3
import json
from pathlib import Path
from datetime import datetime, timezone

registry_file = Path.home() / "DevAge/s23g/bus/agent_registry.jsonl"

event = {
    "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
    "agent": "CC",
    "event": "taa_v2_phase2_orchestration_plan_created",
    "priority": "P1_HIGH",
    "plan_file": "TAA_V2_PHASE2_ORCHESTRATION_PLAN.md",
    "target": {
        "sample_size": 300,
        "duration_hours": 48,
        "collection_rate": 6.25,
        "statistical_power": 0.90,
        "fpr_threshold": 0.01
    },
    "success_criteria": [
        "n_actual >= 300",
        "power >= 0.80",
        "p_value < 0.05",
        "FPR <= 0.01",
        "Golden Signals healthy",
        "Triple-Agent approval >= 80/100"
    ],
    "blocked_by": "CD_Monitor_restart_coordination",
    "can_start_when": "Scientist_Agent_running_and_CD_Monitor_active",
    "estimated_start": "2025-10-07T13:00:00Z",
    "estimated_completion": "2025-10-09T13:00:00Z"
}

with open(registry_file, 'a') as f:
    f.write(json.dumps(event) + '\n')

print("✅ Agent registry updated with TAA v2 Phase 2 orchestration plan")
