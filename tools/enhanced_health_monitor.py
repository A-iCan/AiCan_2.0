#!/usr/bin/env python3
"""
Enhanced Health Monitoring System with Memory Optimization
Integrates automated memory management and self-healing capabilities
"""

import asyncio
import datetime
import json
import logging
import os
import smtplib
import subprocess

# Import memory optimization module and intelligent health scoring
import sys
import time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Any, Dict, List, Optional

import psutil

sys.path.append("/Users/nguythe/AiCan_2.0")
from aican.monitoring.intelligent_health_scorer import IntelligentHealthScorer
from aican.optimization.memory_manager import initialize_memory_management, memory_manager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("logs/monitoring/enhanced_health_monitor.log"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)


class EnhancedHealthMonitor:
    def __init__(self):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.config = self.load_config()
        self.alert_history = []
        self.metrics_history = []
        self.memory_manager_initialized = False
        self.process_restart_attempts = {}
        self.health_scorer = IntelligentHealthScorer()

    def load_config(self):
        """Load monitoring configuration"""
        default_config = {
            "thresholds": {
                "cpu_percent": 80,
                "memory_percent": 75,  # Lowered to trigger optimization earlier
                "disk_percent": 90,
                "response_time_ms": 1000,
            },
            "check_interval": 30,
            "alert_cooldown": 300,  # 5 minutes
            "memory_optimization_interval": 300,  # 5 minutes
            "auto_restart_enabled": True,
            "max_restart_attempts": 3,
            "restart_cooldown": 600,  # 10 minutes
            "critical_processes": [
                {
                    "name": "deploy_code_improver",
                    "script": "python3 deploy_code_improver.py",
                    "required": True,
                },
                {
                    "name": "start_tu_agent_simple",
                    "script": "python3 start_tu_agent_simple.py",
                    "required": True,
                },
                {
                    "name": "workflow_manager",
                    "script": "python3 run_workflow_manager.py",
                    "required": True,
                },
                {
                    "name": "task_processor",
                    "script": "python3 deployment/scripts/task_processor.py",
                    "required": False,
                },
            ],
        }

        config_file = self.base_path / "config" / "enhanced_health_monitor.json"
        if config_file.exists():
            with open(config_file, "r") as f:
                return json.load(f)
        else:
            # Save default config
            config_file.parent.mkdir(exist_ok=True)
            with open(config_file, "w") as f:
                json.dump(default_config, f, indent=2)
            return default_config

    async def initialize_memory_management(self):
        """Initialize memory management system"""
        try:
            await initialize_memory_management()
            self.memory_manager_initialized = True
            logger.info("Memory management system initialized successfully")

            # Schedule periodic memory optimization
            asyncio.create_task(self.periodic_memory_optimization())

        except Exception as e:
            logger.error(f"Failed to initialize memory management: {e}")
            self.memory_manager_initialized = False

    async def periodic_memory_optimization(self):
        """Run periodic memory optimization"""
        interval = self.config.get("memory_optimization_interval", 300)

        while True:
            try:
                await asyncio.sleep(interval)

                # Check current memory usage
                memory = psutil.virtual_memory()
                if memory.percent > 70:
                    logger.info(
                        f"Running scheduled memory optimization (current usage: {memory.percent:.1f}%)"
                    )
                    result = await memory_manager.optimize_memory()

                    if result["memory_freed_mb"] > 0:
                        logger.info(f"Freed {result['memory_freed_mb']:.1f} MB of memory")

            except Exception as e:
                logger.error(f"Error in periodic memory optimization: {e}")

    def check_system_metrics(self) -> Dict[str, Any]:
        """Check current system metrics"""
        metrics = {
            "timestamp": datetime.datetime.now().isoformat(),
            "cpu_percent": psutil.cpu_percent(interval=1),
            "memory": psutil.virtual_memory()._asdict(),
            "disk": psutil.disk_usage(str(self.base_path))._asdict(),
            "process_status": self.check_critical_processes(),
        }

        # Add memory manager stats if available
        if self.memory_manager_initialized:
            try:
                metrics["memory_manager"] = memory_manager.get_stats()
            except:
                pass

        # Calculate intelligent health score using research-backed algorithms
        try:
            health_result = self.health_scorer.calculate_intelligent_score(metrics)
            metrics["health_score"] = health_result["score"]
            metrics["status"] = health_result["status"]
            metrics["health_factors"] = health_result["factors"]
            metrics["recommendations"] = health_result["recommendations"]
        except Exception as e:
            logger.warning(f"Intelligent health scoring failed, using fallback: {e}")
            # Fallback to simple scoring
            health_score = 100
            thresholds = self.config["thresholds"]

            if metrics["cpu_percent"] > thresholds["cpu_percent"]:
                health_score -= 20
            if metrics["memory"]["percent"] > thresholds["memory_percent"]:
                health_score -= 20
            if metrics["disk"]["percent"] > thresholds["disk_percent"]:
                health_score -= 10

            # Check process health
            for process_info in self.config["critical_processes"]:
                process_name = process_info["name"]
                if process_name in metrics["process_status"]:
                    if not metrics["process_status"][process_name]["running"] and process_info.get(
                        "required", True
                    ):
                        health_score -= 25

            metrics["health_score"] = max(0, health_score)
            metrics["status"] = (
                "healthy"
                if health_score >= 70
                else "degraded" if health_score >= 40 else "critical"
            )

        return metrics

    def check_critical_processes(self) -> Dict[str, Dict[str, Any]]:
        """Check status of critical processes"""
        process_status = {}

        for process_info in self.config["critical_processes"]:
            process_name = process_info["name"]
            found = False
            pid = None
            pid_file_exists = False
            process_running = False
            pid_file_path = process_info.get("pid_file")
            stale_pid_file = False
            # Check for PID file
            if pid_file_path and os.path.exists(pid_file_path):
                pid_file_exists = True
                try:
                    with open(pid_file_path, "r") as f:
                        pid_str = f.read().strip()
                        if pid_str.isdigit():
                            pid = int(pid_str)
                            # Check if process with PID is running
                            if psutil.pid_exists(pid):
                                proc = psutil.Process(pid)
                                cmdline = " ".join(proc.cmdline() or [])
                                if process_name in cmdline:
                                    process_running = True
                                    found = True
                                else:
                                    stale_pid_file = True
                            else:
                                stale_pid_file = True
                        else:
                            stale_pid_file = True
                except Exception:
                    stale_pid_file = True
            # Fallback: search by process name if no PID file or not running
            if not found:
                for proc in psutil.process_iter(["pid", "name", "cmdline"]):
                    try:
                        cmdline = " ".join(proc.info["cmdline"] or [])
                        if process_name in cmdline:
                            found = True
                            process_running = True
                            pid = proc.info["pid"]
                            break
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        continue
            process_status[process_name] = {
                "running": process_running,
                "pid": pid,
                "last_seen": (datetime.datetime.now().isoformat() if process_running else None),
                "required": process_info.get("required", True),
                "pid_file_exists": pid_file_exists,
                "process_running": process_running,
                "stale_pid_file": stale_pid_file,
            }
            if stale_pid_file:
                logger.warning(
                    f"Stale PID file detected for {process_name}: " f"{pid_file_path[:40]}..."
                )
        return process_status

    async def restart_process(self, process_info: Dict[str, Any]) -> bool:
        """Attempt to restart a failed process"""
        process_name = process_info["name"]
        script = process_info.get("script", "")

        # Check restart attempts
        if process_name not in self.process_restart_attempts:
            self.process_restart_attempts[process_name] = {"count": 0, "last_attempt": None}

        restart_info = self.process_restart_attempts[process_name]
        max_attempts = self.config.get("max_restart_attempts", 3)
        cooldown = self.config.get("restart_cooldown", 600)

        # Check if we can restart
        if restart_info["count"] >= max_attempts:
            if restart_info["last_attempt"]:
                time_since_last = time.time() - restart_info["last_attempt"]
                if time_since_last < cooldown:
                    logger.warning(
                        f"Max restart attempts reached for {process_name}, " f"waiting for cooldown"
                    )
                    return False
                else:
                    # Reset counter after cooldown
                    restart_info["count"] = 0

        # Attempt restart
        try:
            logger.info(f"Attempting to restart {process_name} using: {script[:60]}...")

            # Run the script in background
            await asyncio.create_subprocess_shell(
                f"cd {self.base_path} && {script} &",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            # Wait a bit to see if it starts
            await asyncio.sleep(5)

            # Check if process is now running
            new_status = self.check_critical_processes()
            if new_status.get(process_name, {}).get("running", False):
                logger.info(f"Successfully restarted {process_name}")
                restart_info["count"] = 0  # Reset on success
                return True
            else:
                logger.error(f"Failed to restart {process_name}")
                restart_info["count"] += 1
                restart_info["last_attempt"] = time.time()
                return False

        except Exception as e:
            logger.error(f"Error restarting {process_name}: {e}")
            restart_info["count"] += 1
            restart_info["last_attempt"] = time.time()
            return False

    async def handle_process_failures(self, process_status: Dict[str, Dict[str, Any]]):
        """Handle failed processes with auto-restart capability"""
        if not self.config.get("auto_restart_enabled", True):
            return

        for process_info in self.config["critical_processes"]:
            process_name = process_info["name"]
            status = process_status.get(process_name, {})

            if not status.get("running", False) and process_info.get("required", True):
                logger.warning(f"Critical process {process_name} is not running")

                # Attempt restart
                success = await self.restart_process(process_info)

                if success:
                    # Log successful restart
                    self.log_alert(
                        {
                            "type": "process_restart",
                            "severity": "info",
                            "message": f"Successfully restarted {process_name}",
                        }
                    )
                else:
                    # Log failed restart
                    self.log_alert(
                        {
                            "type": "process_restart_failed",
                            "severity": "critical",
                            "message": f"Failed to restart {process_name}",
                        }
                    )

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
                    "severity": (
                        "warning" if metrics["memory"]["percent"] < 85 else "critical"
                    ),  # Short line
                    "message": (f"High memory usage: {metrics['memory']['percent']:.1f}%"),
                    "value": metrics["memory"]["percent"],
                    "threshold": thresholds["memory_percent"],
                }
            )

        # Process Alerts
        for process_info in self.config["critical_processes"]:
            process_name = process_info["name"]
            status = metrics["process_status"].get(process_name, {})

            if not status.get("running", False) and process_info.get("required", True):
                alerts.append(
                    {
                        "type": "process",
                        "severity": "critical",
                        "message": f"Critical process not running: {process_name}",
                        "process": process_name,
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

    async def trigger_memory_optimization(self):
        """Trigger immediate memory optimization"""
        if not self.memory_manager_initialized:
            return

        try:
            logger.info("Triggering immediate memory optimization...")
            result = await memory_manager.optimize_memory()

            if result["memory_freed_mb"] > 0:
                logger.info(f"Memory optimization freed {result['memory_freed_mb']:.1f} MB")

                # Log as alert
                self.log_alert(
                    {
                        "type": "memory_optimization",
                        "severity": "info",
                        "message": f"Memory optimization freed {result['memory_freed_mb']:.1f} MB",
                    }
                )
        except Exception as e:
            logger.error(f"Memory optimization failed: {e}")

    def save_metrics(self, metrics: Dict[str, Any]):
        """Save metrics to file"""
        metrics_file = self.base_path / "deployment" / "data" / "enhanced_health_metrics.json"

        # Keep last 100 metrics
        self.metrics_history.append(metrics)
        self.metrics_history = self.metrics_history[-100:]

        with open(metrics_file, "w") as f:
            json.dump(
                {
                    "current": metrics,
                    "history": self.metrics_history,
                    "restart_attempts": self.process_restart_attempts,
                },
                f,
                indent=2,
            )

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

        if alert["severity"] in ["warning", "critical"]:
            logger.warning(f"ALERT: {alert['message']}")
        else:
            logger.info(f"INFO: {alert['message']}")

    async def run_continuous_monitoring(self):
        """Run continuous health monitoring with enhanced features"""
        logger.info("Starting enhanced health monitoring with memory optimization...")

        # Initialize memory management
        await self.initialize_memory_management()

        while True:
            try:
                # Check metrics
                metrics = self.check_system_metrics()

                # Handle process failures
                await self.handle_process_failures(metrics["process_status"])

                # Trigger memory optimization if needed
                if metrics["memory"]["percent"] > self.config["thresholds"]["memory_percent"]:
                    await self.trigger_memory_optimization()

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
                try:
                    with open(status_file, "r") as f:
                        status_data = json.load(f)

                    status_data["last_health_check"] = datetime.datetime.now().isoformat()
                    status_data["health_score"] = metrics["health_score"]
                    status_data["system_status"] = metrics["status"]
                    status_data["memory_optimization_enabled"] = self.memory_manager_initialized

                    with open(status_file, "w") as f:
                        json.dump(status_data, f, indent=2)
                except Exception as e:
                    logger.error(f"Error updating production status: {e}")

                # Wait for next check
                await asyncio.sleep(self.config["check_interval"])

            except KeyboardInterrupt:
                logger.info("Health monitoring stopped by user")
                break
            except Exception as e:
                logger.error(f"Health check error: {e}")
                await asyncio.sleep(self.config["check_interval"])


def main():
    """Main entry point"""
    monitor = EnhancedHealthMonitor()
    asyncio.run(monitor.run_continuous_monitoring())


if __name__ == "__main__":
    main()




# ═══════════════════════════════════════════════════════════════════════════
# SOP v24.1 COMPLIANCE PATCH (Deployed: 2025-11-05T04:12:25.545451Z)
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
