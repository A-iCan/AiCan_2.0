#!/usr/bin/env python3
"""
Cron Heartbeat Monitor - Autonomous monitoring with self-healing
Authority: SOP v25.2 § Infrastructure Resilience
Created: 2025-11-19T13:19:00Z
Purpose: Detect execution gaps, auto-repair, and alert on persistent failures
"""

import os
import sys
import time
import subprocess
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Configuration
PROJECT_ROOT = Path(__file__).resolve().parent.parent
ORCHESTRATOR_LOG = PROJECT_ROOT / "logs" / "orchestrator-cron.log"
HEARTBEAT_LOG = PROJECT_ROOT / "logs" / "cron-heartbeat.log"
HEARTBEAT_STATE = PROJECT_ROOT / "logs" / "cron-heartbeat-state.json"
CRON_GUARD_SCRIPT = PROJECT_ROOT / "scripts" / "cron_health_guard.sh"

# Thresholds
EXPECTED_INTERVAL_SECONDS = 300  # 5 minutes
GAP_WARNING_THRESHOLD = 600      # 10 minutes (2 missed executions)
GAP_CRITICAL_THRESHOLD = 900     # 15 minutes (3 missed executions)
MAX_AUTO_REPAIR_ATTEMPTS = 3     # Maximum repair attempts before escalation


class HeartbeatMonitor:
    def __init__(self):
        self.state = self.load_state()
        self.log_file = open(HEARTBEAT_LOG, "a")

    def log(self, level: str, message: str):
        """Thread-safe logging to both stdout and file"""
        timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        log_line = f"{timestamp} - {level} - {message}\n"
        print(log_line.strip())
        self.log_file.write(log_line)
        self.log_file.flush()

    def load_state(self) -> Dict:
        """Load persistent state (repair attempts, last alert, etc.)"""
        if HEARTBEAT_STATE.exists():
            try:
                with open(HEARTBEAT_STATE) as f:
                    return json.load(f)
            except Exception as e:
                print(f"Warning: Failed to load state: {e}")
        return {
            "repair_attempts": 0,
            "last_alert_time": None,
            "last_gap_detected": None,
            "total_gaps_detected": 0,
            "total_repairs": 0
        }

    def save_state(self):
        """Persist state to disk"""
        try:
            with open(HEARTBEAT_STATE, "w") as f:
                json.dump(self.state, f, indent=2)
        except Exception as e:
            self.log("ERROR", f"Failed to save state: {e}")

    def get_last_execution_time(self) -> Optional[datetime]:
        """Extract last execution timestamp from orchestrator log (in system local time)"""
        if not ORCHESTRATOR_LOG.exists():
            self.log("ERROR", f"Orchestrator log not found: {ORCHESTRATOR_LOG}")
            return None

        try:
            with open(ORCHESTRATOR_LOG) as f:
                lines = f.readlines()

            # Find last "AGENT HEALTH CHECK" timestamp
            for line in reversed(lines):
                if "AGENT HEALTH CHECK" in line:
                    # Extract timestamp: "2025-11-19 05:15:00,596"
                    # NOTE: This timestamp is in system LOCAL time, not UTC
                    parts = line.split(" - ")
                    if len(parts) >= 1:
                        timestamp_str = parts[0].split(",")[0]  # Remove milliseconds
                        return datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S")

            self.log("WARNING", "No execution timestamps found in log")
            return None

        except Exception as e:
            self.log("ERROR", f"Failed to parse orchestrator log: {e}")
            return None

    def calculate_gap(self, last_execution: datetime) -> int:
        """Calculate time gap since last execution in seconds"""
        # IMPORTANT: last_execution is in LOCAL time (from log), now should be LOCAL too
        import time as time_module
        now = datetime.fromtimestamp(time_module.time())  # Local time
        gap = (now - last_execution).total_seconds()
        return int(gap)

    def run_cron_guard(self, mode: str = "check") -> Tuple[bool, str]:
        """Execute cron health guard script"""
        try:
            result = subprocess.run(
                [str(CRON_GUARD_SCRIPT), mode],
                capture_output=True,
                text=True,
                timeout=30
            )
            return result.returncode == 0, result.stdout + result.stderr
        except Exception as e:
            return False, f"Guard execution failed: {e}"

    def auto_repair(self) -> bool:
        """Attempt automated repair of cron system"""
        self.log("INFO", "Attempting auto-repair...")

        # Check repair attempt limit
        if self.state["repair_attempts"] >= MAX_AUTO_REPAIR_ATTEMPTS:
            self.log("ERROR", f"Max repair attempts ({MAX_AUTO_REPAIR_ATTEMPTS}) exceeded - manual intervention required")
            return False

        # Run cron guard in repair mode
        success, output = self.run_cron_guard("repair")

        if success:
            self.state["repair_attempts"] = 0  # Reset on success
            self.state["total_repairs"] += 1
            self.log("SUCCESS", "Auto-repair completed successfully")
            self.log("INFO", f"Repair output:\n{output}")
            self.save_state()
            return True
        else:
            self.state["repair_attempts"] += 1
            self.log("ERROR", f"Auto-repair failed (attempt {self.state['repair_attempts']}/{MAX_AUTO_REPAIR_ATTEMPTS})")
            self.log("ERROR", f"Repair output:\n{output}")
            self.save_state()
            return False

    def alert(self, severity: str, message: str):
        """Generate alerts (log + future integrations: Discord, Slack, etc.)"""
        self.log(severity, f"ALERT: {message}")

        # Update alert timestamp
        self.state["last_alert_time"] = datetime.utcnow().isoformat()
        self.save_state()

        # TODO: Integrate with Discord/Slack webhooks
        # For now, alerts go to log file which Team Bus can monitor

    def check_heartbeat(self):
        """Main heartbeat check logic"""
        self.log("INFO", "=" * 70)
        self.log("INFO", "CRON HEARTBEAT MONITOR - HEALTH CHECK")
        self.log("INFO", "=" * 70)

        # Get last execution time
        last_execution = self.get_last_execution_time()

        if last_execution is None:
            self.alert("CRITICAL", "Cannot determine last execution time - orchestrator may have never run")
            return

        # Calculate gap
        gap_seconds = self.calculate_gap(last_execution)
        gap_minutes = gap_seconds / 60

        self.log("INFO", f"Last execution: {last_execution.strftime('%Y-%m-%d %H:%M:%S UTC')}")
        self.log("INFO", f"Time since last execution: {gap_minutes:.1f} minutes ({gap_seconds}s)")
        self.log("INFO", f"Expected interval: {EXPECTED_INTERVAL_SECONDS}s (5 minutes)")

        # Determine health status
        if gap_seconds <= EXPECTED_INTERVAL_SECONDS + 60:  # Allow 1 minute tolerance
            self.log("SUCCESS", "✅ Heartbeat HEALTHY - cron executing on schedule")
            self.state["repair_attempts"] = 0  # Reset repair counter
            self.save_state()

        elif gap_seconds <= GAP_WARNING_THRESHOLD:
            self.log("WARNING", f"⚠️  Minor delay detected: {gap_minutes:.1f}m (warning threshold: {GAP_WARNING_THRESHOLD/60}m)")

        elif gap_seconds <= GAP_CRITICAL_THRESHOLD:
            self.state["total_gaps_detected"] += 1
            self.state["last_gap_detected"] = datetime.utcnow().isoformat()
            self.save_state()

            self.alert("WARNING", f"Execution gap detected: {gap_minutes:.1f}m - initiating auto-repair")

            # Run validation first
            guard_ok, output = self.run_cron_guard("validate")

            if not guard_ok:
                self.log("WARNING", "Cron validation failed - attempting repair")
                self.auto_repair()
            else:
                self.log("INFO", "Cron configuration valid - gap may be due to system sleep/load")

        else:  # gap > CRITICAL_THRESHOLD
            self.state["total_gaps_detected"] += 1
            self.state["last_gap_detected"] = datetime.utcnow().isoformat()
            self.save_state()

            self.alert("CRITICAL", f"CRITICAL execution gap: {gap_minutes:.1f}m - multiple executions missed")

            # Attempt repair
            if self.auto_repair():
                self.log("SUCCESS", "Auto-repair successful - monitoring for recovery")
            else:
                self.alert("CRITICAL", "Auto-repair FAILED - manual intervention required")

        # Print state summary
        self.log("INFO", "=" * 70)
        self.log("INFO", f"Monitor Statistics:")
        self.log("INFO", f"  Total gaps detected: {self.state['total_gaps_detected']}")
        self.log("INFO", f"  Total repairs: {self.state['total_repairs']}")
        self.log("INFO", f"  Current repair attempts: {self.state['repair_attempts']}/{MAX_AUTO_REPAIR_ATTEMPTS}")
        self.log("INFO", "=" * 70)

    def __del__(self):
        """Cleanup on exit"""
        if hasattr(self, 'log_file'):
            self.log_file.close()


def main():
    monitor = HeartbeatMonitor()
    monitor.check_heartbeat()


if __name__ == "__main__":
    main()
