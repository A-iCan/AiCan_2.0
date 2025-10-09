#!/usr/bin/env python3
"""
AiCan 30-Hour Agent Monitoring Daemon with Scientific Method
Implements H₀M protocol for learning and zero-regression validation
"""

import asyncio
import json
import psutil
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
import subprocess
import sys

# Add s23g to path
sys.path.insert(0, str(Path(__file__).parent.parent))
from tools.safety.atomic_json import atomic_write_json, atomic_read_json


@dataclass
class AgentMetrics:
    """Metrics snapshot for an agent"""
    timestamp: str
    pid: int
    agent_name: str
    uptime_hours: float
    cpu_percent: float
    memory_mb: float
    iteration_count: int
    success_rate: float
    error_count: int
    throughput_per_min: float
    latency_p95: Optional[float] = None

    def to_dict(self):
        return asdict(self)


@dataclass
class ExperimentGroup:
    """H₀M experiment configuration"""
    experiment_id: str
    hypothesis: str
    control_agents: List[int]  # PIDs
    treatment_agents: List[int]  # PIDs
    start_time: str
    duration_hours: int
    primary_metric: str
    success_threshold: float
    regression_threshold: float


class AgentMonitorDaemon:
    """
    Persistent monitoring daemon for 30+ hour agent observation
    Implements H₀M scientific method with zero-regression protocol
    """

    def __init__(self):
        self.base_path = Path("/Users/nguythe/DevAge/s23g/monitoring")
        self.base_path.mkdir(parents=True, exist_ok=True)

        self.log_file = self.base_path / "agent_performance_30h.jsonl"
        self.dashboard_data = self.base_path / "dashboard_state.json"
        self.experiments_file = self.base_path / "active_experiments.json"

        # Target agents (from user directive)
        self.monitored_agents = {
            "scientist_1": 16270,
            "scientist_2": 68710,
            "scientist_3": 52759,
            "email_1": 68536,
            "email_2": 63438,
            "taa_1": 76661,
            "taa_2": 76707,
            "taa_3": 76721
        }

        self.start_time = datetime.now()
        self.iteration_counts = {}  # Track iterations per agent
        self.baseline_metrics = {}  # H₀ baseline

    def get_process_info(self, pid: int) -> Optional[psutil.Process]:
        """Get process info if it exists"""
        try:
            proc = psutil.Process(pid)
            if proc.is_running():
                return proc
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
        return None

    def collect_agent_metrics(self, agent_name: str, pid: int) -> Optional[AgentMetrics]:
        """Collect comprehensive metrics for an agent"""
        proc = self.get_process_info(pid)
        if not proc:
            return None

        try:
            # Get process metrics
            cpu_percent = proc.cpu_percent(interval=0.1)
            memory_info = proc.memory_info()
            memory_mb = memory_info.rss / (1024 * 1024)

            # Calculate uptime
            create_time = datetime.fromtimestamp(proc.create_time())
            uptime = (datetime.now() - create_time).total_seconds() / 3600

            # Get iteration count from agent registry
            iteration_count = self._get_iteration_count(agent_name, pid)

            # Calculate success rate and throughput
            success_rate = self._calculate_success_rate(agent_name, pid)
            error_count = self._get_error_count(agent_name, pid)
            throughput = iteration_count / (uptime * 60) if uptime > 0 else 0

            return AgentMetrics(
                timestamp=datetime.now().isoformat(),
                pid=pid,
                agent_name=agent_name,
                uptime_hours=uptime,
                cpu_percent=cpu_percent,
                memory_mb=memory_mb,
                iteration_count=iteration_count,
                success_rate=success_rate,
                error_count=error_count,
                throughput_per_min=throughput,
                latency_p95=self._estimate_latency_p95(agent_name, pid)
            )
        except Exception as e:
            print(f"Error collecting metrics for {agent_name} (PID {pid}): {e}")
            return None

    def _get_iteration_count(self, agent_name: str, pid: int) -> int:
        """Get iteration count from agent registry"""
        registry_path = Path("/Users/nguythe/DevAge/bus/agent_registry.jsonl")
        if not registry_path.exists():
            return 0

        # Count events for this agent
        count = 0
        try:
            with open(registry_path, 'r') as f:
                for line in f:
                    try:
                        event = json.loads(line)
                        if event.get("pid") == pid or agent_name in event.get("agent", ""):
                            count += 1
                    except json.JSONDecodeError:
                        continue
        except Exception:
            pass

        return count

    def _calculate_success_rate(self, agent_name: str, pid: int) -> float:
        """Calculate success rate from agent logs"""
        # Check outcome locks for success/failure
        outcome_path = Path("/Users/nguythe/DevAge/s23g/outcomes")
        if not outcome_path.exists():
            return 0.0

        total = 0
        successes = 0

        for outcome_file in outcome_path.glob(f"*{agent_name}*.json"):
            try:
                data = atomic_read_json(str(outcome_file))
                total += 1
                if data.get("decision") == "SHIP" or data.get("status") == "success":
                    successes += 1
            except Exception:
                continue

        return (successes / total * 100) if total > 0 else 0.0

    def _get_error_count(self, agent_name: str, pid: int) -> int:
        """Count errors from logs"""
        # Check for error events in registry
        registry_path = Path("/Users/nguythe/DevAge/bus/agent_registry.jsonl")
        if not registry_path.exists():
            return 0

        error_count = 0
        try:
            with open(registry_path, 'r') as f:
                for line in f:
                    try:
                        event = json.loads(line)
                        if event.get("pid") == pid and "error" in event.get("event", "").lower():
                            error_count += 1
                    except json.JSONDecodeError:
                        continue
        except Exception:
            pass

        return error_count

    def _estimate_latency_p95(self, agent_name: str, pid: int) -> Optional[float]:
        """Estimate P95 latency from recent operations"""
        # Parse outcome locks for latency data
        outcome_path = Path("/Users/nguythe/DevAge/s23g/outcomes")
        latencies = []

        for outcome_file in outcome_path.glob(f"*{agent_name}*.json"):
            try:
                data = atomic_read_json(str(outcome_file))
                if "latency_p95" in data:
                    latencies.append(data["latency_p95"])
            except Exception:
                continue

        if latencies:
            latencies.sort()
            p95_idx = int(len(latencies) * 0.95)
            return latencies[p95_idx] if p95_idx < len(latencies) else latencies[-1]

        return None

    def log_metrics(self, metrics: AgentMetrics):
        """Append metrics to JSONL log"""
        with open(self.log_file, 'a') as f:
            f.write(json.dumps(metrics.to_dict()) + '\n')

    def update_dashboard_state(self, all_metrics: List[AgentMetrics]):
        """Update dashboard state file for real-time display"""
        dashboard_state = {
            "last_update": datetime.now().isoformat(),
            "monitoring_duration_hours": (datetime.now() - self.start_time).total_seconds() / 3600,
            "total_agents": len(all_metrics),
            "active_agents": sum(1 for m in all_metrics if m.uptime_hours > 0),
            "agents": [m.to_dict() for m in all_metrics],
            "summary": {
                "avg_uptime_hours": sum(m.uptime_hours for m in all_metrics) / len(all_metrics) if all_metrics else 0,
                "avg_cpu_percent": sum(m.cpu_percent for m in all_metrics) / len(all_metrics) if all_metrics else 0,
                "avg_memory_mb": sum(m.memory_mb for m in all_metrics) / len(all_metrics) if all_metrics else 0,
                "total_iterations": sum(m.iteration_count for m in all_metrics),
                "avg_success_rate": sum(m.success_rate for m in all_metrics) / len(all_metrics) if all_metrics else 0,
                "total_errors": sum(m.error_count for m in all_metrics)
            }
        }

        atomic_write_json(str(self.dashboard_data), dashboard_state)

    def check_regressions(self, metrics: AgentMetrics) -> Dict[str, bool]:
        """H₀M zero-regression protocol validation"""
        regressions = {}

        # Get baseline if exists
        if metrics.agent_name not in self.baseline_metrics:
            self.baseline_metrics[metrics.agent_name] = metrics
            return {"baseline_established": True}

        baseline = self.baseline_metrics[metrics.agent_name]

        # Check Golden Signals
        regressions["latency_regression"] = (
            metrics.latency_p95 and baseline.latency_p95 and
            metrics.latency_p95 > baseline.latency_p95 * 1.2  # 20% regression threshold
        )

        regressions["success_rate_regression"] = (
            metrics.success_rate < baseline.success_rate * 0.95  # 5% drop threshold
        )

        regressions["error_rate_regression"] = (
            metrics.error_count > baseline.error_count * 1.5  # 50% increase threshold
        )

        regressions["memory_leak"] = (
            metrics.memory_mb > baseline.memory_mb * 2.0  # 2x memory growth
        )

        return regressions

    def create_experiment(self,
                         hypothesis: str,
                         control_pids: List[int],
                         treatment_pids: List[int],
                         primary_metric: str,
                         success_threshold: float,
                         duration_hours: int = 24) -> ExperimentGroup:
        """Create H₀M experiment for A/B testing"""

        experiment = ExperimentGroup(
            experiment_id=f"EXP_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            hypothesis=hypothesis,
            control_agents=control_pids,
            treatment_agents=treatment_pids,
            start_time=datetime.now().isoformat(),
            duration_hours=duration_hours,
            primary_metric=primary_metric,
            success_threshold=success_threshold,
            regression_threshold=0.05  # 5% regression tolerance
        )

        # Save experiment
        experiments = []
        if self.experiments_file.exists():
            experiments = atomic_read_json(str(self.experiments_file))

        experiments.append(asdict(experiment))
        atomic_write_json(str(self.experiments_file), experiments)

        print(f"✅ Created experiment: {experiment.experiment_id}")
        print(f"   Hypothesis: {hypothesis}")
        print(f"   Control: {control_pids}")
        print(f"   Treatment: {treatment_pids}")

        return experiment

    async def monitor_loop(self, interval_seconds: int = 300):
        """Main monitoring loop - runs every 5 minutes"""

        print(f"🚀 Starting 30-hour agent monitoring daemon")
        print(f"   Log file: {self.log_file}")
        print(f"   Dashboard: {self.dashboard_data}")
        print(f"   Monitoring {len(self.monitored_agents)} agents")
        print(f"   Interval: {interval_seconds}s (5 minutes)")
        print()

        iteration = 0

        while True:
            iteration += 1
            print(f"\n📊 Monitoring iteration {iteration} - {datetime.now().isoformat()}")

            all_metrics = []

            for agent_name, pid in self.monitored_agents.items():
                metrics = self.collect_agent_metrics(agent_name, pid)

                if metrics:
                    # Log to JSONL
                    self.log_metrics(metrics)
                    all_metrics.append(metrics)

                    # Check for regressions
                    regressions = self.check_regressions(metrics)

                    print(f"   {agent_name} (PID {pid}):")
                    print(f"      Uptime: {metrics.uptime_hours:.2f}h")
                    print(f"      CPU: {metrics.cpu_percent:.1f}%")
                    print(f"      Memory: {metrics.memory_mb:.1f} MB")
                    print(f"      Iterations: {metrics.iteration_count}")
                    print(f"      Success Rate: {metrics.success_rate:.1f}%")
                    print(f"      Errors: {metrics.error_count}")
                    print(f"      Throughput: {metrics.throughput_per_min:.2f}/min")

                    if any(regressions.values()):
                        print(f"      ⚠️  REGRESSIONS DETECTED: {regressions}")
                else:
                    print(f"   {agent_name} (PID {pid}): ❌ NOT RUNNING")

            # Update dashboard
            if all_metrics:
                self.update_dashboard_state(all_metrics)
                print(f"\n✅ Dashboard updated: {len(all_metrics)} agents monitored")

            # Sleep until next iteration
            await asyncio.sleep(interval_seconds)

    async def run_30_hour_monitoring(self):
        """Run monitoring for exactly 30 hours"""
        end_time = datetime.now() + timedelta(hours=30)

        print(f"🎯 30-Hour Monitoring Mission")
        print(f"   Start: {datetime.now().isoformat()}")
        print(f"   End: {end_time.isoformat()}")
        print(f"   Duration: 30 hours")
        print()

        # Create default experiment: monitoring baseline vs performance
        self.create_experiment(
            hypothesis="Agent performance remains stable over 30 hours with zero regression",
            control_pids=[16270, 68710],  # First 2 scientist agents as control
            treatment_pids=[52759, 68536, 63438],  # Rest as treatment
            primary_metric="success_rate",
            success_threshold=95.0,
            duration_hours=30
        )

        try:
            await self.monitor_loop(interval_seconds=300)  # 5 minutes
        except KeyboardInterrupt:
            print("\n\n🛑 Monitoring stopped by user")
            print(f"   Monitored for: {(datetime.now() - self.start_time).total_seconds() / 3600:.2f} hours")
            print(f"   Log file: {self.log_file}")


async def main():
    """Entry point"""
    daemon = AgentMonitorDaemon()
    await daemon.run_30_hour_monitoring()


if __name__ == "__main__":
    asyncio.run(main())
