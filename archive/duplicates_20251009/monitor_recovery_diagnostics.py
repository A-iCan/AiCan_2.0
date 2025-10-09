#!/usr/bin/env python3
"""
Recovery Diagnostics Monitor - K FLOW Track 3
Monitors P1 recovery execution and captures diagnostics in real-time
"""

import json
import time
from pathlib import Path
from datetime import datetime, timezone

# Configuration
DEV = Path.home() / "DevAge"
STATE = Path.home() / ".aidsm/state"
COORD = DEV / "s23g/coordination"
LOGS = STATE / "logs"

# Monitoring targets
DIAG_PATTERN = "P1_RECOVERY_DIAG_*.json"
LOG_PATTERN = "p1_recovery_*.log"

def monitor_recovery(duration_seconds=60, interval_seconds=5):
    """
    Monitor P1 recovery execution

    Args:
        duration_seconds: Total monitoring duration
        interval_seconds: Check interval
    """
    print(f"🔍 [K FLOW Track 3] Recovery Diagnostics Monitor")
    print(f"Monitoring for {duration_seconds}s (interval: {interval_seconds}s)")
    print(f"Diagnostic pattern: {DIAG_PATTERN}")
    print(f"Log pattern: {LOG_PATTERN}")
    print()

    start_time = time.time()
    iteration = 0

    while (time.time() - start_time) < duration_seconds:
        iteration += 1
        print(f"--- Iteration {iteration} @ {datetime.now(timezone.utc).isoformat()} ---")

        # Check for diagnostic files
        diag_files = list(COORD.glob(DIAG_PATTERN))
        if diag_files:
            latest_diag = max(diag_files, key=lambda p: p.stat().st_mtime)
            print(f"✅ Found diagnostic: {latest_diag.name}")

            try:
                with open(latest_diag, 'r') as f:
                    diag_data = json.load(f)
                    print(f"   Diagnostics: {json.dumps(diag_data, indent=2)}")
            except json.JSONDecodeError:
                # Might be tmux format, read as text
                with open(latest_diag, 'r') as f:
                    print(f"   Raw diagnostic: {f.read()}")
        else:
            print(f"⏳ No diagnostic files found yet")

        # Check for log files
        log_files = list(LOGS.glob(LOG_PATTERN))
        if log_files:
            latest_log = max(log_files, key=lambda p: p.stat().st_mtime)
            print(f"✅ Found log: {latest_log.name}")

            # Tail last 10 lines
            with open(latest_log, 'r') as f:
                lines = f.readlines()
                print(f"   Last 10 lines:")
                for line in lines[-10:]:
                    print(f"     {line.rstrip()}")
        else:
            print(f"⏳ No log files found yet")

        print()
        time.sleep(interval_seconds)

    print(f"✅ Monitoring complete ({duration_seconds}s elapsed)")

if __name__ == "__main__":
    monitor_recovery()
