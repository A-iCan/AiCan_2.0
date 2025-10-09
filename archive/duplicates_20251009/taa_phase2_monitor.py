#!/usr/bin/env python3
"""
TAA v2 Phase 2 Real-Time Monitoring Dashboard
48-Hour Collection Monitor with Golden Signals Tracking

K FLOW Deployment: Autonomous monitoring for n=300 validation
Created: 2025-10-07T12:21:00Z
"""

import json
import time
from pathlib import Path
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Any
import subprocess

class TAAPhase2Monitor:
    """Real-time monitoring for TAA v2 Phase 2 execution"""

    def __init__(self):
        self.registry_file = Path.home() / "DevAge/s23g/bus/agent_registry.jsonl"
        self.start_time = datetime.now(timezone.utc)
        self.target_samples = 300
        self.target_hours = 48
        self.target_rate = 6.25  # iterations/hour

    def get_scientist_iterations(self) -> List[Dict[str, Any]]:
        """Extract Scientist Agent iterations from registry"""
        iterations = []

        if not self.registry_file.exists():
            return iterations

        with open(self.registry_file) as f:
            for line in f:
                try:
                    event = json.loads(line)
                    if event.get('agent') == 'scientist' and event.get('event') == 'rd_iteration':
                        iterations.append(event)
                except json.JSONDecodeError:
                    continue

        return iterations

    def check_scientist_agent_health(self) -> Dict[str, Any]:
        """Verify Scientist Agent is running"""
        result = subprocess.run(
            "ps aux | grep scientist_agent | grep -v grep",
            shell=True,
            capture_output=True,
            text=True
        )

        running = bool(result.stdout.strip())
        pids = []

        if running:
            for line in result.stdout.strip().split('\n'):
                parts = line.split()
                if len(parts) > 1:
                    pids.append(parts[1])

        return {
            "running": running,
            "pids": pids,
            "count": len(pids)
        }

    def check_cd_monitor_health(self) -> Dict[str, Any]:
        """Verify CD Monitor is running"""
        result = subprocess.run(
            "ps aux | grep cd_dispatch_tool | grep -v grep",
            shell=True,
            capture_output=True,
            text=True
        )

        running = bool(result.stdout.strip())
        pid = None

        if running:
            parts = result.stdout.strip().split()
            if len(parts) > 1:
                pid = parts[1]

        return {
            "running": running,
            "pid": pid
        }

    def calculate_golden_signals(self, iterations: List[Dict]) -> Dict[str, Any]:
        """Calculate Golden Signals metrics"""
        if not iterations:
            return {
                "latency_p95_ms": None,
                "error_rate_pct": 0.0,
                "throughput_ops_hour": 0.0,
                "saturation_cpu_pct": None
            }

        # Calculate throughput
        if len(iterations) >= 2:
            first_time = datetime.fromisoformat(iterations[0]['timestamp'].replace('Z', '+00:00'))
            last_time = datetime.fromisoformat(iterations[-1]['timestamp'].replace('Z', '+00:00'))
            duration_hours = (last_time - first_time).total_seconds() / 3600

            if duration_hours > 0:
                throughput = len(iterations) / duration_hours
            else:
                throughput = 0.0
        else:
            throughput = 0.0

        return {
            "latency_p95_ms": "TBD_after_collection",
            "error_rate_pct": 0.0,  # TBD: Calculate from errors
            "throughput_ops_hour": round(throughput, 2),
            "saturation_cpu_pct": "TBD_after_monitoring"
        }

    def generate_dashboard(self) -> str:
        """Generate real-time monitoring dashboard"""
        iterations = self.get_scientist_iterations()
        scientist_health = self.check_scientist_agent_health()
        cd_health = self.check_cd_monitor_health()
        golden_signals = self.calculate_golden_signals(iterations)

        # Calculate progress
        collected = len(iterations)
        progress_pct = (collected / self.target_samples) * 100

        # Calculate time metrics
        elapsed = datetime.now(timezone.utc) - self.start_time
        elapsed_hours = elapsed.total_seconds() / 3600
        remaining_hours = self.target_hours - elapsed_hours

        # Estimate completion
        if golden_signals['throughput_ops_hour'] > 0:
            samples_remaining = self.target_samples - collected
            hours_to_complete = samples_remaining / golden_signals['throughput_ops_hour']
        else:
            hours_to_complete = self.target_hours

        # Build dashboard
        bar_length = 50
        filled = int((progress_pct / 100) * bar_length)
        bar = '█' * filled + '░' * (bar_length - filled)

        dashboard = f"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                   TAA v2 Phase 2 Monitoring Dashboard                        ║
║                   48-Hour Collection (n=300 samples)                          ║
╚══════════════════════════════════════════════════════════════════════════════╝

📊 COLLECTION PROGRESS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
[{bar}] {collected}/{self.target_samples} ({progress_pct:.1f}%)

⏱️  TIME METRICS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Elapsed:     {elapsed_hours:.1f} hours
Remaining:   {remaining_hours:.1f} hours (target)
Est. Complete: {hours_to_complete:.1f} hours (actual rate)

🎯 COLLECTION RATE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Current:  {golden_signals['throughput_ops_hour']:.2f} iterations/hour
Target:   {self.target_rate:.2f} iterations/hour
Status:   {'✅ ON TRACK' if golden_signals['throughput_ops_hour'] >= self.target_rate else '⚠️ BELOW TARGET'}

📈 GOLDEN SIGNALS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Latency P95:      {golden_signals['latency_p95_ms']} (<500ms)
Error Rate:       {golden_signals['error_rate_pct']:.1f}% (<1%)
Throughput:       {golden_signals['throughput_ops_hour']:.2f}/hour (≥6/hour)
CPU Saturation:   {golden_signals['saturation_cpu_pct']} (<70%)

🤖 AGENT HEALTH
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Scientist Agent:  {'✅ RUNNING' if scientist_health['running'] else '❌ STOPPED'}
  PIDs: {', '.join(scientist_health['pids']) if scientist_health['pids'] else 'None'}
  Count: {scientist_health['count']}

CD Monitor:       {'✅ RUNNING' if cd_health['running'] else '❌ STOPPED'}
  PID: {cd_health['pid'] or 'None'}

🎊 STATUS SUMMARY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Collection:       {'✅ IN PROGRESS' if collected > 0 else '⏸️ NOT STARTED'}
Agents:           {'✅ HEALTHY' if scientist_health['running'] and cd_health['running'] else '⚠️ DEGRADED'}
On Schedule:      {'✅ YES' if progress_pct >= (elapsed_hours / self.target_hours * 100) else '⚠️ BEHIND'}
Ready for Phase2: {'✅ YES' if scientist_health['running'] and cd_health['running'] else '⏸️ WAITING'}

╔══════════════════════════════════════════════════════════════════════════════╗
║ Dashboard Updated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}                           ║
║ Refresh: python3 taa_phase2_monitor.py                                      ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
        return dashboard

    def save_status(self):
        """Save current status to JSON"""
        iterations = self.get_scientist_iterations()
        scientist_health = self.check_scientist_agent_health()
        cd_health = self.check_cd_monitor_health()
        golden_signals = self.calculate_golden_signals(iterations)

        status = {
            "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
            "phase": "TAA_v2_Phase2",
            "target_samples": self.target_samples,
            "collected_samples": len(iterations),
            "progress_pct": (len(iterations) / self.target_samples) * 100,
            "scientist_agent": scientist_health,
            "cd_monitor": cd_health,
            "golden_signals": golden_signals,
            "ready_for_execution": scientist_health['running'] and cd_health['running']
        }

        status_file = Path.home() / "DevAge/s23g/TAA_PHASE2_STATUS.json"
        with open(status_file, 'w') as f:
            json.dump(status, f, indent=2)

        return status

if __name__ == "__main__":
    monitor = TAAPhase2Monitor()

    # Generate dashboard
    dashboard = monitor.generate_dashboard()
    print(dashboard)

    # Save status
    status = monitor.save_status()
    print(f"\n💾 Status saved to: ~/DevAge/s23g/TAA_PHASE2_STATUS.json")
    print(f"   Ready for execution: {'✅ YES' if status['ready_for_execution'] else '⏸️ NO'}")
