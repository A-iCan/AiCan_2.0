#!/usr/bin/env python3
"""
Auto-Deploy Script - Launches autonomous monitor without bash
Pure Python deployment for maximum reliability
"""

import os
import sys
import json
import subprocess
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path.home() / 'DevAge'
MONITOR_SCRIPT = ROOT / 's23g' / 'tools' / 'autonomous_monitor.py'
MONITOR_LOG = ROOT / 's23g' / 'monitoring' / 'autonomous_monitor_output.log'
PID_FILE = ROOT / 's23g' / 'monitoring' / 'autonomous_monitor.pid'
DEPLOYMENT_LOG = ROOT / 's23g' / 'coordination' / 'AUTO_DEPLOYMENT_LOG.jsonl'

def log_deployment(event: dict):
    """Log deployment events"""
    event['timestamp'] = datetime.now(timezone.utc).isoformat()
    DEPLOYMENT_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(DEPLOYMENT_LOG, 'a') as f:
        f.write(json.dumps(event) + '\n')

def check_already_running() -> bool:
    """Check if monitor already running"""
    if not PID_FILE.exists():
        return False

    try:
        pid = int(PID_FILE.read_text().strip())
        os.kill(pid, 0)  # Check if process exists
        return True
    except (OSError, ValueError):
        # Stale PID file
        PID_FILE.unlink()
        return False

def deploy_monitor():
    """Deploy autonomous monitor in background"""

    # Ensure directories exist
    MONITOR_LOG.parent.mkdir(parents=True, exist_ok=True)
    PID_FILE.parent.mkdir(parents=True, exist_ok=True)

    # Check if already running
    if check_already_running():
        old_pid = PID_FILE.read_text().strip()
        print(f"✅ Autonomous monitor already running (PID: {old_pid})")
        log_deployment({
            'event': 'deployment_skipped',
            'reason': 'already_running',
            'pid': old_pid
        })
        return True

    # Launch monitor in background
    try:
        with open(MONITOR_LOG, 'w') as log_file:
            process = subprocess.Popen(
                [sys.executable, str(MONITOR_SCRIPT)],
                stdout=log_file,
                stderr=subprocess.STDOUT,
                start_new_session=True  # Detach from parent
            )

        # Save PID
        PID_FILE.write_text(str(process.pid))

        print(f"✅ Autonomous monitor deployed (PID: {process.pid})")
        print(f"   Log: {MONITOR_LOG}")
        print(f"   Heartbeat: ~/DevAge/s23g/outcome_locks/AUTONOMOUS_MONITOR_HEARTBEAT.json")

        log_deployment({
            'event': 'monitor_deployed',
            'pid': process.pid,
            'log_file': str(MONITOR_LOG)
        })

        return True

    except Exception as e:
        print(f"❌ Deployment failed: {e}")
        log_deployment({
            'event': 'deployment_failed',
            'error': str(e)
        })
        return False

if __name__ == '__main__':
    success = deploy_monitor()
    sys.exit(0 if success else 1)
