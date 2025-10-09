#!/usr/bin/env python3
"""
Statistical Agent Daemon - TAA Component 1
Runs 50+ Big Tech validation tests continuously
"""
import sys
import json
import time
import subprocess
from pathlib import Path
from datetime import datetime

BASE = Path.home() / "DevAge"
VALIDATOR = BASE / "s23g/statistical_agent_sop_validator.py"
BIG_TECH = BASE / "s23g/big_tech_ai_validation_compliance.py"
LOGS = BASE / "s23g/logs"
REGISTRY = BASE / "bus/agent_registry.jsonl"

def log_event(event: str, data: dict):
    """Log to agent registry"""
    entry = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "agent": "statistical_agent_daemon",
        "event": event,
        **data
    }
    with open(REGISTRY, "a") as f:
        f.write(json.dumps(entry) + "\n")

def run_assessment(target_file: Path):
    """Run comprehensive statistical assessment"""
    log_event("assessment_start", {"target": str(target_file)})

    results = {
        "timestamp": datetime.utcnow().isoformat(),
        "target": str(target_file),
        "validators": []
    }

    # Run SOP validator
    try:
        result = subprocess.run(
            [sys.executable, str(VALIDATOR), str(target_file)],
            capture_output=True,
            text=True,
            timeout=120
        )
        results["validators"].append({
            "name": "sop_validator",
            "exit_code": result.returncode,
            "stdout": result.stdout[:1000],  # Truncate
            "stderr": result.stderr[:1000]
        })
    except Exception as e:
        results["validators"].append({
            "name": "sop_validator",
            "error": str(e)
        })

    # Run Big Tech compliance
    try:
        result = subprocess.run(
            [sys.executable, str(BIG_TECH), str(target_file)],
            capture_output=True,
            text=True,
            timeout=120
        )
        results["validators"].append({
            "name": "big_tech_compliance",
            "exit_code": result.returncode,
            "stdout": result.stdout[:1000],
            "stderr": result.stderr[:1000]
        })
    except Exception as e:
        results["validators"].append({
            "name": "big_tech_compliance",
            "error": str(e)
        })

    # Write outcome lock
    outcome_path = BASE / f"s23g/outcomes/STATISTICAL_ASSESSMENT_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
    outcome_path.parent.mkdir(parents=True, exist_ok=True)
    with open(outcome_path, "w") as f:
        json.dump(results, f, indent=2)

    log_event("assessment_complete", {
        "outcome_lock": str(outcome_path),
        "validators_run": len(results["validators"])
    })

    return results

def daemon_loop():
    """Main daemon loop - check for assessment triggers"""
    log_event("daemon_start", {"pid": os.getpid()})

    trigger_dir = BASE / "s23g/coordination"
    trigger_dir.mkdir(parents=True, exist_ok=True)

    while True:
        # Look for assessment triggers
        triggers = list(trigger_dir.glob("TAA_ASSESS_*.json"))

        for trigger_file in triggers:
            try:
                with open(trigger_file) as f:
                    trigger = json.load(f)

                target = Path(trigger.get("target_file", ""))
                if target.exists():
                    run_assessment(target)

                # Archive processed trigger
                archive = trigger_dir / "processed" / trigger_file.name
                archive.parent.mkdir(exist_ok=True)
                trigger_file.rename(archive)

            except Exception as e:
                log_event("trigger_error", {
                    "trigger": str(trigger_file),
                    "error": str(e)
                })

        time.sleep(10)  # Check every 10 seconds

if __name__ == "__main__":
    import os
    daemon_loop()
