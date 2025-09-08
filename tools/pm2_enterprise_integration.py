#!/usr/bin/env python3
"""
PM2 Enterprise Integration - Enhanced Monitoring with Real-Time Metrics
Following AWS CloudWatch patterns for process monitoring
"""

import asyncio
import json
import logging
import subprocess
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional


class IPM2Monitor:
    """Interface for PM2 monitoring"""

    def get_process_list(self) -> List[Dict[str, Any]]:
        ...

    def get_process_metrics(self, process_id: int) -> Dict[str, Any]:
        ...

    def restart_process(self, process_name: str) -> bool:
        ...

    def get_logs(self, process_name: str, lines: int = 100) -> List[str]:
        ...


class IPM2AlertManager:
    """Interface for PM2 alert management"""

    def check_process_health(
        self, process_data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        ...

    def send_process_alert(self, alert: Dict[str, Any]) -> None:
        ...


class IPM2MetricsCollector:
    """Interface for PM2 metrics collection"""

    def collect_real_time_metrics(self) -> Dict[str, Any]:
        ...

    def collect_historical_metrics(self, hours: int = 24) -> List[Dict[str, Any]]:
        ...

    def get_performance_trends(self) -> Dict[str, Any]:
        ...


class PM2Monitor:
    """PM2 process monitoring with enterprise features"""

    def __init__(self):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.logs_path = self.base_path / "logs/pm2_enterprise"
        self.logs_path.mkdir(parents=True, exist_ok=True)

        # Initialize logging
        logging.basicConfig(
            filename=str(self.logs_path / "pm2_monitor.log"),
            level=logging.INFO,
            format="%(asctime)s - %(levelname)s - %(message)s",
        )

    def get_process_list(self) -> List[Dict[str, Any]]:
        """Get comprehensive PM2 process list"""
        try:
            result = subprocess.run(
                ["pm2", "jlist"], capture_output=True, text=True, timeout=10
            )

            if result.returncode == 0:
                processes = json.loads(result.stdout)

                # Enhance process data with additional metrics
                enhanced_processes = []
                for proc in processes:
                    enhanced_proc = {
                        "id": proc.get("pm_id"),
                        "name": proc.get("name"),
                        "status": proc.get("pm2_env", {}).get("status"),
                        "pid": proc.get("pid"),
                        "cpu": proc.get("monit", {}).get("cpu", 0),
                        "memory": proc.get("monit", {}).get("memory", 0),
                        "restarts": proc.get("pm2_env", {}).get("restart_time", 0),
                        "uptime": proc.get("pm2_env", {}).get("pm_uptime"),
                        "version": proc.get("pm2_env", {}).get("version"),
                        "node_version": proc.get("pm2_env", {}).get("node_version"),
                        "script": proc.get("pm2_env", {}).get("pm_exec_path"),
                        "created_at": proc.get("pm2_env", {}).get("created_at"),
                        "unstable_restarts": proc.get("pm2_env", {}).get(
                            "unstable_restarts", 0
                        ),
                        "exec_mode": proc.get("pm2_env", {}).get("exec_mode"),
                        "watching": proc.get("pm2_env", {}).get("watch", False),
                        "env": proc.get("pm2_env", {}).get("env", {}),
                        "log_paths": {
                            "out": proc.get("pm2_env", {}).get("pm_out_log_path"),
                            "err": proc.get("pm2_env", {}).get("pm_err_log_path"),
                        },
                    }

                    # Calculate additional metrics
                    if enhanced_proc["uptime"]:
                        uptime_seconds = (
                            time.time() * 1000 - enhanced_proc["uptime"]
                        ) / 1000
                        enhanced_proc["uptime_human"] = self._format_uptime(
                            uptime_seconds
                        )
                    else:
                        enhanced_proc["uptime_human"] = "N/A"

                    enhanced_proc["memory_mb"] = (
                        enhanced_proc["memory"] / (1024 * 1024)
                        if enhanced_proc["memory"]
                        else 0
                    )
                    enhanced_proc["health_score"] = self._calculate_health_score(
                        enhanced_proc
                    )

                    enhanced_processes.append(enhanced_proc)

                return enhanced_processes
            else:
                logging.error(f"PM2 jlist failed: {result.stderr}")
                return []

        except Exception as e:
            logging.error(f"Error getting PM2 process list: {e}")
            return []

    def get_process_metrics(self, process_id: int) -> Dict[str, Any]:
        """Get detailed metrics for a specific process"""
        processes = self.get_process_list()

        for proc in processes:
            if proc["id"] == process_id:
                # Get additional metrics via PM2 describe
                try:
                    result = subprocess.run(
                        ["pm2", "describe", str(process_id)],
                        capture_output=True,
                        text=True,
                        timeout=5,
                    )

                    if result.returncode == 0:
                        describe_data = json.loads(result.stdout)
                        if describe_data:
                            proc_data = describe_data[0]

                            # Add detailed monitoring data
                            proc["monitoring"] = {
                                "memory_usage_trend": self._get_memory_trend(
                                    process_id
                                ),
                                "cpu_usage_trend": self._get_cpu_trend(process_id),
                                "restart_frequency": self._calculate_restart_frequency(
                                    proc
                                ),
                                "error_rate": self._calculate_error_rate(process_id),
                                "response_time": self._estimate_response_time(
                                    process_id
                                ),
                            }

                            # Add environment and configuration details
                            proc["configuration"] = {
                                "max_memory_restart": proc_data.get("pm2_env", {}).get(
                                    "max_memory_restart"
                                ),
                                "min_uptime": proc_data.get("pm2_env", {}).get(
                                    "min_uptime"
                                ),
                                "max_restarts": proc_data.get("pm2_env", {}).get(
                                    "max_restarts"
                                ),
                                "autorestart": proc_data.get("pm2_env", {}).get(
                                    "autorestart"
                                ),
                                "cron_restart": proc_data.get("pm2_env", {}).get(
                                    "cron_restart"
                                ),
                            }

                except Exception as e:
                    logging.error(
                        f"Error getting detailed metrics for process {process_id}: {e}"
                    )

                return proc

        return {}

    def restart_process(self, process_name: str) -> bool:
        """Restart a PM2 process with logging"""
        try:
            logging.info(f"Attempting to restart process: {process_name}")

            result = subprocess.run(
                ["pm2", "restart", process_name],
                capture_output=True,
                text=True,
                timeout=30,
            )

            if result.returncode == 0:
                logging.info(f"Successfully restarted process: {process_name}")
                return True
            else:
                logging.error(
                    f"Failed to restart process {process_name}: {result.stderr}"
                )
                return False

        except Exception as e:
            logging.error(f"Error restarting process {process_name}: {e}")
            return False

    def get_logs(self, process_name: str, lines: int = 100) -> List[str]:
        """Get recent logs for a process"""
        try:
            result = subprocess.run(
                ["pm2", "logs", process_name, "--lines", str(lines), "--nostream"],
                capture_output=True,
                text=True,
                timeout=10,
            )

            if result.returncode == 0:
                return result.stdout.strip().split("\n")
            else:
                return [f"Error getting logs: {result.stderr}"]

        except Exception as e:
            return [f"Exception getting logs: {str(e)}"]

    def _format_uptime(self, seconds: float) -> str:
        """Format uptime in human readable format"""
        if seconds < 60:
            return f"{seconds:.0f}s"
        elif seconds < 3600:
            return f"{seconds/60:.0f}m"
        elif seconds < 86400:
            return f"{seconds/3600:.1f}h"
        else:
            return f"{seconds/86400:.1f}d"

    def _calculate_health_score(self, process_data: Dict[str, Any]) -> float:
        """Calculate process health score (0-100)"""
        score = 100.0

        # Deduct points for high restarts
        restarts = process_data.get("restarts", 0)
        if restarts > 10:
            score -= min(restarts * 2, 30)  # Max 30 point deduction

        # Deduct points for high memory usage
        memory_mb = process_data.get("memory_mb", 0)
        if memory_mb > 500:  # > 500MB
            score -= min((memory_mb - 500) / 10, 20)  # Max 20 point deduction

        # Deduct points for high CPU usage
        cpu = process_data.get("cpu", 0)
        if cpu > 50:
            score -= min(cpu - 50, 20)  # Max 20 point deduction

        # Deduct points for stopped status
        if process_data.get("status") != "online":
            score -= 50

        # Deduct points for unstable restarts
        unstable = process_data.get("unstable_restarts", 0)
        score -= min(unstable * 5, 20)

        return max(score, 0.0)

    def _get_memory_trend(self, process_id: int) -> str:
        """Get memory usage trend (simplified)"""
        # In a real implementation, this would analyze historical data
        return "stable"  # Placeholder

    def _get_cpu_trend(self, process_id: int) -> str:
        """Get CPU usage trend (simplified)"""
        return "stable"  # Placeholder

    def _calculate_restart_frequency(self, process_data: Dict[str, Any]) -> float:
        """Calculate restart frequency per hour"""
        restarts = process_data.get("restarts", 0)
        uptime_seconds = time.time() * 1000 - (
            process_data.get("uptime", time.time() * 1000)
        )
        uptime_hours = uptime_seconds / (1000 * 3600)

        if uptime_hours > 0:
            return restarts / uptime_hours
        return 0.0

    def _calculate_error_rate(self, process_id: int) -> float:
        """Calculate error rate from logs (simplified)"""
        return 0.0  # Placeholder - would analyze error logs

    def _estimate_response_time(self, process_id: int) -> float:
        """Estimate average response time (simplified)"""
        return 0.0  # Placeholder - would measure actual response times


class PM2AlertManager:
    """PM2 alert management following CloudWatch patterns"""

    def __init__(self):
        self.thresholds = {
            "memory_high_mb": 1000,  # 1GB
            "cpu_high": 80.0,
            "restart_frequency": 5.0,  # per hour
            "health_score_low": 60.0,
            "error_rate_high": 0.1,  # 10%
        }
        self.alert_history = []

    def check_process_health(
        self, process_data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Check process health against thresholds"""
        alerts = []
        process_name = process_data.get("name", "unknown")

        # Memory usage alert
        memory_mb = process_data.get("memory_mb", 0)
        if memory_mb > self.thresholds["memory_high_mb"]:
            alerts.append(
                {
                    "type": "HIGH_MEMORY_USAGE",
                    "severity": "WARNING" if memory_mb < 1500 else "CRITICAL",
                    "process": process_name,
                    "message": f"Process {process_name} using {memory_mb:.1f}MB memory",
                    "current_value": memory_mb,
                    "threshold": self.thresholds["memory_high_mb"],
                    "timestamp": datetime.utcnow().isoformat(),
                }
            )

        # CPU usage alert
        cpu = process_data.get("cpu", 0)
        if cpu > self.thresholds["cpu_high"]:
            alerts.append(
                {
                    "type": "HIGH_CPU_USAGE",
                    "severity": "WARNING",
                    "process": process_name,
                    "message": f"Process {process_name} using {cpu:.1f}% CPU",
                    "current_value": cpu,
                    "threshold": self.thresholds["cpu_high"],
                    "timestamp": datetime.utcnow().isoformat(),
                }
            )

        # Health score alert
        health_score = process_data.get("health_score", 100)
        if health_score < self.thresholds["health_score_low"]:
            alerts.append(
                {
                    "type": "LOW_HEALTH_SCORE",
                    "severity": "WARNING" if health_score > 40 else "CRITICAL",
                    "process": process_name,
                    "message": f"Process {process_name} health score: {health_score:.1f}%",
                    "current_value": health_score,
                    "threshold": self.thresholds["health_score_low"],
                    "timestamp": datetime.utcnow().isoformat(),
                }
            )

        # Process status alert
        if process_data.get("status") != "online":
            alerts.append(
                {
                    "type": "PROCESS_DOWN",
                    "severity": "CRITICAL",
                    "process": process_name,
                    "message": f"Process {process_name} is {process_data.get('status', 'unknown')}",
                    "current_value": process_data.get("status"),
                    "threshold": "online",
                    "timestamp": datetime.utcnow().isoformat(),
                }
            )

        # Unstable restarts alert
        unstable_restarts = process_data.get("unstable_restarts", 0)
        if unstable_restarts > 5:
            alerts.append(
                {
                    "type": "UNSTABLE_RESTARTS",
                    "severity": "WARNING",
                    "process": process_name,
                    "message": f"Process {process_name} has {unstable_restarts} unstable restarts",
                    "current_value": unstable_restarts,
                    "threshold": 5,
                    "timestamp": datetime.utcnow().isoformat(),
                }
            )

        return alerts

    def send_process_alert(self, alert: Dict[str, Any]) -> None:
        """Send process alert through available channels"""
        self.alert_history.append(alert)

        # Keep only last 100 alerts
        if len(self.alert_history) > 100:
            self.alert_history = self.alert_history[-100:]

        # Log alert
        logging.warning(f"PM2 Alert: {alert['type']} - {alert['message']}")


class PM2MetricsCollector:
    """PM2 metrics collection with trend analysis"""

    def __init__(self):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.metrics_history = []

    def collect_real_time_metrics(self) -> Dict[str, Any]:
        """Collect real-time PM2 metrics"""
        monitor = PM2Monitor()
        processes = monitor.get_process_list()

        # Aggregate metrics
        total_processes = len(processes)
        online_processes = sum(1 for p in processes if p.get("status") == "online")
        stopped_processes = sum(1 for p in processes if p.get("status") == "stopped")
        errored_processes = sum(1 for p in processes if p.get("status") == "errored")

        total_memory = sum(p.get("memory_mb", 0) for p in processes)
        total_cpu = sum(p.get("cpu", 0) for p in processes)
        total_restarts = sum(p.get("restarts", 0) for p in processes)

        avg_health_score = (
            sum(p.get("health_score", 0) for p in processes) / total_processes
            if total_processes > 0
            else 0
        )

        metrics = {
            "timestamp": datetime.utcnow().isoformat(),
            "total_processes": total_processes,
            "online_processes": online_processes,
            "stopped_processes": stopped_processes,
            "errored_processes": errored_processes,
            "total_memory_mb": total_memory,
            "total_cpu_percent": total_cpu,
            "total_restarts": total_restarts,
            "average_health_score": avg_health_score,
            "uptime_ratio": (online_processes / total_processes) * 100
            if total_processes > 0
            else 0,
            "processes": processes,
        }

        # Store in history for trend analysis
        self.metrics_history.append(metrics)
        if len(self.metrics_history) > 1000:  # Keep last 1000 samples
            self.metrics_history = self.metrics_history[-1000:]

        return metrics

    def collect_historical_metrics(self, hours: int = 24) -> List[Dict[str, Any]]:
        """Collect historical metrics (from stored data)"""
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)

        historical_metrics = []
        for metrics in self.metrics_history:
            metrics_time = datetime.fromisoformat(metrics["timestamp"])
            if metrics_time >= cutoff_time:
                historical_metrics.append(metrics)

        return historical_metrics

    def get_performance_trends(self) -> Dict[str, Any]:
        """Analyze performance trends"""
        if len(self.metrics_history) < 10:
            return {
                "status": "insufficient_data",
                "message": "Need more data points for trend analysis",
            }

        recent_metrics = self.metrics_history[-10:]  # Last 10 samples
        older_metrics = (
            self.metrics_history[-20:-10] if len(self.metrics_history) >= 20 else []
        )

        trends = {}

        # Memory trend
        recent_memory = [m["total_memory_mb"] for m in recent_metrics]
        if older_metrics:
            older_memory = [m["total_memory_mb"] for m in older_metrics]
            memory_change = (sum(recent_memory) / len(recent_memory)) - (
                sum(older_memory) / len(older_memory)
            )
            trends["memory_trend"] = (
                "increasing"
                if memory_change > 10
                else "decreasing"
                if memory_change < -10
                else "stable"
            )
        else:
            trends["memory_trend"] = "stable"

        # CPU trend
        recent_cpu = [m["total_cpu_percent"] for m in recent_metrics]
        if older_metrics:
            older_cpu = [m["total_cpu_percent"] for m in older_metrics]
            cpu_change = (sum(recent_cpu) / len(recent_cpu)) - (
                sum(older_cpu) / len(older_cpu)
            )
            trends["cpu_trend"] = (
                "increasing"
                if cpu_change > 5
                else "decreasing"
                if cpu_change < -5
                else "stable"
            )
        else:
            trends["cpu_trend"] = "stable"

        # Health trend
        recent_health = [m["average_health_score"] for m in recent_metrics]
        if older_metrics:
            older_health = [m["average_health_score"] for m in older_metrics]
            health_change = (sum(recent_health) / len(recent_health)) - (
                sum(older_health) / len(older_health)
            )
            trends["health_trend"] = (
                "improving"
                if health_change > 2
                else "declining"
                if health_change < -2
                else "stable"
            )
        else:
            trends["health_trend"] = "stable"

        # Process stability
        recent_restarts = [m["total_restarts"] for m in recent_metrics]
        if len(recent_restarts) > 1:
            restart_increase = recent_restarts[-1] - recent_restarts[0]
            trends["stability_trend"] = (
                "degrading" if restart_increase > 3 else "stable"
            )
        else:
            trends["stability_trend"] = "stable"

        return {
            "status": "success",
            "trends": trends,
            "sample_count": len(self.metrics_history),
            "analysis_timestamp": datetime.utcnow().isoformat(),
        }


class PM2EnterpriseIntegration:
    """Main PM2 enterprise integration class"""

    def __init__(self):
        self.monitor = PM2Monitor()
        self.alert_manager = PM2AlertManager()
        self.metrics_collector = PM2MetricsCollector()

        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.config_path = self.base_path / "configs/pm2_enterprise.json"

        self._load_configuration()

    def _load_configuration(self):
        """Load PM2 enterprise configuration"""
        default_config = {
            "monitoring": {
                "collection_interval": 30,
                "alert_check_interval": 60,
                "health_check_interval": 120,
            },
            "thresholds": {
                "memory_high_mb": 1000,
                "cpu_high": 80.0,
                "health_score_low": 60.0,
            },
            "alerts": {"enabled": True, "channels": ["log", "console"]},
            "auto_restart": {
                "enabled": True,
                "max_attempts": 3,
                "health_threshold": 40.0,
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

    async def run_enterprise_monitoring(self, duration_minutes: int = 60):
        """Run enterprise PM2 monitoring"""
        print("🚀 STARTING PM2 ENTERPRISE MONITORING")
        print("=" * 60)
        print(f"Duration: {duration_minutes} minutes")
        print("Features: Real-time metrics, Health monitoring, Auto-restart")

        start_time = datetime.utcnow()
        end_time = start_time + timedelta(minutes=duration_minutes)

        collection_interval = self.config["monitoring"]["collection_interval"]
        alert_check_interval = self.config["monitoring"]["alert_check_interval"]

        last_alert_check = start_time
        metrics_collected = 0
        alerts_generated = 0

        try:
            while datetime.utcnow() < end_time:
                # Collect real-time metrics
                metrics = self.metrics_collector.collect_real_time_metrics()
                metrics_collected += 1

                # Display current status
                print(f"\n📊 PM2 STATUS ({datetime.now().strftime('%H:%M:%S')})")
                print(
                    f"Online: {metrics['online_processes']}/{metrics['total_processes']} | "
                    + f"Memory: {metrics['total_memory_mb']:.1f}MB | "
                    + f"CPU: {metrics['total_cpu_percent']:.1f}% | "
                    + f"Health: {metrics['average_health_score']:.1f}%"
                )

                # Check alerts periodically
                if (
                    datetime.utcnow() - last_alert_check
                ).total_seconds() >= alert_check_interval:
                    print("🔍 Checking process health...")

                    for process in metrics["processes"]:
                        alerts = self.alert_manager.check_process_health(process)

                        for alert in alerts:
                            self.alert_manager.send_process_alert(alert)
                            alerts_generated += 1

                            print(f"⚠️  {alert['type']}: {alert['message']}")

                            # Auto-restart if configured and conditions met
                            if (
                                self.config["auto_restart"]["enabled"]
                                and alert["type"] == "LOW_HEALTH_SCORE"
                                and alert["current_value"]
                                < self.config["auto_restart"]["health_threshold"]
                            ):
                                print(
                                    f"🔄 Auto-restarting unhealthy process: {alert['process']}"
                                )
                                success = self.monitor.restart_process(alert["process"])
                                if success:
                                    print(
                                        f"✅ Process {alert['process']} restarted successfully"
                                    )
                                else:
                                    print(
                                        f"❌ Failed to restart process {alert['process']}"
                                    )

                    last_alert_check = datetime.utcnow()

                await asyncio.sleep(collection_interval)

        except KeyboardInterrupt:
            print("\n🛑 PM2 enterprise monitoring stopped")

        # Generate summary report
        total_duration = (datetime.utcnow() - start_time).total_seconds() / 60
        trends = self.metrics_collector.get_performance_trends()

        print("\n" + "=" * 60)
        print("📊 PM2 ENTERPRISE MONITORING SUMMARY")
        print("=" * 60)
        print(f"⏱️  Duration: {total_duration:.1f} minutes")
        print(f"📈 Metrics collected: {metrics_collected}")
        print(f"🔔 Alerts generated: {alerts_generated}")

        if trends["status"] == "success":
            print("\n📈 Performance Trends:")
            for metric, trend in trends["trends"].items():
                print(f"  {metric}: {trend}")

        return {
            "duration_minutes": total_duration,
            "metrics_collected": metrics_collected,
            "alerts_generated": alerts_generated,
            "trends": trends,
            "final_metrics": self.metrics_collector.collect_real_time_metrics(),
        }

    def display_dashboard(self):
        """Display PM2 enterprise dashboard"""
        metrics = self.metrics_collector.collect_real_time_metrics()
        trends = self.metrics_collector.get_performance_trends()

        print("\033[2J\033[H")  # Clear screen
        print("🔧 PM2 ENTERPRISE DASHBOARD")
        print("=" * 80)
        print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 80)

        # Overall status
        print(f"📊 OVERVIEW")
        print(f"Total Processes: {metrics['total_processes']}")
        print(
            f"Online: {metrics['online_processes']} | Stopped: {metrics['stopped_processes']} | Errored: {metrics['errored_processes']}"
        )
        print(f"Uptime Ratio: {metrics['uptime_ratio']:.1f}%")
        print(f"Total Memory: {metrics['total_memory_mb']:.1f}MB")
        print(f"Total CPU: {metrics['total_cpu_percent']:.1f}%")
        print(f"Average Health: {metrics['average_health_score']:.1f}%")

        # Process details
        print(f"\n📋 PROCESS DETAILS")
        print("-" * 80)
        print(
            f"{'ID':<3} {'Name':<20} {'Status':<10} {'Memory':<10} {'CPU':<6} {'Health':<7} {'Restarts'}"
        )
        print("-" * 80)

        for proc in metrics["processes"][:10]:  # Show top 10 processes
            status_icon = (
                "🟢"
                if proc["status"] == "online"
                else "🔴"
                if proc["status"] == "errored"
                else "🟡"
            )
            print(
                f"{proc['id']:<3} {proc['name'][:18]:<20} {status_icon}{proc['status']:<9} "
                + f"{proc['memory_mb']:.1f}MB   {proc['cpu']:.1f}%  {proc['health_score']:.1f}%  {proc['restarts']}"
            )

        # Trends
        if trends["status"] == "success":
            print(f"\n📈 TRENDS")
            print("-" * 40)
            for metric, trend in trends["trends"].items():
                trend_icon = {
                    "increasing": "📈",
                    "decreasing": "📉",
                    "stable": "➡️",
                    "improving": "📈",
                    "declining": "📉",
                    "degrading": "📉",
                }.get(trend, "📊")
                print(f"{trend_icon} {metric.replace('_', ' ').title()}: {trend}")


async def main():
    """Main PM2 enterprise integration execution"""
    import sys

    integration = PM2EnterpriseIntegration()

    if len(sys.argv) > 1:
        command = sys.argv[1]

        if command == "--dashboard":
            while True:
                try:
                    integration.display_dashboard()
                    await asyncio.sleep(3)
                except KeyboardInterrupt:
                    break

        elif command == "--status":
            metrics = integration.metrics_collector.collect_real_time_metrics()
            print(json.dumps(metrics, indent=2))

        elif command == "--trends":
            trends = integration.metrics_collector.get_performance_trends()
            print(json.dumps(trends, indent=2))

        else:
            try:
                duration = int(command)
                await integration.run_enterprise_monitoring(duration)
            except ValueError:
                print(
                    "Usage: pm2_enterprise_integration.py [minutes|--dashboard|--status|--trends]"
                )
    else:
        # Default: run monitoring for 30 minutes
        await integration.run_enterprise_monitoring(30)


if __name__ == "__main__":
    asyncio.run(main())
