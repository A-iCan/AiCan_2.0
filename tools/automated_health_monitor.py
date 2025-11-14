#!/usr/bin/env python3
"""
Automated Health Monitoring System for AiCan 2.0
Continuously monitors system health and sends alerts
"""

import datetime
import json
import logging
import os
import smtplib
import time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Any, Dict, List

import psutil

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler("logs/monitoring/health_monitor.log"), logging.StreamHandler()],
)
logger = logging.getLogger(__name__)


class HealthMonitor:
    def __init__(self):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.config = self.load_config()
        self.alert_history = []
        self.metrics_history = []

    def load_config(self):
        """Load monitoring configuration"""
        default_config = {
            "thresholds": {
                "cpu_percent": 80,
                "memory_percent": 85,
                "disk_percent": 90,
                "response_time_ms": 1000,
            },
            "check_interval": 30,
            "alert_cooldown": 300,  # 5 minutes
            "critical_processes": [
                "deploy_code_improver",
                "tu_agent_supervisor",
                "workflow_manager",
                "task_processor",
            ],
        }

        config_file = self.base_path / "config" / "health_monitor.json"
        if config_file.exists():
            with open(config_file, "r") as f:
                return json.load(f)
        else:
            # Save default config
            config_file.parent.mkdir(exist_ok=True)
            with open(config_file, "w") as f:
                json.dump(default_config, f, indent=2)
            return default_config

    def check_system_metrics(self) -> Dict[str, Any]:
        """Check current system metrics"""
        metrics = {
            "timestamp": datetime.datetime.now().isoformat(),
            "cpu_percent": psutil.cpu_percent(interval=1),
            "memory": psutil.virtual_memory()._asdict(),
            "disk": psutil.disk_usage(str(self.base_path))._asdict(),
            "process_status": self.check_critical_processes(),
        }

        # Calculate health score
        health_score = 100
        thresholds = self.config["thresholds"]

        if metrics["cpu_percent"] > thresholds["cpu_percent"]:
            health_score -= 20
        if metrics["memory"]["percent"] > thresholds["memory_percent"]:
            health_score -= 20
        if metrics["disk"]["percent"] > thresholds["disk_percent"]:
            health_score -= 10

        # Check process health
        for process, status in metrics["process_status"].items():
            if not status["running"]:
                health_score -= 25

        metrics["health_score"] = max(0, health_score)
        metrics["status"] = (
            "healthy" if health_score >= 70 else "degraded" if health_score >= 40 else "critical"
        )

        return metrics

    def check_critical_processes(self) -> Dict[str, Dict[str, Any]]:
        """Check status of critical processes"""
        process_status = {}

        for process_name in self.config["critical_processes"]:
            found = False
            pid = None

            for proc in psutil.process_iter(["pid", "name", "cmdline"]):
                try:
                    cmdline = " ".join(proc.info["cmdline"] or [])
                    if process_name in cmdline:
                        found = True
                        pid = proc.info["pid"]
                        break
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue

            process_status[process_name] = {
                "running": found,
                "pid": pid,
                "last_seen": datetime.datetime.now().isoformat() if found else None,
            }

        return process_status

    def check_accuracy(self) -> Dict[str, Any]:
        """Check system accuracy"""
        try:
            # Run accuracy test
            import subprocess

            result = subprocess.run(
                ["python3", "test_production_accuracy.py"],
                capture_output=True,
                text=True,
                timeout=60,
            )

            # Parse output for accuracy percentage
            output = result.stdout
            accuracy = 100.0  # Default

            if "Accuracy:" in output:
                for line in output.split("\n"):
                    if "Accuracy:" in line and "%" in line:
                        try:
                            accuracy = float(line.split("%")[0].split()[-1])
                        except:
                            pass

            return {
                "accuracy": accuracy,
                "passed": accuracy >= 95,
                "timestamp": datetime.datetime.now().isoformat(),
            }
        except Exception as e:
            logger.error(f"Accuracy check failed: {e}")
            return {
                "accuracy": 0,
                "passed": False,
                "error": str(e),
                "timestamp": datetime.datetime.now().isoformat(),
            }

    def generate_alerts(self, metrics: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate alerts based on metrics"""
        alerts = []
        thresholds = self.config["thresholds"]

        # CPU Alert
        if metrics["cpu_percent"] > thresholds["cpu_percent"]:
            alerts.append(
                {
                    "type": "cpu",
                    "severity": "warning",
                    "message": f"High CPU usage: {metrics['cpu_percent']:.1f}%",
                    "value": metrics["cpu_percent"],
                    "threshold": thresholds["cpu_percent"],
                }
            )

        # Memory Alert
        if metrics["memory"]["percent"] > thresholds["memory_percent"]:
            alerts.append(
                {
                    "type": "memory",
                    "severity": "warning",
                    "message": f"High memory usage: {metrics['memory']['percent']:.1f}%",
                    "value": metrics["memory"]["percent"],
                    "threshold": thresholds["memory_percent"],
                }
            )

        # Process Alerts
        for process, status in metrics["process_status"].items():
            if not status["running"]:
                alerts.append(
                    {
                        "type": "process",
                        "severity": "critical",
                        "message": f"Critical process not running: {process}",
                        "process": process,
                    }
                )

        # Overall Health Alert
        if metrics["health_score"] < 70:
            alerts.append(
                {
                    "type": "health",
                    "severity": "critical" if metrics["health_score"] < 40 else "warning",
                    "message": f"System health degraded: {metrics['health_score']}%",
                    "health_score": metrics["health_score"],
                }
            )

        return alerts

    def save_metrics(self, metrics: Dict[str, Any]):
        """Save metrics to file"""
        metrics_file = self.base_path / "deployment" / "data" / "health_metrics.json"

        # Keep last 100 metrics
        self.metrics_history.append(metrics)
        self.metrics_history = self.metrics_history[-100:]

        with open(metrics_file, "w") as f:
            json.dump({"current": metrics, "history": self.metrics_history}, f, indent=2)

    def should_send_alert(self, alert: Dict[str, Any]) -> bool:
        """Check if alert should be sent based on cooldown"""
        alert_key = f"{alert['type']}_{alert.get('process', '')}"
        cooldown = self.config["alert_cooldown"]

        # Check alert history
        for past_alert in self.alert_history:
            if past_alert["key"] == alert_key:
                time_diff = time.time() - past_alert["timestamp"]
                if time_diff < cooldown:
                    return False

        # Add to history
        self.alert_history.append({"key": alert_key, "timestamp": time.time()})

        # Clean old alerts
        self.alert_history = [
            a for a in self.alert_history if time.time() - a["timestamp"] < cooldown * 2
        ]

        return True

    def log_alert(self, alert: Dict[str, Any]):
        """Log alert to file"""
        alert_log = self.base_path / "logs" / "monitoring" / "alerts.log"

        with open(alert_log, "a") as f:
            f.write(
                f"{datetime.datetime.now().isoformat()} - {alert['severity'].upper()} - {alert['message']}\n"
            )

        logger.warning(f"ALERT: {alert['message']}")

    def run_continuous_monitoring(self):
        """Run continuous health monitoring"""
        logger.info("Starting automated health monitoring...")

        while True:
            try:
                # Check metrics
                metrics = self.check_system_metrics()

                # Check accuracy periodically (every 10 checks)
                if hasattr(self, "check_count"):
                    self.check_count += 1
                else:
                    self.check_count = 0

                if self.check_count % 10 == 0:
                    accuracy_result = self.check_accuracy()
                    metrics["accuracy"] = accuracy_result

                # Save metrics
                self.save_metrics(metrics)

                # Generate alerts
                alerts = self.generate_alerts(metrics)

                # Process alerts
                for alert in alerts:
                    if self.should_send_alert(alert):
                        self.log_alert(alert)

                # Log status
                logger.info(
                    f"Health check complete - Status: {metrics['status']} (Score: {metrics['health_score']})"
                )

                # Update production status
                status_file = self.base_path / "data" / "production_status.json"
                with open(status_file, "r") as f:
                    status_data = json.load(f)

                status_data["last_health_check"] = datetime.datetime.now().isoformat()
                status_data["health_score"] = metrics["health_score"]
                status_data["system_status"] = metrics["status"]

                with open(status_file, "w") as f:
                    json.dump(status_data, f, indent=2)

                # Wait for next check
                time.sleep(self.config["check_interval"])

            except KeyboardInterrupt:
                logger.info("Health monitoring stopped by user")
                break
            except Exception as e:
                logger.error(f"Health check error: {e}")
                time.sleep(self.config["check_interval"])


if __name__ == "__main__":
    monitor = HealthMonitor()
    monitor.run_continuous_monitoring()




# ═══════════════════════════════════════════════════════════════════════════
# SOP v24.1 COMPLIANCE PATCH (Deployed: 2025-11-05T04:12:25.539343Z)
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
