#!/usr/bin/env python3
"""
Agent Monitor Guardian - Continuous agent health monitoring and failure documentation
SOP Version: v1.2
Protocol: H₀M + Agent SDK + Golden Signals

Monitors all agents, detects crashes, documents failures/successes, auto-restarts
"""
import os
import sys
import json
import time
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
import psutil

class AgentMonitorGuardian:
    def __init__(self, devage_root: Path = Path.home() / 'DevAge'):
        self.root = devage_root
        self.registry = self.root / 'bus' / 'agent_registry.jsonl'
        self.monitoring_dir = self.root / 's23g' / 'monitoring'
        self.monitoring_dir.mkdir(parents=True, exist_ok=True)

        # Monitoring configuration
        self.check_interval = 30  # seconds
        self.restart_cooldown = 60  # seconds between restart attempts
        self.max_restart_attempts = 3

        # Track agent states
        self.agent_states = {}
        self.restart_history = {}
        self.failure_log = self.monitoring_dir / 'agent_failures.jsonl'
        self.success_log = self.monitoring_dir / 'agent_successes.jsonl'
        self.metrics_log = self.monitoring_dir / 'agent_metrics.jsonl'

        # Expected agents to monitor
        # REMOVED: email_agent_persistent.py and fb_agent.py (TAA Score: 25/100 - dummy agents)
        # Per TAA assessment 2025-10-06: Both are zombie processes with no real functionality
        self.expected_agents = {
            'scientist_agent.py': {
                'name': 'Scientist Agent',
                'priority': 'MEDIUM',
                'auto_restart': True,
                'critical': False
            },
            'taa_scientist_advisory.py': {
                'name': 'TAA Scientist Advisory',
                'priority': 'MEDIUM',
                'auto_restart': True,
                'critical': False
            }
        }

    def log_event(self, event_type: str, agent: str, data: dict = None):
        """Log monitoring event to registry"""
        entry = {
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'agent': 'agent_monitor_guardian',
            'event_type': event_type,
            'monitored_agent': agent
        }
        if data:
            entry.update(data)

        with open(self.registry, 'a') as f:
            f.write(json.dumps(entry) + '\n')

    def log_failure(self, agent: str, failure_data: dict):
        """Log agent failure for improvement analysis"""
        entry = {
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'agent': agent,
            'failure_type': failure_data.get('type', 'UNKNOWN'),
            'details': failure_data,
            'restart_attempted': failure_data.get('restart_attempted', False),
            'restart_successful': failure_data.get('restart_successful', False)
        }
        with open(self.failure_log, 'a') as f:
            f.write(json.dumps(entry) + '\n')

    def log_success(self, agent: str, success_data: dict):
        """Log agent success for improvement analysis"""
        entry = {
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'agent': agent,
            'success_type': success_data.get('type', 'UNKNOWN'),
            'details': success_data
        }
        with open(self.success_log, 'a') as f:
            f.write(json.dumps(entry) + '\n')

    def log_metrics(self, agent: str, metrics: dict):
        """Log agent performance metrics"""
        entry = {
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'agent': agent,
            'metrics': metrics
        }
        with open(self.metrics_log, 'a') as f:
            f.write(json.dumps(entry) + '\n')

    def find_agent_process(self, script_name: str) -> Optional[psutil.Process]:
        """Find running process for agent script"""
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                cmdline = proc.info['cmdline']
                if cmdline and any(script_name in arg for arg in cmdline):
                    return proc
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return None

    def get_agent_metrics(self, process: psutil.Process) -> dict:
        """Collect performance metrics from agent process"""
        try:
            with process.oneshot():
                return {
                    'cpu_percent': process.cpu_percent(interval=0.1),
                    'memory_mb': process.memory_info().rss / 1024 / 1024,
                    'num_threads': process.num_threads(),
                    'create_time': datetime.fromtimestamp(process.create_time()).isoformat(),
                    'status': process.status()
                }
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return None

    def restart_agent(self, script_name: str, config: dict) -> bool:
        """Attempt to restart crashed agent"""
        agent_name = config['name']

        # Check restart cooldown
        last_restart = self.restart_history.get(script_name, {}).get('last_restart')
        if last_restart:
            cooldown_end = last_restart + timedelta(seconds=self.restart_cooldown)
            if datetime.utcnow() < cooldown_end:
                self.log_event('restart_cooldown', agent_name, {
                    'cooldown_remaining_seconds': (cooldown_end - datetime.utcnow()).total_seconds()
                })
                return False

        # Check max restart attempts
        restart_count = self.restart_history.get(script_name, {}).get('count', 0)
        if restart_count >= self.max_restart_attempts:
            self.log_event('max_restarts_exceeded', agent_name, {
                'restart_count': restart_count,
                'max_attempts': self.max_restart_attempts
            })
            return False

        # Attempt restart
        try:
            script_path = self.root / script_name
            if not script_path.exists():
                # Try other common locations
                for location in [
                    Path.home() / 'aican-agents' / script_name,
                    self.root / 's23g' / 'agents' / script_name
                ]:
                    if location.exists():
                        script_path = location
                        break

            if not script_path.exists():
                self.log_failure(agent_name, {
                    'type': 'RESTART_FAILED',
                    'reason': 'Script not found',
                    'searched_paths': [str(self.root / script_name)]
                })
                return False

            # Launch agent in background
            log_file = self.root / f"{script_name.replace('.py', '')}.log"
            subprocess.Popen(
                ['nohup', 'python3', str(script_path)],
                stdout=open(log_file, 'a'),
                stderr=subprocess.STDOUT,
                start_new_session=True
            )

            # Update restart history
            self.restart_history[script_name] = {
                'count': restart_count + 1,
                'last_restart': datetime.utcnow()
            }

            self.log_event('agent_restarted', agent_name, {
                'script': script_name,
                'restart_count': restart_count + 1,
                'log_file': str(log_file)
            })

            self.log_success(agent_name, {
                'type': 'AUTO_RESTART',
                'restart_count': restart_count + 1
            })

            return True

        except Exception as e:
            self.log_failure(agent_name, {
                'type': 'RESTART_EXCEPTION',
                'error': str(e),
                'restart_attempted': True,
                'restart_successful': False
            })
            return False

    def check_agent_health(self, script_name: str, config: dict):
        """Check health of a single agent"""
        agent_name = config['name']
        process = self.find_agent_process(script_name)

        if process:
            # Agent is running - collect metrics
            metrics = self.get_agent_metrics(process)
            if metrics:
                self.log_metrics(agent_name, metrics)

                # Check for performance issues
                if metrics['cpu_percent'] > 90:
                    self.log_event('high_cpu_usage', agent_name, {
                        'cpu_percent': metrics['cpu_percent']
                    })

                if metrics['memory_mb'] > 500:  # 500MB threshold
                    self.log_event('high_memory_usage', agent_name, {
                        'memory_mb': metrics['memory_mb']
                    })

                # Log success if agent was previously down
                prev_state = self.agent_states.get(script_name, {}).get('running', False)
                if not prev_state:
                    self.log_success(agent_name, {
                        'type': 'AGENT_RECOVERY',
                        'pid': process.pid
                    })

                self.agent_states[script_name] = {
                    'running': True,
                    'pid': process.pid,
                    'last_check': datetime.utcnow(),
                    'metrics': metrics
                }

        else:
            # Agent is NOT running - handle crash
            prev_running = self.agent_states.get(script_name, {}).get('running', False)

            if prev_running:
                # Agent crashed!
                self.log_event('agent_crashed', agent_name, {
                    'was_pid': self.agent_states[script_name].get('pid'),
                    'critical': config.get('critical', False)
                })

                self.log_failure(agent_name, {
                    'type': 'AGENT_CRASH',
                    'previous_pid': self.agent_states[script_name].get('pid'),
                    'critical': config.get('critical', False)
                })

            # Attempt auto-restart if configured
            if config.get('auto_restart', False):
                restarted = self.restart_agent(script_name, config)
                if restarted:
                    self.log_event('auto_restart_success', agent_name)
                else:
                    self.log_event('auto_restart_failed', agent_name)

            self.agent_states[script_name] = {
                'running': False,
                'last_check': datetime.utcnow()
            }

    def generate_status_report(self) -> dict:
        """Generate comprehensive status report"""
        report = {
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'total_agents_monitored': len(self.expected_agents),
            'agents_running': sum(1 for state in self.agent_states.values() if state.get('running')),
            'agents_down': sum(1 for state in self.agent_states.values() if not state.get('running')),
            'agent_details': {},
            'recent_failures': self._get_recent_failures(hours=1),
            'recent_successes': self._get_recent_successes(hours=1)
        }

        for script_name, state in self.agent_states.items():
            config = self.expected_agents.get(script_name, {})
            report['agent_details'][config.get('name', script_name)] = {
                'running': state.get('running', False),
                'pid': state.get('pid'),
                'last_check': state.get('last_check', '').isoformat() if state.get('last_check') else None,
                'metrics': state.get('metrics'),
                'priority': config.get('priority'),
                'critical': config.get('critical')
            }

        return report

    def _get_recent_failures(self, hours: int) -> List[dict]:
        """Get failures from last N hours"""
        if not self.failure_log.exists():
            return []

        cutoff = datetime.utcnow() - timedelta(hours=hours)
        recent = []

        with open(self.failure_log, 'r') as f:
            for line in f:
                try:
                    entry = json.loads(line)
                    timestamp = datetime.fromisoformat(entry['timestamp'].replace('Z', '+00:00'))
                    if timestamp > cutoff:
                        recent.append(entry)
                except:
                    continue

        return recent

    def _get_recent_successes(self, hours: int) -> List[dict]:
        """Get successes from last N hours"""
        if not self.success_log.exists():
            return []

        cutoff = datetime.utcnow() - timedelta(hours=hours)
        recent = []

        with open(self.success_log, 'r') as f:
            for line in f:
                try:
                    entry = json.loads(line)
                    timestamp = datetime.fromisoformat(entry['timestamp'].replace('Z', '+00:00'))
                    if timestamp > cutoff:
                        recent.append(entry)
                except:
                    continue

        return recent

    def run(self):
        """Main monitoring loop"""
        self.log_event('monitor_started', 'guardian', {
            'pid': os.getpid(),
            'agents_monitored': len(self.expected_agents),
            'check_interval': self.check_interval
        })

        print(f"🔍 Agent Monitor Guardian started (PID: {os.getpid()})")
        print(f"📊 Monitoring {len(self.expected_agents)} agents every {self.check_interval}s")
        print(f"📝 Logs: {self.monitoring_dir}")

        iteration = 0
        while True:
            try:
                iteration += 1

                # Check all expected agents
                for script_name, config in self.expected_agents.items():
                    self.check_agent_health(script_name, config)

                # Generate status report every 10 iterations (5 minutes)
                if iteration % 10 == 0:
                    report = self.generate_status_report()
                    report_file = self.monitoring_dir / f"status_report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
                    with open(report_file, 'w') as f:
                        json.dump(report, f, indent=2)

                    print(f"📊 Status: {report['agents_running']}/{report['total_agents_monitored']} agents running")

                time.sleep(self.check_interval)

            except KeyboardInterrupt:
                self.log_event('monitor_stopped', 'guardian')
                print("\n🛑 Agent Monitor Guardian stopped")
                break
            except Exception as e:
                self.log_event('monitor_error', 'guardian', {'error': str(e)})
                time.sleep(60)  # Wait before retrying

if __name__ == '__main__':
    monitor = AgentMonitorGuardian()
    monitor.run()
