#!/usr/bin/env python3
"""
Trinity Deployment Monitor
Comprehensive monitoring during Multi-CC architecture deployment

Protocol: NNP + FAIL FAST + Google SRE Golden Signals
User Mandate: "make sure to increase monitoring when deploying new system!"
"""

import json
import subprocess
import time
import psutil
from pathlib import Path
from datetime import datetime, timezone
from collections import deque

class TrinityDeploymentMonitor:
    """
    Real-time monitoring during Trinity deployment
    Captures: latency, errors, resource usage, coordination health
    """

    def __init__(self):
        self.dev_root = Path.home() / "DevAge"
        self.coord_dir = self.dev_root / "s23g/coordination"
        self.outcomes_dir = self.dev_root / "s23g/outcomes"
        self.monitoring_dir = self.dev_root / "s23g/monitoring"
        self.monitoring_dir.mkdir(parents=True, exist_ok=True)

        # Baseline metrics (captured before deployment)
        self.baseline = None

        # Real-time metrics buffer (last 60 samples)
        self.latency_buffer = deque(maxlen=60)
        self.error_buffer = deque(maxlen=60)
        self.cpu_buffer = deque(maxlen=60)
        self.coordination_buffer = deque(maxlen=60)

    def capture_baseline(self):
        """Capture system state BEFORE Trinity deployment"""
        print("📊 Capturing pre-deployment baseline...")

        baseline = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "phase": "PRE_DEPLOYMENT",
            "system": self._get_system_metrics(),
            "coordination": self._get_coordination_metrics(),
            "agents": self._get_agent_metrics(),
            "disk": self._get_disk_metrics()
        }

        # Save baseline
        baseline_file = self.outcomes_dir / f"TRINITY_BASELINE_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.json"
        with open(baseline_file, 'w') as f:
            json.dump(baseline, f, indent=2)

        self.baseline = baseline
        print(f"✅ Baseline captured: {baseline_file.name}")
        return baseline

    def monitor_deployment(self, duration_seconds=300):
        """
        Monitor Trinity deployment in real-time
        Duration: 5 minutes default (300s)
        Samples every 5 seconds
        """
        print(f"🔍 Starting deployment monitoring ({duration_seconds}s)...")

        start_time = time.time()
        samples = []

        while (time.time() - start_time) < duration_seconds:
            sample = self._collect_sample()
            samples.append(sample)

            # Real-time analysis
            self._analyze_sample(sample)

            # Check for critical issues
            if self._check_critical_issues(sample):
                print("🚨 CRITICAL ISSUE DETECTED - Recommending rollback")
                self._trigger_rollback_alert()
                break

            time.sleep(5)  # 5-second sampling interval

        # Generate deployment report
        report = self._generate_deployment_report(samples)
        return report

    def _collect_sample(self):
        """Collect single monitoring sample"""
        sample = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "system": self._get_system_metrics(),
            "coordination": self._get_coordination_metrics(),
            "tmux": self._get_tmux_metrics(),
            "processes": self._get_process_metrics()
        }

        # Update buffers
        self.latency_buffer.append(sample["tmux"].get("latency_ms", 0))
        self.cpu_buffer.append(sample["system"]["cpu_percent"])

        return sample

    def _get_system_metrics(self):
        """System-level metrics"""
        return {
            "cpu_percent": psutil.cpu_percent(interval=1),
            "memory_percent": psutil.virtual_memory().percent,
            "load_avg": psutil.getloadavg()
        }

    def _get_coordination_metrics(self):
        """Coordination file metrics"""
        try:
            cc_to_cd = list(self.coord_dir.glob("CC_TO_CD*.json"))
            cd_to_cc = list(self.coord_dir.glob("CD_TO_CC*.json"))

            # Check for recent coordination activity
            recent_threshold = time.time() - 60  # Last 60 seconds
            recent_cc_to_cd = sum(1 for f in cc_to_cd if f.stat().st_mtime > recent_threshold)
            recent_cd_to_cc = sum(1 for f in cd_to_cc if f.stat().st_mtime > recent_threshold)

            return {
                "total_cc_to_cd": len(cc_to_cd),
                "total_cd_to_cc": len(cd_to_cc),
                "recent_cc_to_cd": recent_cc_to_cd,
                "recent_cd_to_cc": recent_cd_to_cc,
                "coordination_active": recent_cc_to_cd > 0 or recent_cd_to_cc > 0
            }
        except Exception as e:
            return {"error": str(e)}

    def _get_tmux_metrics(self):
        """tmux session health metrics"""
        try:
            # Check if Trinity session exists
            result = subprocess.run(
                ["tmux", "-S", str(Path.home() / ".tmux/aican_trinity.sock"), "list-sessions"],
                capture_output=True,
                text=True,
                timeout=2
            )

            session_exists = "AICAN_TRINITY" in result.stdout

            # Measure latency if session exists
            latency_ms = None
            if session_exists:
                start = time.perf_counter()
                subprocess.run(
                    ["tmux", "-S", str(Path.home() / ".tmux/aican_trinity.sock"), "list-panes"],
                    capture_output=True,
                    timeout=2
                )
                latency_ms = (time.perf_counter() - start) * 1000

            return {
                "session_exists": session_exists,
                "latency_ms": latency_ms,
                "status": "OPERATIONAL" if session_exists and latency_ms and latency_ms < 2000 else "DEGRADED"
            }
        except Exception as e:
            return {"error": str(e), "status": "ERROR"}

    def _get_agent_metrics(self):
        """Monitoring agent health"""
        try:
            result = subprocess.run(
                ["ps", "aux"],
                capture_output=True,
                text=True,
                timeout=5
            )

            agents = {
                "agent_monitor_30h": "agent_monitor_30h.py" in result.stdout,
                "system_health": "system_health.sh" in result.stdout,
                "dashboard_server": "dashboard_server.py" in result.stdout
            }

            return {
                "agents": agents,
                "running": sum(agents.values()),
                "total": len(agents),
                "status": "HEALTHY" if sum(agents.values()) == len(agents) else "DEGRADED"
            }
        except Exception as e:
            return {"error": str(e)}

    def _get_disk_metrics(self):
        """Disk usage metrics"""
        import shutil
        usage = shutil.disk_usage("/System/Volumes/Data")
        return {
            "usage_pct": int(100 * usage.used / usage.total),
            "free_gb": round(usage.free / (1024**3), 2),
            "status": "CRITICAL" if usage.used / usage.total > 0.98 else "WARNING" if usage.used / usage.total > 0.95 else "OK"
        }

    def _get_process_metrics(self):
        """P1/P2/P3 process metrics"""
        try:
            result = subprocess.run(
                ["ps", "aux"],
                capture_output=True,
                text=True,
                timeout=5
            )

            processes = {
                "p1_ccli": "p1_wrapper.sh" in result.stdout or "ccli" in result.stdout,
                "p2_bash": "p2_wrapper.sh" in result.stdout,
                "p3_monitor": "p3_wrapper.sh" in result.stdout
            }

            return {
                "processes": processes,
                "running": sum(processes.values()),
                "total": len(processes),
                "status": "OPERATIONAL" if sum(processes.values()) >= 2 else "DEGRADED"
            }
        except Exception as e:
            return {"error": str(e)}

    def _analyze_sample(self, sample):
        """Real-time analysis of sample"""
        # Calculate rolling averages
        if len(self.latency_buffer) >= 10:
            avg_latency = sum(self.latency_buffer) / len(self.latency_buffer)
            p95_latency = sorted(self.latency_buffer)[int(0.95 * len(self.latency_buffer))]

            if p95_latency > 2000:
                print(f"⚠️ p95 latency degraded: {p95_latency:.0f}ms (threshold: 2000ms)")

        # Check CPU saturation
        if len(self.cpu_buffer) >= 10:
            avg_cpu = sum(self.cpu_buffer) / len(self.cpu_buffer)
            if avg_cpu > 80:
                print(f"⚠️ CPU saturation: {avg_cpu:.1f}% (threshold: 80%)")

    def _check_critical_issues(self, sample):
        """
        Check for critical issues requiring immediate attention
        Returns True if rollback recommended
        """
        critical = False

        # Critical: tmux session failed
        if sample["tmux"].get("status") == "ERROR":
            print("🚨 CRITICAL: tmux session error")
            critical = True

        # Critical: All agents down
        if sample.get("processes", {}).get("running", 0) == 0:
            print("🚨 CRITICAL: All processes down")
            critical = True

        # Critical: Disk full
        if sample.get("system", {}).get("disk", {}).get("status") == "CRITICAL":
            print("🚨 CRITICAL: Disk full")
            critical = True

        return critical

    def _trigger_rollback_alert(self):
        """Create rollback alert coordination file"""
        alert = {
            "schema": "v2",
            "type": "CRITICAL_ALERT",
            "action": "ROLLBACK_RECOMMENDED",
            "priority": "P0_CRITICAL",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "from": "TRINITY_DEPLOYMENT_MONITOR",
            "to": "CD_EXECUTIVE",
            "payload": {
                "alert": "Critical issue detected during Trinity deployment",
                "recommendation": "Execute rollback procedure",
                "rollback_script": "~/DevAge/s23g/tools/trinity_rollback.sh"
            }
        }

        alert_file = self.coord_dir / f"MONITOR_ALERT_ROLLBACK_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')}.json"
        with open(alert_file, 'w') as f:
            json.dump(alert, f, indent=2)

        print(f"🚨 Rollback alert created: {alert_file.name}")

    def _generate_deployment_report(self, samples):
        """Generate comprehensive deployment report"""
        if not samples:
            return {"error": "No samples collected"}

        # Calculate aggregates
        latencies = [s["tmux"].get("latency_ms", 0) for s in samples if s["tmux"].get("latency_ms")]
        cpu_usage = [s["system"]["cpu_percent"] for s in samples]

        report = {
            "experiment_id": f"TRINITY_DEPLOYMENT_MONITOR_{int(time.time())}",
            "protocol": "NNP + FAIL FAST + Google SRE",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "duration_seconds": len(samples) * 5,
            "samples_collected": len(samples),
            "golden_signals": {
                "latency": {
                    "avg_ms": sum(latencies) / len(latencies) if latencies else None,
                    "p95_ms": sorted(latencies)[int(0.95 * len(latencies))] if latencies else None,
                    "p99_ms": sorted(latencies)[int(0.99 * len(latencies))] if latencies else None,
                    "threshold_ms": 2000,
                    "status": "PASS" if latencies and sorted(latencies)[int(0.95 * len(latencies))] < 2000 else "FAIL"
                },
                "traffic": {
                    "avg_coordination_activity": sum(s["coordination"].get("recent_cc_to_cd", 0) for s in samples) / len(samples)
                },
                "errors": {
                    "tmux_errors": sum(1 for s in samples if s["tmux"].get("status") == "ERROR"),
                    "process_failures": sum(1 for s in samples if s.get("processes", {}).get("running", 0) == 0)
                },
                "saturation": {
                    "avg_cpu_percent": sum(cpu_usage) / len(cpu_usage),
                    "max_cpu_percent": max(cpu_usage),
                    "threshold_percent": 80,
                    "status": "PASS" if sum(cpu_usage) / len(cpu_usage) < 80 else "WARNING"
                }
            },
            "comparison_to_baseline": self._compare_to_baseline(samples) if self.baseline else None,
            "decision": self._make_deployment_decision(samples),
            "samples": samples  # Full sample data for analysis
        }

        # Save report
        report_file = self.outcomes_dir / f"TRINITY_DEPLOYMENT_REPORT_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)

        print(f"📊 Deployment report: {report_file.name}")
        return report

    def _compare_to_baseline(self, samples):
        """Compare deployment metrics to pre-deployment baseline"""
        if not self.baseline or not samples:
            return None

        avg_sample = {
            "cpu_percent": sum(s["system"]["cpu_percent"] for s in samples) / len(samples),
            "coordination_active": sum(1 for s in samples if s["coordination"].get("coordination_active")) / len(samples)
        }

        return {
            "cpu_change_percent": avg_sample["cpu_percent"] - self.baseline["system"]["cpu_percent"],
            "coordination_activity_ratio": avg_sample["coordination_active"]
        }

    def _make_deployment_decision(self, samples):
        """Make SHIP/ROLLBACK decision based on monitoring data"""
        latencies = [s["tmux"].get("latency_ms", 0) for s in samples if s["tmux"].get("latency_ms")]

        if not latencies:
            return {
                "decision": "ROLLBACK",
                "reason": "No latency data collected - deployment may have failed"
            }

        p95 = sorted(latencies)[int(0.95 * len(latencies))]
        errors = sum(1 for s in samples if s["tmux"].get("status") == "ERROR")

        if p95 < 2000 and errors == 0:
            return {
                "decision": "SHIP",
                "confidence": "HIGH",
                "reason": f"p95 latency {p95:.0f}ms < 2000ms threshold, zero errors"
            }
        elif p95 < 2000 and errors < len(samples) * 0.05:
            return {
                "decision": "CONDITIONAL_SHIP",
                "confidence": "MEDIUM",
                "reason": f"p95 latency OK ({p95:.0f}ms) but {errors} errors detected",
                "recommendation": "Monitor closely for 24 hours"
            }
        else:
            return {
                "decision": "ROLLBACK",
                "confidence": "HIGH",
                "reason": f"p95 latency {p95:.0f}ms >= 2000ms or error rate too high ({errors}/{len(samples)})"
            }


def main():
    """Main monitoring workflow"""
    monitor = TrinityDeploymentMonitor()

    # Step 1: Capture baseline
    print("="*70)
    print("🔍 TRINITY DEPLOYMENT MONITORING")
    print("="*70)

    baseline = monitor.capture_baseline()
    print(f"\n📊 Baseline CPU: {baseline['system']['cpu_percent']:.1f}%")
    print(f"📊 Baseline Agents: {baseline['agents']['running']}/{baseline['agents']['total']}")
    print(f"📊 Baseline Disk: {baseline['disk']['usage_pct']}%")

    input("\n⏸️  Press Enter to start deployment monitoring (after running aican_trinity.sh)...")

    # Step 2: Monitor deployment
    report = monitor.monitor_deployment(duration_seconds=300)

    # Step 3: Display results
    print("\n" + "="*70)
    print("📊 DEPLOYMENT MONITORING COMPLETE")
    print("="*70)

    if report.get("golden_signals"):
        gs = report["golden_signals"]
        print(f"Latency p95: {gs['latency']['p95_ms']:.0f}ms (threshold: {gs['latency']['threshold_ms']}ms) - {gs['latency']['status']}")
        print(f"CPU avg: {gs['saturation']['avg_cpu_percent']:.1f}% (threshold: {gs['saturation']['threshold_percent']}%) - {gs['saturation']['status']}")
        print(f"Errors: {gs['errors']['tmux_errors']} tmux errors, {gs['errors']['process_failures']} process failures")

    decision = report.get("decision", {})
    print(f"\n🎯 Decision: {decision.get('decision', 'UNKNOWN')}")
    print(f"   Reason: {decision.get('reason', 'N/A')}")

    return report


if __name__ == "__main__":
    main()
