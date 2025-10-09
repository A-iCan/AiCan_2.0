#!/usr/bin/env python3
"""
SOP 100% Compliance Daemon - TAA Component 3
Enforces complete SOP compliance with zero tolerance
"""
import sys
import json
import time
import subprocess
from pathlib import Path
from datetime import datetime

BASE = Path.home() / "DevAge"
ENFORCER = BASE / "s23g/sop_100_percent_compliance_enforcer.py"
LOGS = BASE / "s23g/logs"
REGISTRY = BASE / "bus/agent_registry.jsonl"

def log_event(event: str, data: dict):
    """Log to agent registry"""
    entry = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "agent": "sop_compliance_daemon",
        "event": event,
        **data
    }
    with open(REGISTRY, "a") as f:
        f.write(json.dumps(entry) + "\n")

def enforce_sop_compliance(target_file: Path):
    """Run 100% SOP compliance enforcement"""
    log_event("sop_enforcement_start", {"target": str(target_file)})

    try:
        result = subprocess.run(
            [sys.executable, str(ENFORCER), str(target_file)],
            capture_output=True,
            text=True,
            timeout=120
        )

        outcome = {
            "timestamp": datetime.utcnow().isoformat(),
            "target": str(target_file),
            "sop_enforcer": {
                "exit_code": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr
            },
            "compliance_100_percent": result.returncode == 0
        }

        # Write outcome lock
        outcome_path = BASE / f"s23g/outcomes/SOP_COMPLIANCE_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
        outcome_path.parent.mkdir(parents=True, exist_ok=True)
        with open(outcome_path, "w") as f:
            json.dump(outcome, f, indent=2)

        log_event("sop_enforcement_complete", {
            "outcome_lock": str(outcome_path),
            "compliance": outcome["compliance_100_percent"]
        })

        return outcome

    except Exception as e:
        log_event("sop_enforcement_error", {"error": str(e)})
        return None

def daemon_loop():
    """Main daemon loop"""
    log_event("daemon_start", {"pid": os.getpid()})

    trigger_dir = BASE / "s23g/coordination"
    trigger_dir.mkdir(parents=True, exist_ok=True)

    while True:
        # Look for SOP compliance triggers
        triggers = list(trigger_dir.glob("SOP_ENFORCE_*.json"))

        for trigger_file in triggers:
            try:
                with open(trigger_file) as f:
                    trigger = json.load(f)

                target = Path(trigger.get("target_file", ""))
                if target.exists():
                    enforce_sop_compliance(target)

                # Archive processed trigger
                archive = trigger_dir / "processed" / trigger_file.name
                archive.parent.mkdir(exist_ok=True)
                trigger_file.rename(archive)

            except Exception as e:
                log_event("trigger_error", {
                    "trigger": str(trigger_file),
                    "error": str(e)
                })

        time.sleep(10)

if __name__ == "__main__":
    import os
    daemon_loop()
