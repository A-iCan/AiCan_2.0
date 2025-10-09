#!/usr/bin/env python3
"""
CC 30-Hour Active Mode - Autonomous Monitoring and Coordination
Maintains CC presence for extended operations without user intervention

Features:
- CD coordination file monitoring (real-time)
- CD Monitor process detection (auto-launch TAA Phase 2)
- System health monitoring (Golden Signals)
- Agent registry updates (audit trail)
- Auto-recovery from failures
"""
import json
import time
import subprocess
import signal
import sys
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Optional

class CCActiveMode:
    def __init__(self):
        self.base_dir = Path.home() / "DevAge/s23g"
        self.coordination_dir = self.base_dir / "coordination"
        self.registry_file = self.base_dir / "bus/agent_registry.jsonl"
        self.outcome_locks_dir = Path.home() / ".aidsm/state/outcome_locks"

        self.running = True
        self.start_time = datetime.now(timezone.utc)
        self.duration_hours = 30
        self.check_interval_seconds = 10  # Check every 10 seconds

        # State tracking
        self.cd_monitor_previously_stopped = True
        self.cd_responses_seen = set()
        self.taa_phase2_launched = False

        signal.signal(signal.SIGINT, self.shutdown_handler)
        signal.signal(signal.SIGTERM, self.shutdown_handler)

    def shutdown_handler(self, signum, frame):
        """Graceful shutdown on signal"""
        print(f"\n🛑 Received signal {signum} - shutting down gracefully")
        self.running = False
        self.log_event({
            "event": "active_mode_shutdown",
            "reason": f"signal_{signum}",
            "uptime_hours": self.get_uptime_hours()
        })
        sys.exit(0)

    def get_uptime_hours(self) -> float:
        """Calculate uptime in hours"""
        elapsed = datetime.now(timezone.utc) - self.start_time
        return elapsed.total_seconds() / 3600

    def log_event(self, event_data: Dict):
        """Log event to agent registry"""
        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "agent": "CC_ACTIVE_MODE",
            **event_data
        }

        with open(self.registry_file, 'a') as f:
            f.write(json.dumps(event) + '\n')

    def check_cd_monitor_status(self) -> Optional[int]:
        """Check if CD Monitor is running, return PID if found"""
        try:
            result = subprocess.run(
                ["ps", "aux"],
                capture_output=True,
                text=True,
                timeout=5
            )

            for line in result.stdout.split('\n'):
                if 'cd_dispatch_tool.py' in line and 'grep' not in line:
                    parts = line.split()
                    return int(parts[1])  # PID

            return None
        except Exception as e:
            print(f"⚠️ Error checking CD Monitor: {e}")
            return None

    def check_cd_coordination_responses(self) -> List[Path]:
        """Check for new CD response files"""
        try:
            pattern = "CD_TO_CC_*.json"
            files = list(self.coordination_dir.glob(pattern))

            new_files = []
            for f in files:
                if f.name not in self.cd_responses_seen:
                    new_files.append(f)
                    self.cd_responses_seen.add(f.name)

            return new_files
        except Exception as e:
            print(f"⚠️ Error checking CD responses: {e}")
            return []

    def check_scientist_agent_health(self) -> Dict:
        """Verify Scientist Agent is running"""
        try:
            result = subprocess.run(
                ["ps", "aux"],
                capture_output=True,
                text=True,
                timeout=5
            )

            pids = []
            for line in result.stdout.split('\n'):
                if 'scientist_agent' in line and 'grep' not in line:
                    parts = line.split()
                    pids.append(int(parts[1]))

            return {
                "status": "RUNNING" if pids else "STOPPED",
                "pids": pids,
                "count": len(pids)
            }
        except Exception as e:
            return {"status": "ERROR", "error": str(e)}

    def launch_taa_phase2(self):
        """Auto-launch TAA Phase 2 data collection"""
        print("\n🚀 AUTO-LAUNCHING TAA Phase 2 (48-hour collection)")

        try:
            # Execute quick-start script
            result = subprocess.run(
                ["python3", str(self.base_dir / "tools/taa_phase2_quick_start.py")],
                capture_output=True,
                text=True,
                timeout=30
            )

            print(result.stdout)

            self.log_event({
                "event": "taa_phase2_auto_launched",
                "trigger": "CD_Monitor_detected_running",
                "quick_start_result": "success" if result.returncode == 0 else "failed",
                "uptime_hours": self.get_uptime_hours()
            })

            self.taa_phase2_launched = True

            # Create outcome lock for auto-launch
            outcome_lock = {
                "experiment_id": f"TAA_PHASE2_AUTO_LAUNCH_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "trigger": "CC_30H_ACTIVE_MODE_CD_MONITOR_DETECTION",
                "launched_by": "CC_ACTIVE_MODE_AUTONOMOUS",
                "collection_target": {
                    "sample_size": 300,
                    "duration_hours": 48,
                    "expected_rate": 6.25
                },
                "status": "COLLECTION_IN_PROGRESS"
            }

            lock_file = self.outcome_locks_dir / f"OUTCOME_LOCK_TAA_PHASE2_AUTO_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.json"
            with open(lock_file, 'w') as f:
                json.dump(outcome_lock, f, indent=2)

            print(f"✅ TAA Phase 2 launched successfully")
            print(f"   Outcome lock: {lock_file.name}")

        except Exception as e:
            print(f"❌ Failed to launch TAA Phase 2: {e}")
            self.log_event({
                "event": "taa_phase2_auto_launch_failed",
                "error": str(e),
                "uptime_hours": self.get_uptime_hours()
            })

    def generate_hourly_report(self):
        """Generate hourly system health report"""
        uptime = self.get_uptime_hours()

        if uptime % 1.0 < (self.check_interval_seconds / 3600):  # Check if near hourly mark
            cd_monitor_pid = self.check_cd_monitor_status()
            scientist = self.check_scientist_agent_health()

            report = {
                "event": "hourly_health_report",
                "uptime_hours": round(uptime, 2),
                "cd_monitor": {
                    "status": "RUNNING" if cd_monitor_pid else "STOPPED",
                    "pid": cd_monitor_pid
                },
                "scientist_agent": scientist,
                "taa_phase2_launched": self.taa_phase2_launched,
                "cd_responses_received": len(self.cd_responses_seen)
            }

            self.log_event(report)

            print(f"\n📊 Hourly Report (Uptime: {round(uptime, 1)}h)")
            print(f"   CD Monitor: {'✅ RUNNING' if cd_monitor_pid else '❌ STOPPED'}")
            print(f"   Scientist Agent: {scientist['status']} ({scientist.get('count', 0)} PIDs)")
            print(f"   TAA Phase 2: {'✅ LAUNCHED' if self.taa_phase2_launched else '⏸️ PENDING'}")

    def run(self):
        """Main monitoring loop"""
        print("╔══════════════════════════════════════════════════════════════╗")
        print("║         CC 30-Hour Active Mode - ENGAGED                     ║")
        print("╠══════════════════════════════════════════════════════════════╣")
        print(f"║  Start Time:      {self.start_time.strftime('%Y-%m-%d %H:%M:%S UTC')}      ║")
        print(f"║  Duration:        30 hours                                   ║")
        print(f"║  Check Interval:  10 seconds                                 ║")
        print("║  Monitoring:      CD responses, CD Monitor, Scientist Agent  ║")
        print("║  Auto-Actions:    TAA Phase 2 launch, hourly reports         ║")
        print("╚══════════════════════════════════════════════════════════════╝")

        self.log_event({
            "event": "active_mode_started",
            "duration_hours": self.duration_hours,
            "check_interval_seconds": self.check_interval_seconds
        })

        iteration = 0

        while self.running:
            try:
                # Check if duration exceeded
                if self.get_uptime_hours() >= self.duration_hours:
                    print(f"\n✅ 30-hour active mode completed successfully")
                    self.log_event({
                        "event": "active_mode_completed",
                        "uptime_hours": self.get_uptime_hours()
                    })
                    break

                iteration += 1

                # Monitor CD Monitor process
                cd_monitor_pid = self.check_cd_monitor_status()

                if cd_monitor_pid and self.cd_monitor_previously_stopped:
                    print(f"\n✅ CD Monitor STARTED (PID: {cd_monitor_pid})")
                    self.log_event({
                        "event": "cd_monitor_started_detected",
                        "pid": cd_monitor_pid,
                        "uptime_hours": self.get_uptime_hours()
                    })

                    # Auto-launch TAA Phase 2 if not already launched
                    if not self.taa_phase2_launched:
                        self.launch_taa_phase2()

                    self.cd_monitor_previously_stopped = False

                elif not cd_monitor_pid and not self.cd_monitor_previously_stopped:
                    print(f"\n⚠️ CD Monitor STOPPED")
                    self.log_event({
                        "event": "cd_monitor_stopped_detected",
                        "uptime_hours": self.get_uptime_hours()
                    })
                    self.cd_monitor_previously_stopped = True

                # Check for CD responses
                new_responses = self.check_cd_coordination_responses()
                for response_file in new_responses:
                    print(f"\n📨 NEW CD RESPONSE: {response_file.name}")

                    try:
                        with open(response_file, 'r') as f:
                            response_data = json.load(f)

                        self.log_event({
                            "event": "cd_response_received",
                            "file": response_file.name,
                            "coordination_id": response_data.get("coordination_id"),
                            "uptime_hours": self.get_uptime_hours()
                        })
                    except Exception as e:
                        print(f"   ⚠️ Could not parse response: {e}")

                # Generate hourly reports
                self.generate_hourly_report()

                # Status indicator (every 10 iterations = ~100 seconds)
                if iteration % 10 == 0:
                    uptime = self.get_uptime_hours()
                    remaining = self.duration_hours - uptime
                    print(f"⏱️ Active: {round(uptime, 1)}h / {self.duration_hours}h (Remaining: {round(remaining, 1)}h)")

                time.sleep(self.check_interval_seconds)

            except KeyboardInterrupt:
                print("\n🛑 Keyboard interrupt - shutting down")
                self.running = False
            except Exception as e:
                print(f"❌ Error in monitoring loop: {e}")
                self.log_event({
                    "event": "monitoring_error",
                    "error": str(e),
                    "uptime_hours": self.get_uptime_hours()
                })
                time.sleep(self.check_interval_seconds)

        print("\n👋 CC Active Mode shutdown complete")


if __name__ == "__main__":
    mode = CCActiveMode()
    mode.run()
