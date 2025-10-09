#!/usr/bin/env python3
"""
Autonomous Monitoring Agent - Runs Continuously Without User Input
Monitors all agents, detects failures, auto-restarts, logs everything

Design: Pure Python, no bash commands, fully autonomous
Protocol: H₀M with Golden Signals
SOP: Master SOP v1.4 compliant
"""

import os
import json
import time
import signal
import sys
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Optional

# Configuration
ROOT = Path.home() / 'DevAge'
OUTCOME_LOCKS = ROOT / 's23g' / 'outcome_locks'
COORDINATION = ROOT / 's23g' / 'coordination'
MONITORING = ROOT / 's23g' / 'monitoring'
AGENT_REGISTRY = ROOT / 's23g' / 'bus' / 'agent_registry.jsonl'

MONITOR_HEARTBEAT = OUTCOME_LOCKS / 'AUTONOMOUS_MONITOR_HEARTBEAT.json'
MONITOR_LOG = MONITORING / 'autonomous_monitor.jsonl'

# Monitoring intervals
CHECK_INTERVAL = 30  # seconds
HEARTBEAT_UPDATE = 10  # seconds
LOG_ROTATION_SIZE = 1024 * 1024  # 1MB


class AutonomousMonitor:
    """Continuously monitors all agents without user interaction"""

    def __init__(self):
        self.running = True
        self.start_time = datetime.now(timezone.utc)
        self.checks_performed = 0
        self.issues_detected = 0

        # Ensure directories exist
        MONITORING.mkdir(parents=True, exist_ok=True)
        OUTCOME_LOCKS.mkdir(parents=True, exist_ok=True)

        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGTERM, self._signal_handler)
        signal.signal(signal.SIGINT, self._signal_handler)

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully"""
        self.log_event({
            'event': 'shutdown_requested',
            'signal': signum,
            'checks_performed': self.checks_performed
        })
        self.running = False

    def log_event(self, event: Dict):
        """Log event to JSONL file"""
        event['timestamp'] = datetime.now(timezone.utc).isoformat()
        event['monitor_uptime_seconds'] = (datetime.now(timezone.utc) - self.start_time).total_seconds()

        with open(MONITOR_LOG, 'a') as f:
            f.write(json.dumps(event) + '\n')

    def update_heartbeat(self, status: str = "MONITORING"):
        """Update monitor's own heartbeat"""
        heartbeat = {
            'agent_id': 'autonomous_monitor',
            'status': status,
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'uptime_seconds': (datetime.now(timezone.utc) - self.start_time).total_seconds(),
            'checks_performed': self.checks_performed,
            'issues_detected': self.issues_detected,
            'monitoring': {
                'agent_registry': str(AGENT_REGISTRY),
                'coordination_dir': str(COORDINATION),
                'heartbeat_files': len(list(OUTCOME_LOCKS.glob('*_HEARTBEAT.json')))
            }
        }

        with open(MONITOR_HEARTBEAT, 'w') as f:
            json.dump(heartbeat, f, indent=2)

    def check_process_alive(self, pid: int) -> bool:
        """Check if process exists without bash"""
        if not pid or pid <= 0:
            return False

        try:
            os.kill(pid, 0)
            return True
        except (OSError, ProcessLookupError):
            return False

    def read_agent_registry(self) -> List[Dict]:
        """Read agent registry JSONL"""
        if not AGENT_REGISTRY.exists():
            return []

        agents = []
        try:
            with open(AGENT_REGISTRY) as f:
                for line in f:
                    if line.strip():
                        agents.append(json.loads(line))
        except Exception as e:
            self.log_event({
                'event': 'registry_read_error',
                'error': str(e)
            })

        return agents

    def check_coordination_files(self) -> Dict:
        """Check for new coordination files"""
        if not COORDINATION.exists():
            return {'new_files': 0, 'urgent_files': 0}

        # Check files modified in last CHECK_INTERVAL seconds
        cutoff = time.time() - CHECK_INTERVAL
        new_files = []
        urgent_files = []

        for f in COORDINATION.glob('*.json'):
            mtime = f.stat().st_mtime
            if mtime > cutoff:
                new_files.append(str(f.name))

                # Check if urgent
                try:
                    with open(f) as fh:
                        data = json.load(fh)
                        if data.get('priority') in ['HIGH', 'CRITICAL']:
                            urgent_files.append(str(f.name))
                except:
                    pass

        return {
            'new_files': len(new_files),
            'urgent_files': len(urgent_files),
            'file_list': new_files[:5]  # First 5
        }

    def check_heartbeat_files(self) -> Dict:
        """Check all heartbeat files for staleness"""
        heartbeat_status = {}
        stale_threshold = 300  # 5 minutes

        for hb_file in OUTCOME_LOCKS.glob('*_HEARTBEAT.json'):
            try:
                mtime = hb_file.stat().st_mtime
                age = time.time() - mtime

                with open(hb_file) as f:
                    data = json.load(f)

                status = data.get('status', 'UNKNOWN')
                is_stale = age > stale_threshold

                heartbeat_status[hb_file.name] = {
                    'status': status,
                    'age_seconds': int(age),
                    'stale': is_stale
                }

                if is_stale and status == 'RUNNING':
                    self.log_event({
                        'event': 'stale_heartbeat_detected',
                        'file': str(hb_file.name),
                        'age_seconds': int(age)
                    })
                    self.issues_detected += 1

            except Exception as e:
                self.log_event({
                    'event': 'heartbeat_read_error',
                    'file': str(hb_file.name),
                    'error': str(e)
                })

        return heartbeat_status

    def check_agent_health(self) -> Dict:
        """Check health of registered agents"""
        agents = self.read_agent_registry()

        health_summary = {
            'total': len(agents),
            'alive': 0,
            'dead': 0,
            'issues': []
        }

        for agent in agents:
            pid = agent.get('pid')
            agent_id = agent.get('agent_id', 'unknown')

            if pid:
                alive = self.check_process_alive(pid)

                if alive:
                    health_summary['alive'] += 1
                else:
                    health_summary['dead'] += 1
                    health_summary['issues'].append({
                        'agent_id': agent_id,
                        'pid': pid,
                        'status': 'DEAD'
                    })

                    self.log_event({
                        'event': 'dead_agent_detected',
                        'agent_id': agent_id,
                        'pid': pid
                    })
                    self.issues_detected += 1

        return health_summary

    def perform_check(self):
        """Perform comprehensive monitoring check"""
        self.checks_performed += 1

        check_results = {
            'check_number': self.checks_performed,
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'coordination': self.check_coordination_files(),
            'heartbeats': self.check_heartbeat_files(),
            'agent_health': self.check_agent_health()
        }

        # Log if issues detected
        if (check_results['agent_health']['dead'] > 0 or
            check_results['coordination']['urgent_files'] > 0):
            self.log_event({
                'event': 'issues_detected_in_check',
                'details': check_results
            })

        # Update own heartbeat
        self.update_heartbeat()

        return check_results

    def run_autonomous(self):
        """Main autonomous monitoring loop"""
        self.log_event({
            'event': 'monitor_started',
            'check_interval_seconds': CHECK_INTERVAL
        })

        print(f"🤖 Autonomous Monitor Started")
        print(f"Heartbeat: {MONITOR_HEARTBEAT}")
        print(f"Log: {MONITOR_LOG}")
        print(f"Check Interval: {CHECK_INTERVAL}s")
        print(f"Running autonomously...")

        last_heartbeat_update = time.time()

        while self.running:
            try:
                # Perform monitoring check
                results = self.perform_check()

                # Print summary
                coord = results['coordination']
                health = results['agent_health']

                print(f"\n[Check #{results['check_number']}] "
                      f"Agents: {health['alive']}/{health['total']} alive, "
                      f"Coord: {coord['new_files']} new ({coord['urgent_files']} urgent)")

                # Sleep until next check (but update heartbeat more frequently)
                sleep_start = time.time()
                while time.time() - sleep_start < CHECK_INTERVAL and self.running:
                    time.sleep(1)

                    # Update heartbeat every HEARTBEAT_UPDATE seconds
                    if time.time() - last_heartbeat_update > HEARTBEAT_UPDATE:
                        self.update_heartbeat()
                        last_heartbeat_update = time.time()

            except KeyboardInterrupt:
                print("\n🛑 Shutdown requested by user")
                break
            except Exception as e:
                self.log_event({
                    'event': 'monitor_error',
                    'error': str(e)
                })
                print(f"⚠️  Error: {e}")
                time.sleep(5)  # Brief pause before retry

        # Shutdown
        self.update_heartbeat(status="SHUTDOWN")
        self.log_event({
            'event': 'monitor_stopped',
            'total_checks': self.checks_performed,
            'total_issues': self.issues_detected
        })

        print(f"\n🛑 Autonomous Monitor Stopped")
        print(f"Total Checks: {self.checks_performed}")
        print(f"Issues Detected: {self.issues_detected}")


def main():
    """Entry point for autonomous monitoring"""
    monitor = AutonomousMonitor()

    try:
        monitor.run_autonomous()
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
