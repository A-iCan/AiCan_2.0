#!/usr/bin/env python3
"""
Tu Orchestrator Real-Time Monitoring Dashboard

Provides real-time monitoring and visualization of Tu orchestrator metrics:
- Task throughput and success rates
- Self-healing metrics
- Circuit breaker status
- Latency percentiles
- Agent activity

Author: CC (Claude Code)
Date: 2025-11-16
SOP: v25.1 Compliant
"""

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List
import subprocess


class TuMonitoringDashboard:
    """Real-time monitoring dashboard for Tu orchestrator"""

    def __init__(self, metrics_file: str = ".aican/tu_metrics.json"):
        self.metrics_file = Path(metrics_file)
        self.metrics_history: List[Dict[str, Any]] = []

    def load_current_metrics(self) -> Dict[str, Any]:
        """Load current metrics from orchestrator"""
        if not self.metrics_file.exists():
            return self._get_empty_metrics()

        try:
            with open(self.metrics_file, 'r') as f:
                return json.load(f)
        except Exception:
            return self._get_empty_metrics()

    def _get_empty_metrics(self) -> Dict[str, Any]:
        """Return empty metrics structure"""
        return {
            "metrics": {
                "throughput": {
                    "tasks_received": 0,
                    "tasks_completed": 0,
                    "tasks_failed": 0,
                    "success_rate_percent": 0.0
                },
                "latency": {
                    "p95_ms": 0.0,
                    "sample_count": 0
                },
                "self_healing": {
                    "retry_successes": 0,
                    "retry_failures": 0,
                    "self_healing_rate_percent": 0.0,
                    "circuit_breaker_trips": 0,
                    "compensations_executed": 0
                },
                "agents": {
                    "agents_spawned": 0,
                    "agents_active": 0
                },
                "uptime": {
                    "uptime_seconds": 0.0,
                    "start_time": datetime.now(timezone.utc).isoformat(),
                    "last_updated": datetime.now(timezone.utc).isoformat()
                }
            },
            "circuit_breaker": {
                "state": "closed",
                "failure_count": 0,
                "success_count": 0
            },
            "active_executions": 0,
            "completed_executions": 0
        }

    def render_dashboard(self, metrics: Dict[str, Any]) -> str:
        """Render ASCII dashboard"""
        lines = []

        # Header
        lines.append("=" * 80)
        lines.append("Tu Autonomous Orchestrator - Real-Time Monitoring Dashboard".center(80))
        lines.append("=" * 80)
        lines.append("")

        # System Status
        circuit_state = metrics.get("circuit_breaker", {}).get("state", "unknown")
        circuit_emoji = self._get_circuit_emoji(circuit_state)

        lines.append(f"System Status: {circuit_emoji} Circuit Breaker: {circuit_state.upper()}")
        lines.append(f"Uptime: {metrics['metrics']['uptime']['uptime_seconds']:.0f}s")
        lines.append(f"Last Updated: {metrics['metrics']['uptime']['last_updated']}")
        lines.append("")

        # Throughput Section
        throughput = metrics['metrics']['throughput']
        lines.append("┌─ THROUGHPUT METRICS " + "─" * 56 + "┐")
        lines.append(f"│ Tasks Received:     {throughput['tasks_received']:>6}                                          │")
        lines.append(f"│ Tasks Completed:    {throughput['tasks_completed']:>6}  {self._render_bar(throughput['success_rate_percent'], 30)} │")
        lines.append(f"│ Tasks Failed:       {throughput['tasks_failed']:>6}                                          │")
        lines.append(f"│ Success Rate:       {throughput['success_rate_percent']:>6.1f}%                                         │")
        lines.append("└" + "─" * 78 + "┘")
        lines.append("")

        # Latency Section
        latency = metrics['metrics']['latency']
        lines.append("┌─ LATENCY METRICS " + "─" * 59 + "┐")
        lines.append(f"│ P95 Latency:        {latency['p95_ms']:>7.0f}ms                                        │")
        lines.append(f"│ Sample Count:       {latency['sample_count']:>6}                                          │")
        lines.append("└" + "─" * 78 + "┘")
        lines.append("")

        # Self-Healing Section
        healing = metrics['metrics']['self_healing']
        lines.append("┌─ SELF-HEALING METRICS " + "─" * 53 + "┐")
        lines.append(f"│ Retry Successes:    {healing['retry_successes']:>6}  {self._render_bar(healing['self_healing_rate_percent'], 30)} │")
        lines.append(f"│ Retry Failures:     {healing['retry_failures']:>6}                                          │")
        lines.append(f"│ Self-Healing Rate:  {healing['self_healing_rate_percent']:>6.1f}%                                         │")
        lines.append(f"│ Circuit Trips:      {healing['circuit_breaker_trips']:>6}                                          │")
        lines.append(f"│ Compensations:      {healing['compensations_executed']:>6}                                          │")
        lines.append("└" + "─" * 78 + "┘")
        lines.append("")

        # Agent Section
        agents = metrics['metrics']['agents']
        lines.append("┌─ AGENT METRICS " + "─" * 61 + "┐")
        lines.append(f"│ Agents Spawned:     {agents['agents_spawned']:>6}                                          │")
        lines.append(f"│ Agents Active:      {agents['agents_active']:>6}                                          │")
        lines.append("└" + "─" * 78 + "┘")
        lines.append("")

        # Execution Status
        lines.append("┌─ EXECUTION STATUS " + "─" * 58 + "┐")
        lines.append(f"│ Active Executions:  {metrics['active_executions']:>6}                                          │")
        lines.append(f"│ Completed:          {metrics['completed_executions']:>6}                                          │")
        lines.append("└" + "─" * 78 + "┘")
        lines.append("")

        # Success Criteria Check
        lines.append("┌─ SUCCESS CRITERIA STATUS " + "─" * 50 + "┐")
        criteria_checks = self._check_success_criteria(metrics)
        for check in criteria_checks:
            lines.append(f"│ {check:<76} │")
        lines.append("└" + "─" * 78 + "┘")

        lines.append("")
        lines.append("=" * 80)

        return "\n".join(lines)

    def _get_circuit_emoji(self, state: str) -> str:
        """Get emoji for circuit breaker state"""
        if state == "closed":
            return "✅"
        elif state == "open":
            return "🔴"
        elif state == "half_open":
            return "🟡"
        else:
            return "⚪"

    def _render_bar(self, percentage: float, width: int = 30) -> str:
        """Render a percentage bar"""
        filled = int((percentage / 100.0) * width)
        bar = "█" * filled + "░" * (width - filled)
        return f"[{bar}]"

    def _check_success_criteria(self, metrics: Dict[str, Any]) -> List[str]:
        """Check if success criteria are met"""
        checks = []

        # Criteria 1: ≥5 tasks processed
        tasks_received = metrics['metrics']['throughput']['tasks_received']
        if tasks_received >= 5:
            checks.append(f"✅ Tasks Processed: {tasks_received}/5 (PASS)")
        else:
            checks.append(f"⏳ Tasks Processed: {tasks_received}/5 (pending)")

        # Criteria 2: Self-healing rate ≥ 80%
        healing_rate = metrics['metrics']['self_healing']['self_healing_rate_percent']
        if healing_rate >= 80.0:
            checks.append(f"✅ Self-Healing Rate: {healing_rate:.1f}%/80% (PASS)")
        elif healing_rate > 0:
            checks.append(f"⚠️  Self-Healing Rate: {healing_rate:.1f}%/80% (below target)")
        else:
            checks.append(f"⏳ Self-Healing Rate: N/A (no retries yet)")

        # Criteria 3: Success rate ≥ 60%
        success_rate = metrics['metrics']['throughput']['success_rate_percent']
        if success_rate >= 60.0:
            checks.append(f"✅ Success Rate: {success_rate:.1f}%/60% (PASS)")
        elif success_rate > 0:
            checks.append(f"⚠️  Success Rate: {success_rate:.1f}%/60% (below target)")
        else:
            checks.append(f"⏳ Success Rate: N/A (no tasks completed)")

        # Criteria 4: Circuit breaker operational
        circuit_state = metrics.get("circuit_breaker", {}).get("state", "unknown")
        if circuit_state in ["closed", "half_open"]:
            checks.append(f"✅ Circuit Breaker: {circuit_state.upper()} (operational)")
        else:
            checks.append(f"🔴 Circuit Breaker: {circuit_state.upper()} (check required)")

        return checks

    def run_live_dashboard(self, interval_seconds: int = 5):
        """Run live dashboard with auto-refresh"""
        print("Starting Tu Monitoring Dashboard...")
        print("Press Ctrl+C to stop\n")

        try:
            while True:
                # Clear screen (works on Linux/Mac)
                subprocess.run(['clear'], check=False)

                # Load and render metrics
                metrics = self.load_current_metrics()
                dashboard = self.render_dashboard(metrics)
                print(dashboard)

                # Wait before refresh
                time.sleep(interval_seconds)

        except KeyboardInterrupt:
            print("\n\nDashboard stopped.")


def main():
    """CLI entrypoint"""
    import argparse

    parser = argparse.ArgumentParser(description="Tu Orchestrator Monitoring Dashboard")
    parser.add_argument(
        "--interval",
        type=int,
        default=5,
        help="Refresh interval in seconds (default: 5)"
    )
    parser.add_argument(
        "--metrics-file",
        default=".aican/tu_metrics.json",
        help="Path to metrics file (default: .aican/tu_metrics.json)"
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Render once and exit (no auto-refresh)"
    )

    args = parser.parse_args()

    dashboard = TuMonitoringDashboard(metrics_file=args.metrics_file)

    if args.once:
        metrics = dashboard.load_current_metrics()
        print(dashboard.render_dashboard(metrics))
    else:
        dashboard.run_live_dashboard(interval_seconds=args.interval)


if __name__ == "__main__":
    main()
