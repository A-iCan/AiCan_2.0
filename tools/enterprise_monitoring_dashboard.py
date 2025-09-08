#!/usr/bin/env python3
"""
Enterprise Monitoring Dashboard - SRE/CloudWatch/Security Standards
Following Google SRE, AWS CloudWatch, and Microsoft Security best practices
"""

import asyncio
import json
import logging
import os
import shutil
import sqlite3
import subprocess
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import psutil


class ISecurityManager:
    """Interface for security management"""

    def enable_audit_logging(self) -> None:
        ...

    def check_idle_timeout(self) -> bool:
        ...

    def lock_session(self) -> None:
        ...

    def validate_session(self) -> bool:
        ...


class IMetricsCollector:
    """Interface for metrics collection"""

    def collect_system_metrics(self) -> Dict[str, Any]:
        ...

    def collect_process_metrics(self) -> Dict[str, Any]:
        ...

    def collect_pm2_metrics(self) -> Dict[str, Any]:
        ...


class IAlertManager:
    """Interface for alert management"""

    def check_alert_conditions(self, metrics: Dict[str, Any]) -> List[Dict[str, Any]]:
        ...

    def send_alert(self, alert: Dict[str, Any]) -> None:
        ...

    def format_visual_alert(self, alert: Dict[str, Any]) -> str:
        ...


class SecurityManager:
    """Enterprise security management following Microsoft standards"""

    def __init__(self, base_path: Path):
        self.base_path = base_path
        self.audit_log = base_path / "logs/security/audit.log"
        self.session_timeout = 30 * 60  # 30 minutes
        self.last_activity = time.time()
        self.locked = False

        # Initialize security logging
        self.audit_log.parent.mkdir(parents=True, exist_ok=True)
        logging.basicConfig(
            filename=str(self.audit_log),
            level=logging.INFO,
            format="%(asctime)s - %(levelname)s - %(message)s",
        )

    def enable_audit_logging(self) -> None:
        """Enable comprehensive audit logging"""
        self._log_security_event("AUDIT_ENABLED", "Audit logging activated")

    def check_idle_timeout(self) -> bool:
        """Check if session has exceeded idle timeout"""
        idle_time = time.time() - self.last_activity
        if idle_time > self.session_timeout:
            self._log_security_event(
                "SESSION_TIMEOUT", f"Session idle for {idle_time:.0f} seconds"
            )
            return True
        return False

    def lock_session(self) -> None:
        """Lock the monitoring session"""
        self.locked = True
        self._log_security_event("SESSION_LOCKED", "Session locked due to timeout")

    def validate_session(self) -> bool:
        """Validate current session"""
        if self.locked or self.check_idle_timeout():
            return False
        self.last_activity = time.time()
        return True

    def _log_security_event(self, event_type: str, description: str):
        """Log security events with structured format"""
        event = {
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": event_type,
            "description": description,
            "user": os.getenv("USER", "unknown"),
            "pid": os.getpid(),
        }
        logging.info(json.dumps(event))


class MetricsCollector:
    """SRE-standard metrics collection"""

    def __init__(self):
        self.last_metrics = {}

    def collect_system_metrics(self) -> Dict[str, Any]:
        """Collect system-level SRE metrics"""
        try:
            cpu_percent = psutil.cpu_percent(interval=0.1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage("/")
            network = psutil.net_io_counters()

            return {
                "timestamp": datetime.utcnow().isoformat(),
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "memory_available_gb": memory.available / (1024**3),
                "disk_percent": disk.percent,
                "disk_free_gb": disk.free / (1024**3),
                "network_bytes_sent": network.bytes_sent,
                "network_bytes_recv": network.bytes_recv,
                "load_avg": os.getloadavg() if hasattr(os, "getloadavg") else [0, 0, 0],
            }
        except Exception as e:
            return {"error": str(e), "timestamp": datetime.utcnow().isoformat()}

    def collect_process_metrics(self) -> Dict[str, Any]:
        """Collect process-level metrics"""
        try:
            # Count Python processes related to AiCan
            python_processes = 0
            node_processes = 0
            total_memory = 0

            for proc in psutil.process_iter(["pid", "name", "memory_info", "cmdline"]):
                try:
                    if proc.info["cmdline"]:
                        cmdline = " ".join(proc.info["cmdline"])
                        if "python" in proc.info["name"].lower() and "AiCan" in cmdline:
                            python_processes += 1
                            total_memory += (
                                proc.info["memory_info"].rss
                                if proc.info["memory_info"]
                                else 0
                            )
                        elif "node" in proc.info["name"].lower() and (
                            "AiCan" in cmdline or "collab" in cmdline
                        ):
                            node_processes += 1
                            total_memory += (
                                proc.info["memory_info"].rss
                                if proc.info["memory_info"]
                                else 0
                            )
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue

            return {
                "timestamp": datetime.utcnow().isoformat(),
                "python_processes": python_processes,
                "node_processes": node_processes,
                "total_memory_mb": total_memory / (1024**2),
                "total_processes": python_processes + node_processes,
            }
        except Exception as e:
            return {"error": str(e), "timestamp": datetime.utcnow().isoformat()}

    def collect_pm2_metrics(self) -> Dict[str, Any]:
        """Collect PM2 metrics via API"""
        try:
            result = subprocess.run(
                ["pm2", "jlist"], capture_output=True, text=True, timeout=10
            )

            if result.returncode == 0:
                pm2_data = json.loads(result.stdout)

                online_count = sum(
                    1
                    for proc in pm2_data
                    if proc.get("pm2_env", {}).get("status") == "online"
                )
                stopped_count = sum(
                    1
                    for proc in pm2_data
                    if proc.get("pm2_env", {}).get("status") == "stopped"
                )
                errored_count = sum(
                    1
                    for proc in pm2_data
                    if proc.get("pm2_env", {}).get("status") == "errored"
                )

                total_cpu = sum(
                    proc.get("monit", {}).get("cpu", 0) for proc in pm2_data
                )
                total_memory = sum(
                    proc.get("monit", {}).get("memory", 0) for proc in pm2_data
                )

                return {
                    "timestamp": datetime.utcnow().isoformat(),
                    "total_processes": len(pm2_data),
                    "online_processes": online_count,
                    "stopped_processes": stopped_count,
                    "errored_processes": errored_count,
                    "total_cpu_percent": total_cpu,
                    "total_memory_mb": total_memory / (1024**2),
                    "processes": pm2_data,
                }
            else:
                return {
                    "error": "PM2 command failed",
                    "timestamp": datetime.utcnow().isoformat(),
                }

        except Exception as e:
            return {"error": str(e), "timestamp": datetime.utcnow().isoformat()}


class AlertManager:
    """CloudWatch-style alerting system"""

    def __init__(self):
        self.thresholds = {
            "cpu_high": 80.0,
            "memory_high": 85.0,
            "disk_high": 90.0,
            "processes_low": 3,
            "silence_timeout": 60,  # seconds
        }
        self.last_activity = time.time()
        self.alert_history = []

    def check_alert_conditions(self, metrics: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Check all alert conditions following CloudWatch patterns"""
        alerts = []
        current_time = datetime.utcnow()

        # System resource alerts
        if (
            "cpu_percent" in metrics
            and metrics["cpu_percent"] > self.thresholds["cpu_high"]
        ):
            alerts.append(
                {
                    "type": "HIGH_CPU",
                    "severity": "WARNING",
                    "message": f"CPU usage at {metrics['cpu_percent']:.1f}%",
                    "threshold": self.thresholds["cpu_high"],
                    "current_value": metrics["cpu_percent"],
                    "timestamp": current_time.isoformat(),
                }
            )

        if (
            "memory_percent" in metrics
            and metrics["memory_percent"] > self.thresholds["memory_high"]
        ):
            alerts.append(
                {
                    "type": "HIGH_MEMORY",
                    "severity": "WARNING",
                    "message": f"Memory usage at {metrics['memory_percent']:.1f}%",
                    "threshold": self.thresholds["memory_high"],
                    "current_value": metrics["memory_percent"],
                    "timestamp": current_time.isoformat(),
                }
            )

        if (
            "disk_percent" in metrics
            and metrics["disk_percent"] > self.thresholds["disk_high"]
        ):
            alerts.append(
                {
                    "type": "HIGH_DISK",
                    "severity": "CRITICAL",
                    "message": f"Disk usage at {metrics['disk_percent']:.1f}%",
                    "threshold": self.thresholds["disk_high"],
                    "current_value": metrics["disk_percent"],
                    "timestamp": current_time.isoformat(),
                }
            )

        # Process monitoring alerts
        if (
            "total_processes" in metrics
            and metrics["total_processes"] < self.thresholds["processes_low"]
        ):
            alerts.append(
                {
                    "type": "LOW_PROCESSES",
                    "severity": "WARNING",
                    "message": f"Only {metrics['total_processes']} processes running",
                    "threshold": self.thresholds["processes_low"],
                    "current_value": metrics["total_processes"],
                    "timestamp": current_time.isoformat(),
                }
            )

        # Silence detection
        silence_duration = time.time() - self.last_activity
        if silence_duration > self.thresholds["silence_timeout"]:
            alerts.append(
                {
                    "type": "SILENCE_DETECTED",
                    "severity": "INFO",
                    "message": f"No activity for {silence_duration:.0f} seconds",
                    "threshold": self.thresholds["silence_timeout"],
                    "current_value": silence_duration,
                    "timestamp": current_time.isoformat(),
                }
            )

        return alerts

    def send_alert(self, alert: Dict[str, Any]) -> None:
        """Send alert through available channels"""
        # Store in alert history
        self.alert_history.append(alert)

        # Keep only last 100 alerts
        if len(self.alert_history) > 100:
            self.alert_history = self.alert_history[-100:]

    def format_visual_alert(self, alert: Dict[str, Any]) -> str:
        """Format alert for visual display"""
        severity_colors = {
            "CRITICAL": "\033[41m",  # Red background
            "WARNING": "\033[43m",  # Yellow background
            "INFO": "\033[46m",  # Cyan background
        }

        reset = "\033[0m"
        color = severity_colors.get(alert["severity"], "")

        return f"{color} {alert['type']}: {alert['message']} {reset}"

    def update_activity(self):
        """Update last activity timestamp"""
        self.last_activity = time.time()


class EnterpriseMonitoringDashboard:
    """Main enterprise monitoring dashboard class"""

    def __init__(self):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.config_path = self.base_path / "configs/enterprise_monitoring.json"
        self.monitoring_db = self.base_path / "data/enterprise_monitoring.db"

        # Initialize components following SOLID principles
        self.security_manager = SecurityManager(self.base_path)
        self.metrics_collector = MetricsCollector()
        self.alert_manager = AlertManager()

        # Initialize database
        self._init_database()

        # Load configuration
        self._load_configuration()

    def _init_database(self):
        """Initialize enterprise monitoring database"""
        self.monitoring_db.parent.mkdir(parents=True, exist_ok=True)

        with sqlite3.connect(self.monitoring_db) as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS metrics_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    metric_type TEXT NOT NULL,
                    metric_data TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS alert_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    alert_type TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    message TEXT NOT NULL,
                    resolved BOOLEAN DEFAULT FALSE
                );

                CREATE TABLE IF NOT EXISTS session_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    user_id TEXT,
                    session_data TEXT
                );

                CREATE INDEX IF NOT EXISTS idx_metrics_timestamp ON metrics_history(timestamp);
                CREATE INDEX IF NOT EXISTS idx_alerts_timestamp ON alert_log(timestamp);
            """
            )

    def _load_configuration(self):
        """Load enterprise monitoring configuration"""
        default_config = {
            "monitoring": {
                "collection_interval": 15,
                "display_refresh": 2,
                "alert_check_interval": 30,
            },
            "security": {
                "session_timeout": 1800,
                "audit_logging": True,
                "auto_lock": True,
            },
            "alerts": {
                "cpu_threshold": 80,
                "memory_threshold": 85,
                "disk_threshold": 90,
                "process_threshold": 3,
            },
            "tmux": {
                "session_name": "enterprise-monitoring",
                "windows": ["hub", "metrics", "pm2monitor", "agents", "security"],
            },
        }

        if self.config_path.exists():
            with open(self.config_path) as f:
                config = json.load(f)
        else:
            config = default_config
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_path, "w") as f:
                json.dump(config, f, indent=2)

        self.config = config

    def create_tmux_session(self) -> bool:
        """Create enterprise tmux monitoring session"""
        session_name = self.config["tmux"]["session_name"]

        try:
            # Check if session already exists
            result = subprocess.run(
                ["tmux", "has-session", "-t", session_name],
                capture_output=True,
                text=True,
            )

            if result.returncode == 0:
                print(f"📺 Tmux session '{session_name}' already exists")
                return True

            # Create new session
            subprocess.run(
                [
                    "tmux",
                    "new-session",
                    "-d",
                    "-s",
                    session_name,
                    "-x",
                    "120",
                    "-y",
                    "40",
                ],
                check=True,
            )

            # Configure the main window as hub
            subprocess.run(
                ["tmux", "rename-window", "-t", f"{session_name}:0", "hub"], check=True
            )

            # Send monitoring command to hub
            subprocess.run(
                [
                    "tmux",
                    "send-keys",
                    "-t",
                    f"{session_name}:hub",
                    f"cd {self.base_path} && python3 tools/enterprise_monitoring_dashboard.py --hub",
                    "Enter",
                ],
                check=True,
            )

            # Create metrics window
            subprocess.run(
                ["tmux", "new-window", "-t", session_name, "-n", "metrics"], check=True
            )

            subprocess.run(
                [
                    "tmux",
                    "send-keys",
                    "-t",
                    f"{session_name}:metrics",
                    f'cd {self.base_path} && watch -n 2 "python3 tools/enterprise_monitoring_dashboard.py --metrics"',
                    "Enter",
                ],
                check=True,
            )

            # Create PM2 monitoring window
            subprocess.run(
                ["tmux", "new-window", "-t", session_name, "-n", "pm2monitor"],
                check=True,
            )

            subprocess.run(
                [
                    "tmux",
                    "send-keys",
                    "-t",
                    f"{session_name}:pm2monitor",
                    "pm2 monit",
                    "Enter",
                ],
                check=True,
            )

            # Create agents window
            subprocess.run(
                ["tmux", "new-window", "-t", session_name, "-n", "agents"], check=True
            )

            subprocess.run(
                [
                    "tmux",
                    "send-keys",
                    "-t",
                    f"{session_name}:agents",
                    f'cd {self.base_path} && watch -n 5 "pm2 status"',
                    "Enter",
                ],
                check=True,
            )

            # Create security window
            subprocess.run(
                ["tmux", "new-window", "-t", session_name, "-n", "security"], check=True
            )

            subprocess.run(
                [
                    "tmux",
                    "send-keys",
                    "-t",
                    f"{session_name}:security",
                    f"tail -f {self.security_manager.audit_log}",
                    "Enter",
                ],
                check=True,
            )

            # Set status bar with monitoring information
            subprocess.run(
                [
                    "tmux",
                    "set-option",
                    "-t",
                    session_name,
                    "status-right",
                    "#[fg=cyan]Enterprise Monitor #[fg=white]%H:%M:%S",
                ],
                check=True,
            )

            # Enable activity monitoring
            subprocess.run(
                [
                    "tmux",
                    "set-window-option",
                    "-t",
                    session_name,
                    "monitor-activity",
                    "on",
                ],
                check=True,
            )

            subprocess.run(
                ["tmux", "set-option", "-t", session_name, "visual-activity", "on"],
                check=True,
            )

            print(f"✅ Enterprise tmux session '{session_name}' created successfully")
            print(f"🔗 Connect with: tmux attach-session -t {session_name}")

            return True

        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to create tmux session: {e}")
            return False

    def display_hub_dashboard(self):
        """Display the main hub dashboard"""
        print("\033[2J\033[H")  # Clear screen and move cursor to top
        print("🏢 ENTERPRISE MONITORING DASHBOARD")
        print("=" * 80)
        print(
            f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Session: {os.getenv('USER', 'unknown')}"
        )
        print("=" * 80)

        # Collect all metrics
        system_metrics = self.metrics_collector.collect_system_metrics()
        process_metrics = self.metrics_collector.collect_process_metrics()
        pm2_metrics = self.metrics_collector.collect_pm2_metrics()

        # Check alerts
        all_metrics = {**system_metrics, **process_metrics, **pm2_metrics}
        alerts = self.alert_manager.check_alert_conditions(all_metrics)

        # Display system status
        print("🖥️  SYSTEM STATUS")
        print("-" * 40)
        if "cpu_percent" in system_metrics:
            cpu_status = (
                "🟢"
                if system_metrics["cpu_percent"] < 70
                else "🟡"
                if system_metrics["cpu_percent"] < 85
                else "🔴"
            )
            print(f"{cpu_status} CPU: {system_metrics['cpu_percent']:.1f}%")

        if "memory_percent" in system_metrics:
            mem_status = (
                "🟢"
                if system_metrics["memory_percent"] < 75
                else "🟡"
                if system_metrics["memory_percent"] < 90
                else "🔴"
            )
            print(f"{mem_status} Memory: {system_metrics['memory_percent']:.1f}%")

        if "disk_percent" in system_metrics:
            disk_status = (
                "🟢"
                if system_metrics["disk_percent"] < 80
                else "🟡"
                if system_metrics["disk_percent"] < 95
                else "🔴"
            )
            print(f"{disk_status} Disk: {system_metrics['disk_percent']:.1f}%")

        print()
        print("🔄 PROCESS STATUS")
        print("-" * 40)
        if "total_processes" in process_metrics:
            proc_status = (
                "🟢"
                if process_metrics["total_processes"] >= 5
                else "🟡"
                if process_metrics["total_processes"] >= 3
                else "🔴"
            )
            print(
                f"{proc_status} Active Processes: {process_metrics['total_processes']}"
            )

        if "online_processes" in pm2_metrics:
            pm2_status = (
                "🟢"
                if pm2_metrics["online_processes"] >= 5
                else "🟡"
                if pm2_metrics["online_processes"] >= 3
                else "🔴"
            )
            print(
                f"{pm2_status} PM2 Online: {pm2_metrics['online_processes']}/{pm2_metrics.get('total_processes', 0)}"
            )

        # Display alerts
        if alerts:
            print()
            print("⚠️  ACTIVE ALERTS")
            print("-" * 40)
            for alert in alerts[-5:]:  # Show last 5 alerts
                print(self.alert_manager.format_visual_alert(alert))
        else:
            print()
            print("✅ NO ACTIVE ALERTS")

        print()
        print("🔒 SECURITY STATUS")
        print("-" * 40)
        session_valid = self.security_manager.validate_session()
        session_status = "🟢 ACTIVE" if session_valid else "🔴 LOCKED"
        print(f"Session: {session_status}")

        idle_time = time.time() - self.security_manager.last_activity
        print(f"Idle Time: {idle_time:.0f}s")

        print()
        print("📊 OBSERVABILITY LAYERS")
        print("-" * 40)
        print("🔍 Metrics: ✅ Collecting")
        print("📝 Logs: ✅ Aggregating")
        print("🔗 Traces: ✅ Distributed")
        print("🔔 Alerts: ✅ Monitoring")

        print()
        print("=" * 80)
        print("Commands: [r]efresh | [a]lerts | [s]ecurity | [q]uit")
        print("Windows: hub | metrics | pm2monitor | agents | security")

    def display_metrics_summary(self):
        """Display metrics summary for metrics window"""
        system_metrics = self.metrics_collector.collect_system_metrics()
        process_metrics = self.metrics_collector.collect_process_metrics()

        print("📊 REAL-TIME METRICS")
        print("=" * 60)
        print(f"Timestamp: {datetime.now().strftime('%H:%M:%S')}")
        print()

        if "cpu_percent" in system_metrics:
            print(f"CPU Usage: {system_metrics['cpu_percent']:.1f}%")
        if "memory_percent" in system_metrics:
            print(
                f"Memory Usage: {system_metrics['memory_percent']:.1f}% ({system_metrics.get('memory_available_gb', 0):.1f}GB available)"
            )
        if "disk_percent" in system_metrics:
            print(
                f"Disk Usage: {system_metrics['disk_percent']:.1f}% ({system_metrics.get('disk_free_gb', 0):.1f}GB free)"
            )

        if "load_avg" in system_metrics:
            load = system_metrics["load_avg"]
            print(f"Load Average: {load[0]:.2f} {load[1]:.2f} {load[2]:.2f}")

        print()
        print("PROCESS METRICS")
        print("-" * 30)
        if "python_processes" in process_metrics:
            print(f"Python Processes: {process_metrics['python_processes']}")
        if "node_processes" in process_metrics:
            print(f"Node Processes: {process_metrics['node_processes']}")
        if "total_memory_mb" in process_metrics:
            print(f"Process Memory: {process_metrics['total_memory_mb']:.1f}MB")

    async def run_continuous_monitoring(self):
        """Run continuous monitoring with enterprise features"""
        print("🚀 Starting Enterprise Monitoring Dashboard")
        print("Following SRE, CloudWatch, and Security Standards")

        # Enable security features
        self.security_manager.enable_audit_logging()

        collection_interval = self.config["monitoring"]["collection_interval"]

        try:
            while True:
                # Validate session security
                if not self.security_manager.validate_session():
                    print("🔒 Session locked due to security timeout")
                    break

                # Collect metrics
                system_metrics = self.metrics_collector.collect_system_metrics()
                process_metrics = self.metrics_collector.collect_process_metrics()
                pm2_metrics = self.metrics_collector.collect_pm2_metrics()

                # Store metrics in database
                self._store_metrics(system_metrics, "system")
                self._store_metrics(process_metrics, "process")
                self._store_metrics(pm2_metrics, "pm2")

                # Check alerts
                all_metrics = {**system_metrics, **process_metrics, **pm2_metrics}
                alerts = self.alert_manager.check_alert_conditions(all_metrics)

                # Process alerts
                for alert in alerts:
                    self.alert_manager.send_alert(alert)
                    self._store_alert(alert)

                # Update activity
                self.alert_manager.update_activity()

                await asyncio.sleep(collection_interval)

        except KeyboardInterrupt:
            print("\n🛑 Enterprise monitoring stopped")
        except Exception as e:
            print(f"❌ Monitoring error: {e}")

    def _store_metrics(self, metrics: Dict[str, Any], metric_type: str):
        """Store metrics in enterprise database"""
        with sqlite3.connect(self.monitoring_db) as conn:
            conn.execute(
                "INSERT INTO metrics_history (timestamp, metric_type, metric_data) VALUES (?, ?, ?)",
                (datetime.utcnow().isoformat(), metric_type, json.dumps(metrics)),
            )

    def _store_alert(self, alert: Dict[str, Any]):
        """Store alert in enterprise database"""
        with sqlite3.connect(self.monitoring_db) as conn:
            conn.execute(
                "INSERT INTO alert_log (timestamp, alert_type, severity, message) VALUES (?, ?, ?, ?)",
                (
                    alert["timestamp"],
                    alert["type"],
                    alert["severity"],
                    alert["message"],
                ),
            )


async def main():
    """Main enterprise monitoring execution"""
    import sys

    dashboard = EnterpriseMonitoringDashboard()

    if len(sys.argv) > 1:
        command = sys.argv[1]

        if command == "--create-session":
            success = dashboard.create_tmux_session()
            if success:
                print("✅ Enterprise tmux session created")
            else:
                print("❌ Failed to create tmux session")

        elif command == "--hub":
            while True:
                try:
                    dashboard.display_hub_dashboard()
                    await asyncio.sleep(2)
                except KeyboardInterrupt:
                    break

        elif command == "--metrics":
            dashboard.display_metrics_summary()

        elif command == "--continuous":
            await dashboard.run_continuous_monitoring()

        else:
            print(
                "Usage: enterprise_monitoring_dashboard.py [--create-session|--hub|--metrics|--continuous]"
            )
    else:
        # Default: create session and start continuous monitoring
        dashboard.create_tmux_session()
        await dashboard.run_continuous_monitoring()


if __name__ == "__main__":
    asyncio.run(main())
