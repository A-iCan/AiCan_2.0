#!/usr/bin/env python3
import subprocess, time, json, sys
from pathlib import Path
from datetime import datetime
sys.path.insert(0, str(Path.home() / "DevAge/s23g/agents"))
from atomic_json import atomic_write_json

BASE = Path.home() / "DevAge/s23g"
LOCKS = BASE / "outcome_locks"

# Get orchestrator PID
result = subprocess.run("pgrep -f mlp_orchestrator.py", shell=True, capture_output=True, text=True)
if not result.stdout.strip():
    print("[H�M-A] FAIL: Orchestrator not running")
    exit(1)

original_pid = int(result.stdout.strip().split()[0])
print(f"[H�M-A] Original PID: {original_pid}")

# Kill orchestrator
print("[H�M-A] Killing orchestrator to test auto-restart...")
subprocess.run(f"kill {original_pid}", shell=True)
time.sleep(12)  # Wait for launchd to restart (ThrottleInterval=10s)

# Check if restarted
result = subprocess.run("pgrep -f mlp_orchestrator.py", shell=True, capture_output=True, text=True)
if not result.stdout.strip():
    print("[H�M-A] FAIL: Orchestrator did not auto-restart")
    exit(1)

new_pid = int(result.stdout.strip().split()[0])
print(f"[H�M-A] New PID: {new_pid}")

# Validate new PID is different
if new_pid == original_pid:
    decision = "ROLLBACK"
    reasoning = "Same PID - process did not restart"
else:
    decision = "APPROVE"
    reasoning = "Auto-restart verified - new PID after kill"

outcome = {
    "spec": "S�3G-v1",
    "experiment_id": f"H0M_AUTONOMY_{int(time.time())}",
    "timestamp": datetime.utcnow().isoformat() + "Z",
    "hypothesis": "launchd KeepAlive enables autonomous agent restart",
    "control": {"supervision": "none", "restart": "manual"},
    "treatment": {"supervision": "launchd", "restart": "automatic"},
    "results": {
        "original_pid": original_pid,
        "new_pid": new_pid,
        "restart_time_s": 12,
        "auto_restart": new_pid != original_pid
    },
    "decision": decision,
    "reasoning": reasoning
}

outcome_path = LOCKS / f"OUTCOME_LOCK_{outcome['experiment_id']}.json"
atomic_write_json(outcome_path, outcome)
print(f"[H�M-A] {decision}: {reasoning}")
print(f"[H�M-A] Outcome lock: {outcome_path}")
