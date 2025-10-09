#!/usr/bin/env python3
"""
System Performance Agent
Monitors WiFi/internet stability, system resources, and API connectivity
Required prerequisite before deploying deep analysis subagents per CD directive
"""

import json
import time
import subprocess
import psutil
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Optional

class SystemPerformanceAgent:
    """Monitor system performance and connectivity"""

    def __init__(self):
        self.coord_dir = Path.home() / "DevAge" / "s23g" / "coordination"
        self.heartbeat_file = Path.home() / "DevAge" / "s23g" / "heartbeats" / "system_performance_agent.json"
        self.alert_threshold_pct = 5  # 5% degradation triggers alert
        self.baseline_latency = None
        self.baseline_cpu = None

    def check_internet_connectivity(self) -> Dict:
        """Check internet connectivity via ping to reliable hosts"""
        hosts = ["8.8.8.8", "1.1.1.1"]  # Google DNS, Cloudflare DNS
        results = []

        for host in hosts:
            try:
                # Ping with timeout
                result = subprocess.run(
                    ["ping", "-c", "3", "-W", "1000", host],
                    capture_output=True,
                    text=True,
                    timeout=5
                )

                if result.returncode == 0:
                    # Parse latency from ping output
                    lines = result.stdout.split('\n')
                    for line in lines:
                        if 'avg' in line:
                            # Extract avg latency (macOS format: min/avg/max/stddev)
                            parts = line.split('=')[-1].strip().split('/')
                            avg_latency = float(parts[1])
                            results.append({
                                "host": host,
                                "status": "reachable",
                                "latency_ms": avg_latency,
                                "packet_loss": 0
                            })
                            break
                else:
                    results.append({
                        "host": host,
                        "status": "unreachable",
                        "latency_ms": None,
                        "packet_loss": 100
                    })
            except Exception as e:
                results.append({
                    "host": host,
                    "status": "error",
                    "error": str(e),
                    "latency_ms": None,
                    "packet_loss": 100
                })

        # Calculate average latency across reachable hosts
        reachable = [r for r in results if r["status"] == "reachable"]
        avg_latency = sum(r["latency_ms"] for r in reachable) / len(reachable) if reachable else None

        return {
            "connectivity": "stable" if len(reachable) >= 1 else "degraded",
            "avg_latency_ms": avg_latency,
            "hosts_tested": results,
            "packet_loss_pct": 0 if len(reachable) >= 1 else 100
        }

    def check_system_resources(self) -> Dict:
        """Check CPU, memory, disk usage"""
        return {
            "cpu_percent": psutil.cpu_percent(interval=1),
            "memory_percent": psutil.virtual_memory().percent,
            "disk_percent": psutil.disk_usage('/').percent,
            "network_io": {
                "bytes_sent": psutil.net_io_counters().bytes_sent,
                "bytes_recv": psutil.net_io_counters().bytes_recv
            }
        }

    def detect_degradation(self, current_metrics: Dict) -> Optional[Dict]:
        """Detect >5% degradation in performance metrics"""
        alerts = []

        # Check latency degradation
        if self.baseline_latency and current_metrics["internet"]["avg_latency_ms"]:
            latency_increase_pct = (
                (current_metrics["internet"]["avg_latency_ms"] - self.baseline_latency)
                / self.baseline_latency * 100
            )
            if latency_increase_pct > self.alert_threshold_pct:
                alerts.append({
                    "metric": "latency",
                    "baseline": self.baseline_latency,
                    "current": current_metrics["internet"]["avg_latency_ms"],
                    "degradation_pct": latency_increase_pct,
                    "severity": "HIGH" if latency_increase_pct > 20 else "MEDIUM"
                })

        # Check CPU spike
        if self.baseline_cpu:
            cpu_increase_pct = (
                (current_metrics["resources"]["cpu_percent"] - self.baseline_cpu)
                / max(self.baseline_cpu, 1) * 100  # Avoid division by zero
            )
            if cpu_increase_pct > self.alert_threshold_pct:
                alerts.append({
                    "metric": "cpu",
                    "baseline": self.baseline_cpu,
                    "current": current_metrics["resources"]["cpu_percent"],
                    "degradation_pct": cpu_increase_pct,
                    "severity": "HIGH" if cpu_increase_pct > 50 else "MEDIUM"
                })

        # Check connectivity loss
        if current_metrics["internet"]["connectivity"] == "degraded":
            alerts.append({
                "metric": "connectivity",
                "issue": "Internet unreachable",
                "packet_loss_pct": current_metrics["internet"]["packet_loss_pct"],
                "severity": "CRITICAL"
            })

        return {"alerts": alerts, "degradation_detected": len(alerts) > 0}

    def create_alert(self, degradation: Dict) -> None:
        """Create P0 alert for performance degradation"""
        timestamp = datetime.now(timezone.utc).isoformat()
        alert_file = self.coord_dir / f"CC_PERFORMANCE_ALERT_{timestamp.replace(':', '')}.json"

        alert_data = {
            "schema": "v2",
            "type": "ALERT",
            "action": "PERFORMANCE_DEGRADATION_DETECTED",
            "timestamp": timestamp,
            "from": "SYSTEM_PERFORMANCE_AGENT",
            "to": "CC_EXECUTOR",
            "priority": "P0_CRITICAL" if any(a["severity"] == "CRITICAL" for a in degradation["alerts"]) else "P1_HIGH",
            "degradation": degradation,
            "recommendation": "PAUSE subagent deployment until connectivity/performance restored"
        }

        with open(alert_file, 'w') as f:
            json.dump(alert_data, f, indent=2)

        # Also send macOS notification
        severity = "CRITICAL" if any(a["severity"] == "CRITICAL" for a in degradation["alerts"]) else "HIGH"
        subprocess.run([
            'osascript', '-e',
            f'display notification "Performance degradation detected" with title "🔴 System Performance Alert" sound name "Basso"'
        ])

    def update_heartbeat(self, metrics: Dict) -> None:
        """Update heartbeat with current metrics"""
        self.heartbeat_file.parent.mkdir(parents=True, exist_ok=True)

        heartbeat_data = {
            "agent": "system_performance_agent",
            "status": "operational",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "metrics": metrics,
            "golden_signals": {
                "latency_p95_ms": metrics["internet"].get("avg_latency_ms", 0) or 0,
                "error_rate": metrics["internet"]["packet_loss_pct"] / 100,
                "throughput": 1.0,
                "saturation_cpu": metrics["resources"]["cpu_percent"]
            }
        }

        with open(self.heartbeat_file, 'w') as f:
            json.dump(heartbeat_data, f, indent=2)

    def run(self):
        """Main monitoring loop"""
        print("🔍 System Performance Agent started")
        print(f"   Monitoring: Internet connectivity + system resources")
        print(f"   Alert threshold: {self.alert_threshold_pct}% degradation")
        print(f"   Heartbeat: {self.heartbeat_file}")
        print("=" * 60)

        # Establish baseline
        print("\n📊 Establishing baseline metrics...")
        baseline_internet = self.check_internet_connectivity()
        baseline_resources = self.check_system_resources()

        self.baseline_latency = baseline_internet.get("avg_latency_ms")
        self.baseline_cpu = baseline_resources["cpu_percent"]

        print(f"   Baseline latency: {self.baseline_latency}ms")
        print(f"   Baseline CPU: {self.baseline_cpu}%")

        # Monitoring loop
        while True:
            try:
                # Collect current metrics
                internet = self.check_internet_connectivity()
                resources = self.check_system_resources()

                current_metrics = {
                    "internet": internet,
                    "resources": resources,
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }

                # Update heartbeat
                self.update_heartbeat(current_metrics)

                # Detect degradation
                degradation = self.detect_degradation(current_metrics)

                if degradation["degradation_detected"]:
                    print(f"\n⚠️  DEGRADATION DETECTED:")
                    for alert in degradation["alerts"]:
                        print(f"   {alert['metric']}: {alert.get('degradation_pct', 'N/A')}% increase")
                    self.create_alert(degradation)
                else:
                    print(f"✅ {current_metrics['timestamp'][:19]} - System stable")

                time.sleep(30)  # Check every 30 seconds

            except KeyboardInterrupt:
                print("\n🛑 System Performance Agent stopped")
                break
            except Exception as e:
                print(f"❌ Error: {e}")
                time.sleep(30)

if __name__ == "__main__":
    agent = SystemPerformanceAgent()
    agent.run()
