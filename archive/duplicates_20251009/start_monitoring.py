#!/usr/bin/env python3
"""
Agent Monitoring Startup Script

Starts Prometheus endpoints for all configured agents and establishes
monitoring connections to running processes.
"""

import json
import sys
import time
import psutil
import signal
from pathlib import Path
from datetime import datetime
from typing import Dict, List

# Add monitoring to path
sys.path.insert(0, str(Path(__file__).parent))

from aican_monitoring import AgentMonitor, start_prometheus_endpoint

CONFIG_FILE = Path(__file__).parent / "agent_monitoring_config.json"
MONITORING_BASE = Path.home() / "DevAge" / "s23g" / "monitoring"
PIDS_FILE = MONITORING_BASE / "monitoring_pids.json"


class MonitoringOrchestrator:
    """Orchestrate monitoring for all agents"""

    def __init__(self):
        self.config = self._load_config()
        self.monitors: Dict[str, AgentMonitor] = {}
        self.servers = []

    def _load_config(self) -> dict:
        """Load monitoring configuration"""
        with open(CONFIG_FILE) as f:
            return json.load(f)

    def start_all_monitors(self):
        """Start monitoring for all configured agents"""
        print("=" * 70)
        print("AiCan Agent Monitoring System - Startup")
        print("=" * 70)
        print()

        active_agents = []

        for agent_config in self.config['agents']:
            name = agent_config['name']
            pid = agent_config.get('pid')
            port = agent_config['prometheus_port']
            enabled = agent_config.get('monitoring_enabled', True)

            if not enabled:
                print(f"⊘ {name:<25} DISABLED (not deployed)")
                continue

            # Verify process is running
            if pid:
                try:
                    process = psutil.Process(pid)
                    if not process.is_running():
                        print(f"⚠ {name:<25} PID {pid} not running - skipping")
                        continue
                except psutil.NoSuchProcess:
                    print(f"⚠ {name:<25} PID {pid} not found - skipping")
                    continue

            # Create monitor
            try:
                monitor = AgentMonitor(name, pid=pid if pid else None)
                self.monitors[name] = monitor

                # Start Prometheus endpoint
                server = start_prometheus_endpoint(monitor, port)
                self.servers.append(server)

                print(f"✓ {name:<25} Port {port}  PID {pid or 'N/A'}")
                active_agents.append({
                    'name': name,
                    'pid': pid,
                    'port': port,
                    'monitor_pid': psutil.Process().pid
                })

            except Exception as e:
                print(f"✗ {name:<25} ERROR: {e}")

        print()
        print(f"Active Agents: {len(active_agents)}/{len(self.config['agents'])}")
        print()

        # Save monitoring PIDs
        self._save_monitoring_state(active_agents)

        return active_agents

    def _save_monitoring_state(self, active_agents: List[dict]):
        """Save monitoring state"""
        state = {
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'monitor_pid': psutil.Process().pid,
            'active_agents': active_agents,
            'config_file': str(CONFIG_FILE)
        }

        MONITORING_BASE.mkdir(parents=True, exist_ok=True)
        with open(PIDS_FILE, 'w') as f:
            json.dump(state, f, indent=2)

        print(f"Monitoring state saved to: {PIDS_FILE}")

    def collect_all_metrics(self):
        """Collect metrics from all monitors"""
        metrics_summary = []

        for name, monitor in self.monitors.items():
            try:
                # Collect system metrics
                sys_metrics = monitor.collect_system_metrics()

                # Collect health metrics
                health_metrics = monitor.collect_health_metrics()

                # Get summary
                summary = monitor.get_summary()

                metrics_summary.append({
                    'agent': name,
                    'timestamp': datetime.utcnow().isoformat() + 'Z',
                    'system': {
                        'cpu_percent': sys_metrics.cpu_percent,
                        'memory_mb': sys_metrics.memory_mb,
                        'uptime_seconds': sys_metrics.uptime_seconds
                    },
                    'health': {
                        'health_score': health_metrics.health_score,
                        'heartbeat_ok': health_metrics.heartbeat_ok,
                        'consecutive_failures': health_metrics.consecutive_failures
                    },
                    'golden_signals': summary['golden_signals'],
                    'task_stats': summary['task_stats']
                })

            except Exception as e:
                print(f"Error collecting metrics for {name}: {e}")

        return metrics_summary

    def evaluate_all_alerts(self):
        """Evaluate alerts for all monitors"""
        all_alerts = []

        for name, monitor in self.monitors.items():
            try:
                alerts = monitor.evaluate_alerts()
                all_alerts.extend(alerts)
            except Exception as e:
                print(f"Error evaluating alerts for {name}: {e}")

        return all_alerts

    def run_monitoring_loop(self, interval_seconds: int = 60):
        """Run continuous monitoring loop"""
        print("=" * 70)
        print("Monitoring Loop Started")
        print(f"Collection Interval: {interval_seconds}s")
        print("Press Ctrl+C to stop")
        print("=" * 70)
        print()

        try:
            iteration = 0
            while True:
                iteration += 1
                print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Iteration {iteration}")

                # Collect metrics
                metrics = self.collect_all_metrics()

                # Evaluate alerts
                alerts = self.evaluate_all_alerts()

                # Print summary
                print(f"  Metrics collected from {len(metrics)} agents")

                if alerts:
                    print(f"  ⚠ {len(alerts)} alerts triggered:")
                    for alert in alerts[:5]:  # Show first 5
                        print(f"    - [{alert['severity'].upper()}] {alert['agent']}: {alert['message']}")
                else:
                    print(f"  ✓ No alerts")

                # Show quick stats
                for metric in metrics:
                    gs = metric['golden_signals']
                    print(f"  {metric['agent']:<25} "
                          f"P95: {gs['latency_p95_ms']:6.1f}ms  "
                          f"Err: {gs['error_rate']:5.2%}  "
                          f"CPU: {gs['cpu_saturation']:5.1%}")

                time.sleep(interval_seconds)

        except KeyboardInterrupt:
            print("\n\nShutdown requested...")
            self.shutdown()

    def shutdown(self):
        """Shutdown all monitoring"""
        print("\nShutting down monitoring...")

        for server in self.servers:
            try:
                server.shutdown()
            except:
                pass

        print("Monitoring stopped.")

    def get_prometheus_urls(self) -> List[str]:
        """Get all Prometheus endpoint URLs"""
        urls = []
        for agent_config in self.config['agents']:
            if agent_config.get('monitoring_enabled'):
                port = agent_config['prometheus_port']
                urls.append(f"http://localhost:{port}/metrics")
        return urls


def print_dashboard_instructions(orchestrator: MonitoringOrchestrator):
    """Print instructions for accessing metrics"""
    print("\n" + "=" * 70)
    print("Prometheus Endpoints (copy to prometheus.yml):")
    print("=" * 70)
    print()

    print("scrape_configs:")
    for agent_config in orchestrator.config['agents']:
        if agent_config.get('monitoring_enabled'):
            name = agent_config['name']
            port = agent_config['prometheus_port']
            print(f"  - job_name: '{name}'")
            print(f"    static_configs:")
            print(f"      - targets: ['localhost:{port}']")
            print()

    print("=" * 70)
    print("Quick Test Commands:")
    print("=" * 70)
    print()

    for url in orchestrator.get_prometheus_urls()[:3]:  # Show first 3
        print(f"curl {url}")

    print()


def main():
    """Main entry point"""
    print()

    # Parse arguments
    if len(sys.argv) > 1 and sys.argv[1] == "--once":
        run_mode = "once"
    else:
        run_mode = "continuous"

    # Create orchestrator
    orchestrator = MonitoringOrchestrator()

    # Start monitors
    active_agents = orchestrator.start_all_monitors()

    if not active_agents:
        print("No agents to monitor. Exiting.")
        return 1

    # Print dashboard instructions
    print_dashboard_instructions(orchestrator)

    # Run monitoring
    if run_mode == "once":
        print("\nCollecting single metrics snapshot...")
        metrics = orchestrator.collect_all_metrics()
        alerts = orchestrator.evaluate_all_alerts()

        print(f"\nMetrics collected from {len(metrics)} agents")
        print(f"Alerts: {len(alerts)}")

        if alerts:
            print("\nAlerts:")
            for alert in alerts:
                print(f"  [{alert['severity'].upper()}] {alert['agent']}: {alert['message']}")

    else:
        # Continuous monitoring
        interval = orchestrator.config['prometheus'].get('scrape_interval_seconds', 60)
        orchestrator.run_monitoring_loop(interval_seconds=interval)

    return 0


if __name__ == "__main__":
    sys.exit(main())
