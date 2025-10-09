#!/usr/bin/env python3
"""
P2 Dashboard - Terminal-based monitoring dashboard

Displays real-time metrics from all AiCan agents in a clean terminal UI
"""

import json
import time
import sys
import requests
from pathlib import Path
from datetime import datetime
from typing import Dict, List
import subprocess

CONFIG_FILE = Path(__file__).parent / "p2_dashboard_config.json"


class P2Dashboard:
    """Terminal-based monitoring dashboard"""

    def __init__(self):
        with open(CONFIG_FILE) as f:
            self.config = json.load(f)

        self.prometheus_endpoints = []
        for scrape_config in self.config['prometheus_config']['scrape_configs']:
            for target in scrape_config['static_configs'][0]['targets']:
                self.prometheus_endpoints.append({
                    'job': scrape_config['job_name'],
                    'url': f"http://{target}/metrics"
                })

    def fetch_metrics(self) -> Dict[str, Dict[str, float]]:
        """Fetch metrics from all Prometheus endpoints"""
        all_metrics = {}

        for endpoint in self.prometheus_endpoints:
            agent_name = endpoint['job']
            url = endpoint['url']

            try:
                response = requests.get(url, timeout=2)
                if response.status_code == 200:
                    all_metrics[agent_name] = self.parse_prometheus_metrics(response.text)
                else:
                    all_metrics[agent_name] = {'status': 'error'}
            except Exception as e:
                all_metrics[agent_name] = {'status': 'offline', 'error': str(e)}

        return all_metrics

    def parse_prometheus_metrics(self, text: str) -> Dict[str, float]:
        """Parse Prometheus text format"""
        metrics = {}

        for line in text.split('\n'):
            line = line.strip()

            # Skip comments and empty lines
            if not line or line.startswith('#'):
                continue

            # Parse metric line: metric_name{labels} value
            try:
                # Simple parsing (assumes no labels for now)
                if ' ' in line:
                    parts = line.split()
                    metric_name = parts[0].split('{')[0]  # Remove labels
                    value = float(parts[-1])
                    metrics[metric_name] = value
            except:
                continue

        return metrics

    def render_dashboard(self, metrics: Dict[str, Dict[str, float]]):
        """Render dashboard in terminal"""
        # Clear screen
        print("\033[2J\033[H", end='')

        # Header
        print("=" * 80)
        print(f"  AiCan Agent Monitoring Dashboard - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 80)
        print()

        # Golden Signals Overview
        print("GOLDEN SIGNALS")
        print("-" * 80)
        print(f"{'Agent':<25} {'Latency P95':<15} {'Error Rate':<15} {'Throughput':<15} {'CPU':<10}")
        print("-" * 80)

        for agent_name, agent_metrics in sorted(metrics.items()):
            if agent_metrics.get('status') == 'offline':
                print(f"{agent_name:<25} {'OFFLINE':<15} {'-':<15} {'-':<15} {'-':<10}")
                continue

            latency = agent_metrics.get('aican_latency_p95_ms', 0)
            error_rate = agent_metrics.get('aican_error_rate', 0)
            throughput = agent_metrics.get('aican_throughput_tps', 0)
            cpu = agent_metrics.get('aican_cpu_saturation', 0)

            # Color coding
            latency_str = self.format_with_threshold(latency, 1000, 2000, "ms")
            error_str = self.format_with_threshold(error_rate * 100, 1, 5, "%")
            cpu_str = self.format_with_threshold(cpu * 100, 80, 90, "%")

            print(f"{agent_name:<25} {latency_str:<15} {error_str:<15} {throughput:>5.2f} t/s      {cpu_str:<10}")

        print()

        # Task Statistics
        print("TASK STATISTICS")
        print("-" * 80)

        total_tasks = sum(m.get('aican_total_tasks', 0) for m in metrics.values() if 'aican_total_tasks' in m)
        successful = sum(m.get('aican_successful_tasks', 0) for m in metrics.values() if 'aican_successful_tasks' in m)
        failed = sum(m.get('aican_failed_tasks', 0) for m in metrics.values() if 'aican_failed_tasks' in m)
        success_rate = (successful / total_tasks * 100) if total_tasks > 0 else 0

        print(f"Total Tasks:      {total_tasks:>10,.0f}")
        print(f"Successful:       {successful:>10,.0f}")
        print(f"Failed:           {failed:>10,.0f}")
        print(f"Success Rate:     {success_rate:>10.1f}%")

        print()

        # Agent Health
        print("AGENT HEALTH")
        print("-" * 80)
        print(f"{'Agent':<25} {'Uptime':<15} {'Health':<10} {'Heartbeat':<10}")
        print("-" * 80)

        for agent_name, agent_metrics in sorted(metrics.items()):
            if agent_metrics.get('status') == 'offline':
                print(f"{agent_name:<25} {'-':<15} {'OFFLINE':<10} {'✗':<10}")
                continue

            uptime = agent_metrics.get('aican_uptime_seconds', 0)
            health = agent_metrics.get('aican_health_score', 0)
            heartbeat = agent_metrics.get('aican_heartbeat_ok', 0)

            uptime_str = self.format_uptime(uptime)
            health_str = self.format_health(health)
            heartbeat_str = '✓' if heartbeat == 1 else '✗'

            print(f"{agent_name:<25} {uptime_str:<15} {health_str:<10} {heartbeat_str:<10}")

        print()
        print("-" * 80)
        print("Press Ctrl+C to exit | Refresh: 5s")

    def format_with_threshold(self, value: float, warning: float, critical: float, unit: str) -> str:
        """Format value with color based on thresholds"""
        formatted = f"{value:>6.1f}{unit}"

        if value >= critical:
            return f"\033[91m{formatted}\033[0m"  # Red
        elif value >= warning:
            return f"\033[93m{formatted}\033[0m"  # Yellow
        else:
            return f"\033[92m{formatted}\033[0m"  # Green

    def format_uptime(self, seconds: float) -> str:
        """Format uptime in human-readable form"""
        if seconds < 60:
            return f"{seconds:.0f}s"
        elif seconds < 3600:
            return f"{seconds/60:.0f}m"
        elif seconds < 86400:
            return f"{seconds/3600:.1f}h"
        else:
            return f"{seconds/86400:.1f}d"

    def format_health(self, score: float) -> str:
        """Format health score with color"""
        if score >= 0.8:
            return f"\033[92m{score:.2f}\033[0m"  # Green
        elif score >= 0.6:
            return f"\033[93m{score:.2f}\033[0m"  # Yellow
        else:
            return f"\033[91m{score:.2f}\033[0m"  # Red

    def run(self, interval_seconds: int = 5):
        """Run dashboard loop"""
        try:
            while True:
                metrics = self.fetch_metrics()
                self.render_dashboard(metrics)
                time.sleep(interval_seconds)
        except KeyboardInterrupt:
            print("\n\nDashboard stopped.")


def main():
    """Main entry point"""
    # Check if monitoring is running
    try:
        response = requests.get("http://localhost:9101/metrics", timeout=1)
        if response.status_code != 200:
            print("Warning: Monitoring endpoints may not be running")
            print("Start monitoring with: python3 start_monitoring.py")
            print()
    except:
        print("Error: Cannot connect to monitoring endpoints")
        print("Start monitoring with: python3 start_monitoring.py")
        return 1

    # Run dashboard
    dashboard = P2Dashboard()
    dashboard.run()

    return 0


if __name__ == "__main__":
    sys.exit(main())
