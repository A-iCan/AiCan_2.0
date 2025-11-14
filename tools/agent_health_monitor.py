#!/usr/bin/env python3
"""
AiCan 2.0 Agent Health Monitoring and Alerting System
Real-time health monitoring with automated alerts and remediation
"""

import asyncio
import json
import logging
import os
import smtplib
import subprocess
from collections import deque
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

import psutil

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler("agent_health_monitor.log")],
)

logger = logging.getLogger(__name__)


class HealthAlert:
    """Health alert configuration"""

    def __init__(self, alert_type: str, threshold: float, severity: str = "warning"):
        self.alert_type = alert_type
        self.threshold = threshold
        self.severity = severity
        self.triggered = False
        self.last_triggered = None
        self.trigger_count = 0


class AgentHealthMonitor:
    """Comprehensive agent health monitoring system"""

    def __init__(self):
        self.log_file = "autonomous_agents_simple.log"
        self.tu_status_file = "/Users/nguythe/AgentsToolkitProjects/[A]iCan/tu_health_status.json"
        self.health_history = deque(maxlen=100)
        self.alerts_triggered = []
        self.monitoring_active = False

        # Alert thresholds
        self.alerts = {
            "high_memory": HealthAlert("memory", 85.0, "critical"),
            "critical_memory": HealthAlert("memory", 90.0, "critical"),
            "high_cpu": HealthAlert("cpu", 90.0, "warning"),
            "critical_cpu": HealthAlert("cpu", 95.0, "critical"),
            "agent_failure": HealthAlert("agent", 0, "critical"),
            "tu_offline": HealthAlert("tu_system", 0, "critical"),
        }

        # Agent tracking
        self.agent_last_seen = {
            "ResearchAgent": None,
            "OptimizationAgent": None,
            "MonitoringAgent": None,
            "SecurityAgent": None,
            "CoordinationAgent": None,
        }

        self.agent_intervals = {
            "ResearchAgent": 300,
            "OptimizationAgent": 600,
            "MonitoringAgent": 60,
            "SecurityAgent": 120,
            "CoordinationAgent": 180,
        }

    async def start_monitoring(self):
        """Start health monitoring loop"""
        self.monitoring_active = True
        logger.info("🏥 Agent Health Monitor started")

        while self.monitoring_active:
            try:
                health_status = await self.check_system_health()
                await self.check_agent_health()
                await self.check_tu_system()

                # Process alerts
                await self.process_alerts(health_status)

                # Auto-remediation
                await self.auto_remediate(health_status)

                # Record health history
                self.health_history.append(
                    {
                        "timestamp": datetime.now(),
                        "status": health_status,
                        "alerts": len(self.alerts_triggered),
                    }
                )

                await asyncio.sleep(30)  # Check every 30 seconds

            except Exception as e:
                logger.error(f"Health monitoring error: {e}")
                await asyncio.sleep(60)

    async def check_system_health(self) -> Dict[str, Any]:
        """Check overall system health"""
        memory = psutil.virtual_memory()
        cpu = psutil.cpu_percent(interval=1)
        disk = psutil.disk_usage("/")

        # Process information
        python_processes = []
        for proc in psutil.process_iter(["pid", "name", "memory_percent", "cpu_percent"]):
            try:
                if "python" in proc.info["name"].lower():
                    python_processes.append(proc.info)
            except:
                pass

        health_status = {
            "timestamp": datetime.now().isoformat(),
            "memory": {
                "percent": memory.percent,
                "available_gb": memory.available / (1024**3),
                "total_gb": memory.total / (1024**3),
            },
            "cpu": {"percent": cpu, "count": psutil.cpu_count()},
            "disk": {"percent": disk.percent, "free_gb": disk.free / (1024**3)},
            "processes": {"total": len(psutil.pids()), "python_processes": len(python_processes)},
        }

        return health_status

    async def check_agent_health(self):
        """Check individual agent health"""
        # Parse recent log entries
        if Path(self.log_file).exists():
            with open(self.log_file, "r") as f:
                # Read last 200 lines
                lines = f.readlines()[-200:]

            for line in lines:
                for agent_name in self.agent_last_seen.keys():
                    if agent_name in line and "INFO" in line:
                        # Extract timestamp
                        try:
                            timestamp_str = line.split(",")[0]
                            timestamp = datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S")
                            self.agent_last_seen[agent_name] = timestamp
                        except:
                            pass

        # Check for stalled agents
        current_time = datetime.now()
        for agent_name, last_seen in self.agent_last_seen.items():
            if last_seen:
                time_since = (current_time - last_seen).total_seconds()
                expected_interval = self.agent_intervals[agent_name]

                # Alert if agent hasn't run in 2x expected interval
                if time_since > expected_interval * 2:
                    await self.trigger_alert(
                        f"Agent {agent_name} appears stalled",
                        f"Last seen {time_since:.0f}s ago (expected every {expected_interval}s)",
                        "warning",
                    )

    async def check_tu_system(self):
        """Check Tu system status"""
        try:
            with open(self.tu_status_file, "r") as f:
                tu_status = json.load(f)

            if not tu_status.get("tu_status", {}).get("operational", False):
                await self.trigger_alert(
                    "Tu System Offline",
                    "Tu system is not operational - agents may not function correctly",
                    "critical",
                )

            # Check quantum agents
            quantum = tu_status.get("quantum_agents", {})
            if quantum.get("active", 0) < quantum.get("total", 8):
                await self.trigger_alert(
                    "Quantum Agents Degraded",
                    f"Only {quantum.get('active', 0)}/{quantum.get('total', 8)} quantum agents active",
                    "warning",
                )

        except Exception as e:
            logger.error(f"Failed to check Tu system: {e}")

    async def process_alerts(self, health_status: Dict[str, Any]):
        """Process and trigger alerts based on thresholds"""
        memory_percent = health_status["memory"]["percent"]
        cpu_percent = health_status["cpu"]["percent"]

        # Memory alerts
        if memory_percent >= self.alerts["critical_memory"].threshold:
            await self.trigger_alert(
                "Critical Memory Usage",
                f"Memory at {memory_percent:.1f}% - System may become unstable",
                "critical",
            )
        elif memory_percent >= self.alerts["high_memory"].threshold:
            await self.trigger_alert(
                "High Memory Usage",
                f"Memory at {memory_percent:.1f}% - Performance may be impacted",
                "warning",
            )

        # CPU alerts
        if cpu_percent >= self.alerts["critical_cpu"].threshold:
            await self.trigger_alert(
                "Critical CPU Usage", f"CPU at {cpu_percent:.1f}% - System overloaded", "critical"
            )
        elif cpu_percent >= self.alerts["high_cpu"].threshold:
            await self.trigger_alert(
                "High CPU Usage",
                f"CPU at {cpu_percent:.1f}% - Consider reducing agent frequency",
                "warning",
            )

    async def trigger_alert(self, title: str, message: str, severity: str):
        """Trigger an alert"""
        alert = {
            "timestamp": datetime.now().isoformat(),
            "title": title,
            "message": message,
            "severity": severity,
        }

        self.alerts_triggered.append(alert)

        # Log alert
        if severity == "critical":
            logger.critical(f"🚨 {title}: {message}")
        elif severity == "warning":
            logger.warning(f"⚠️  {title}: {message}")
        else:
            logger.info(f"ℹ️  {title}: {message}")

        # Save alert to file
        with open("agent_health_alerts.json", "a") as f:
            f.write(json.dumps(alert) + "\n")

    async def auto_remediate(self, health_status: Dict[str, Any]):
        """Automatic remediation actions"""
        memory_percent = health_status["memory"]["percent"]

        # Critical memory - force garbage collection
        if memory_percent > 90:
            logger.warning("🔧 Forcing garbage collection due to critical memory")
            import gc

            gc.collect()

            # If still critical, consider restarting agents
            new_memory = psutil.virtual_memory().percent
            if new_memory > 92:
                logger.critical("🔄 Memory still critical - recommend agent restart")
                await self.trigger_alert(
                    "Agent Restart Recommended",
                    f"Memory at {new_memory:.1f}% after GC - consider restarting agents",
                    "critical",
                )

    def get_health_summary(self) -> Dict[str, Any]:
        """Get current health summary"""
        if not self.health_history:
            return {"status": "unknown", "message": "No health data available"}

        recent_health = list(self.health_history)[-10:]  # Last 10 checks

        # Calculate averages
        avg_memory = sum(h["status"]["memory"]["percent"] for h in recent_health) / len(
            recent_health
        )
        avg_cpu = sum(h["status"]["cpu"]["percent"] for h in recent_health) / len(recent_health)
        total_alerts = sum(h["alerts"] for h in recent_health)

        # Determine overall health
        if avg_memory > 90 or avg_cpu > 90:
            health_level = "critical"
        elif avg_memory > 85 or avg_cpu > 85 or total_alerts > 5:
            health_level = "warning"
        else:
            health_level = "healthy"

        # Check agent status
        stalled_agents = []
        current_time = datetime.now()
        for agent_name, last_seen in self.agent_last_seen.items():
            if last_seen:
                time_since = (current_time - last_seen).total_seconds()
                if time_since > self.agent_intervals[agent_name] * 2:
                    stalled_agents.append(agent_name)

        return {
            "status": health_level,
            "metrics": {"avg_memory": avg_memory, "avg_cpu": avg_cpu, "total_alerts": total_alerts},
            "stalled_agents": stalled_agents,
            "recent_alerts": self.alerts_triggered[-5:] if self.alerts_triggered else [],
            "timestamp": datetime.now().isoformat(),
        }

    async def generate_health_report(self):
        """Generate comprehensive health report"""
        summary = self.get_health_summary()

        report = f"""# Agent Health Report

Generated: {datetime.now().isoformat()}

## Overall Status: {summary['status'].upper()}

### System Metrics (10-check average)
- Memory Usage: {summary['metrics']['avg_memory']:.1f}%
- CPU Usage: {summary['metrics']['avg_cpu']:.1f}%
- Total Alerts: {summary['metrics']['total_alerts']}

### Agent Status
"""

        # Agent status
        for agent_name, last_seen in self.agent_last_seen.items():
            if last_seen:
                time_since = (datetime.now() - last_seen).total_seconds()
                status = (
                    "✅ Active"
                    if time_since < self.agent_intervals[agent_name] * 1.5
                    else "⚠️  Delayed"
                )
                report += f"- {agent_name}: {status} (last seen {time_since:.0f}s ago)\n"
            else:
                report += f"- {agent_name}: ❌ No activity recorded\n"

        # Stalled agents
        if summary["stalled_agents"]:
            report += f"\n### ⚠️  Stalled Agents\n"
            for agent in summary["stalled_agents"]:
                report += f"- {agent}\n"

        # Recent alerts
        if summary["recent_alerts"]:
            report += f"\n### Recent Alerts\n"
            for alert in summary["recent_alerts"]:
                severity_icon = {"critical": "🚨", "warning": "⚠️ ", "info": "ℹ️ "}.get(
                    alert["severity"], ""
                )
                report += f"- {severity_icon} **{alert['title']}**: {alert['message']}\n"

        report += f"\n---\n*Generated by AiCan 2.0 Health Monitor*"

        # Save report
        with open("agent_health_report.md", "w") as f:
            f.write(report)

        return report


async def start_health_monitoring():
    """Start the health monitoring system"""
    monitor = AgentHealthMonitor()

    print("🏥 Starting Agent Health Monitoring System")
    print("   - Checking system health every 30 seconds")
    print("   - Monitoring agent activity")
    print("   - Auto-remediation enabled")
    print("   - Alerts saved to: agent_health_alerts.json")
    print("\nPress Ctrl+C to stop monitoring")

    try:
        await monitor.start_monitoring()
    except KeyboardInterrupt:
        print("\n✅ Health monitoring stopped")

        # Generate final report
        report = await monitor.generate_health_report()
        print(f"\n📊 Final health report saved: agent_health_report.md")

        # Show summary
        summary = monitor.get_health_summary()
        print(f"\nFinal Status: {summary['status'].upper()}")
        print(f"Total Alerts: {len(monitor.alerts_triggered)}")


if __name__ == "__main__":
    asyncio.run(start_health_monitoring())




# ═══════════════════════════════════════════════════════════════════════════
# SOP v24.1 COMPLIANCE PATCH (Deployed: 2025-11-05T04:12:25.527103Z)
# Agent: Health Monitor Agent
# Priority: P1
# Framework: AiDSM (Artificial Intelligence Capability Development Scientific Method)
# ═══════════════════════════════════════════════════════════════════════════

try:
    from sop_compliance_helper import SOPCompliance
    _sop_compliance = SOPCompliance()
    _sop_compliance_enabled = True
except ImportError:
    _sop_compliance_enabled = False
    import warnings
    warnings.warn(f"SOP v24.1 compliance helper not available for Health Monitor Agent")


def _ensure_sop_compliance(message: dict) -> dict:
    """Ensure message is SOP v24.1 compliant before emission."""
    if not _sop_compliance_enabled:
        return message

    # Only wrap if message is dict
    if not isinstance(message, dict):
        message = {"body": str(message)}

    # Check if already compliant
    required_fields = {"from", "to", "type", "priority", "sop", "ts", "correlation_id", "verification"}
    if all(field in message for field in required_fields):
        return message  # Already compliant

    # Add missing SOP fields
    if "from" not in message:
        message["from"] = "Health Monitor Agent"
    if "to" not in message:
        message["to"] = ["ALL"]
    if "type" not in message:
        message["type"] = "STATUS"
    if "priority" not in message:
        message["priority"] = "P1"
    if "sop" not in message:
        message["sop"] = "v24.1"

    # Add timestamp if missing
    if "ts" not in message and "timestamp" not in message:
        from datetime import datetime
        message["ts"] = datetime.utcnow().isoformat() + "Z"
    elif "timestamp" in message and "ts" not in message:
        message["ts"] = message["timestamp"]

    # Add correlation_id if missing
    if "correlation_id" not in message:
        import time
        msg_from = message.get("from", "Health Monitor Agent").lower().replace(" ", "-")
        message["correlation_id"] = f"{msg_from}-{int(time.time())}"

    # Add verification block if missing
    if "verification" not in message:
        message["verification"] = {
            "mvg_timestamp": message.get("ts", message.get("timestamp")),
            "freshness_seconds": 0
        }

    return message

# ═══════════════════════════════════════════════════════════════════════════
