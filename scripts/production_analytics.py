#!/usr/bin/env python3
"""
Production Analytics and Logging System
Comprehensive logging, metrics collection, and real-time analytics
"""

import json
import logging
import asyncio
import psutil
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Any
import requests
import sqlite3
import threading


class ProductionAnalytics:
    def __init__(self):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.logs_dir = self.base_path / "logs" / "analytics"
        self.logs_dir.mkdir(parents=True, exist_ok=True)

        # Setup structured logging
        self.setup_logging()

        # Initialize metrics database
        self.init_metrics_db()

        # Service endpoints
        self.services = {
            "workflow": "http://localhost:8000",
            "orchestrator": "http://localhost:8001",
            "webhook": "http://localhost:8080",
        }

        self.running = False
        self.metrics_thread = None

    def setup_logging(self):
        """Configure structured logging"""
        log_format = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s - correlation_id:%(correlation_id)s",
            defaults={"correlation_id": "N/A"},
        )

        # Main analytics logger
        self.logger = logging.getLogger("ProductionAnalytics")
        self.logger.setLevel(logging.INFO)

        # File handler
        file_handler = logging.FileHandler(self.logs_dir / "analytics.log")
        file_handler.setFormatter(log_format)
        self.logger.addHandler(file_handler)

        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(log_format)
        self.logger.addHandler(console_handler)

    def init_metrics_db(self):
        """Initialize SQLite metrics database"""
        self.db_path = self.logs_dir / "metrics.db"

        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS system_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    cpu_percent REAL,
                    memory_percent REAL,
                    memory_used_gb REAL,
                    disk_percent REAL,
                    disk_used_gb REAL,
                    python_processes INTEGER,
                    active_connections INTEGER
                )
            """
            )

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS service_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    service_name TEXT,
                    status TEXT,
                    response_time_ms INTEGER,
                    uptime_seconds REAL,
                    error_message TEXT
                )
            """
            )

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS workflow_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    workflow_id TEXT,
                    workflow_name TEXT,
                    status TEXT,
                    execution_time_ms INTEGER,
                    tools_used INTEGER,
                    success BOOLEAN
                )
            """
            )

            conn.commit()

    def collect_system_metrics(self) -> Dict[str, Any]:
        """Collect comprehensive system metrics"""
        try:
            # CPU and Memory
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage("/")

            # Process count
            python_processes = len(
                [p for p in psutil.process_iter() if "python" in p.name().lower()]
            )

            # Network connections
            connections = len(psutil.net_connections())

            metrics = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "cpu_percent": cpu_percent,
                "memory": {
                    "percent": memory.percent,
                    "used_gb": round(memory.used / (1024**3), 2),
                    "available_gb": round(memory.available / (1024**3), 2),
                    "total_gb": round(memory.total / (1024**3), 2),
                },
                "disk": {
                    "percent": round((disk.used / disk.total) * 100, 2),
                    "used_gb": round(disk.used / (1024**3), 2),
                    "free_gb": round(disk.free / (1024**3), 2),
                    "total_gb": round(disk.total / (1024**3), 2),
                },
                "processes": {
                    "python_processes": python_processes,
                    "total_processes": len(list(psutil.process_iter())),
                },
                "network": {"active_connections": connections},
            }

            # Store in database
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO system_metrics 
                    (cpu_percent, memory_percent, memory_used_gb, disk_percent, 
                     disk_used_gb, python_processes, active_connections)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                    (
                        cpu_percent,
                        memory.percent,
                        metrics["memory"]["used_gb"],
                        metrics["disk"]["percent"],
                        metrics["disk"]["used_gb"],
                        python_processes,
                        connections,
                    ),
                )

            return metrics

        except Exception as e:
            self.logger.error(f"Error collecting system metrics: {e}")
            return {}

    def check_service_health(self, service_name: str, url: str) -> Dict[str, Any]:
        """Check individual service health and performance"""
        start_time = time.time()

        try:
            response = requests.get(f"{url}/health", timeout=5)
            response_time = int((time.time() - start_time) * 1000)

            if response.status_code == 200:
                health_data = response.json()
                status = "healthy"
                uptime = health_data.get("uptime_seconds", 0)
                error_msg = None
            else:
                status = "unhealthy"
                uptime = 0
                error_msg = f"HTTP {response.status_code}"

        except Exception as e:
            response_time = int((time.time() - start_time) * 1000)
            status = "error"
            uptime = 0
            error_msg = str(e)

        # Store in database
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO service_metrics 
                (service_name, status, response_time_ms, uptime_seconds, error_message)
                VALUES (?, ?, ?, ?, ?)
            """,
                (service_name, status, response_time, uptime, error_msg),
            )

        return {
            "service": service_name,
            "status": status,
            "response_time_ms": response_time,
            "uptime_seconds": uptime,
            "error": error_msg,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    def monitor_workflow_execution(self) -> List[Dict[str, Any]]:
        """Monitor workflow execution metrics"""
        workflow_metrics = []

        try:
            # Get workflow status from the workflow server
            response = requests.get(f"{self.services['workflow']}/status", timeout=5)
            if response.status_code == 200:
                status_data = response.json()

                # Extract workflow metrics
                active_workflows = status_data.get("active_workflows", 0)
                tool_stats = status_data.get("tool_registry", {}).get("stats", {})

                metrics = {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "active_workflows": active_workflows,
                    "total_tools": tool_stats.get("total_registrations", 0),
                    "total_executions": tool_stats.get("total_executions", 0),
                    "success_rate": tool_stats.get("average_success_rate", 0.0),
                    "tools_by_status": tool_stats.get("tools_by_status", {}),
                }

                workflow_metrics.append(metrics)

        except Exception as e:
            self.logger.error(f"Error monitoring workflows: {e}")

        return workflow_metrics

    def generate_analytics_report(self) -> Dict[str, Any]:
        """Generate comprehensive analytics report"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # System metrics summary (last hour)
                system_summary = conn.execute(
                    """
                    SELECT 
                        AVG(cpu_percent) as avg_cpu,
                        MAX(cpu_percent) as max_cpu,
                        AVG(memory_percent) as avg_memory,
                        MAX(memory_percent) as max_memory,
                        AVG(python_processes) as avg_processes,
                        MAX(python_processes) as max_processes
                    FROM system_metrics 
                    WHERE timestamp > datetime('now', '-1 hour')
                """
                ).fetchone()

                # Service health summary
                service_summary = conn.execute(
                    """
                    SELECT 
                        service_name,
                        status,
                        AVG(response_time_ms) as avg_response_time,
                        COUNT(*) as check_count
                    FROM service_metrics 
                    WHERE timestamp > datetime('now', '-1 hour')
                    GROUP BY service_name, status
                    ORDER BY service_name
                """
                ).fetchall()

                # Recent alerts (high resource usage)
                alerts = []
                if system_summary and system_summary[1] > 90:  # max_cpu > 90%
                    alerts.append("High CPU usage detected")
                if system_summary and system_summary[3] > 90:  # max_memory > 90%
                    alerts.append("High memory usage detected")

                report = {
                    "report_timestamp": datetime.now(timezone.utc).isoformat(),
                    "period": "last_hour",
                    "system_performance": {
                        "avg_cpu_percent": round(system_summary[0] or 0, 2),
                        "max_cpu_percent": round(system_summary[1] or 0, 2),
                        "avg_memory_percent": round(system_summary[2] or 0, 2),
                        "max_memory_percent": round(system_summary[3] or 0, 2),
                        "avg_processes": round(system_summary[4] or 0, 2),
                        "max_processes": int(system_summary[5] or 0),
                    },
                    "service_health": {
                        "services": [
                            {
                                "name": row[0],
                                "status": row[1],
                                "avg_response_time_ms": round(row[2] or 0, 2),
                                "checks_performed": row[3],
                            }
                            for row in service_summary
                        ]
                    },
                    "alerts": alerts,
                    "recommendations": self.generate_recommendations(
                        system_summary, service_summary
                    ),
                }

                # Save report
                report_file = (
                    self.logs_dir
                    / f"analytics_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                )
                with open(report_file, "w") as f:
                    json.dump(report, f, indent=2)

                return report

        except Exception as e:
            self.logger.error(f"Error generating analytics report: {e}")
            return {}

    def generate_recommendations(self, system_summary, service_summary) -> List[str]:
        """Generate optimization recommendations based on metrics"""
        recommendations = []

        if system_summary:
            avg_cpu, max_cpu, avg_memory, max_memory = system_summary[:4]

            if avg_cpu and avg_cpu > 70:
                recommendations.append(
                    "Consider CPU optimization - average usage is high"
                )
            if max_cpu and max_cpu > 90:
                recommendations.append(
                    "CPU spikes detected - investigate high-load processes"
                )
            if avg_memory and avg_memory > 80:
                recommendations.append(
                    "Memory usage is consistently high - consider optimization"
                )
            if max_memory and max_memory > 95:
                recommendations.append(
                    "Critical memory usage detected - immediate attention needed"
                )

        # Service-specific recommendations
        service_issues = {}
        for row in service_summary:
            service_name, status, avg_response_time = row[0], row[1], row[2]
            if status != "healthy":
                service_issues[service_name] = status
            if avg_response_time and avg_response_time > 1000:
                recommendations.append(
                    f"{service_name} service has slow response times"
                )

        if service_issues:
            recommendations.append(
                f"Services need attention: {', '.join(service_issues.keys())}"
            )

        return recommendations

    def metrics_collection_loop(self):
        """Main metrics collection loop"""
        self.logger.info("Starting metrics collection loop")

        while self.running:
            try:
                # Collect system metrics
                system_metrics = self.collect_system_metrics()

                # Check service health
                service_health = {}
                for service_name, url in self.services.items():
                    health = self.check_service_health(service_name, url)
                    service_health[service_name] = health

                # Monitor workflows
                workflow_metrics = self.monitor_workflow_execution()

                # Log summary
                healthy_services = sum(
                    1 for h in service_health.values() if h["status"] == "healthy"
                )
                self.logger.info(
                    f"Metrics collected - CPU: {system_metrics.get('cpu_percent', 0):.1f}%, "
                    f"Memory: {system_metrics.get('memory', {}).get('percent', 0):.1f}%, "
                    f"Services: {healthy_services}/{len(self.services)} healthy",
                    extra={"correlation_id": f"metrics_{int(time.time())}"},
                )

                # Generate report every 10 minutes
                if int(time.time()) % 600 < 30:  # Close to 10-minute mark
                    report = self.generate_analytics_report()
                    if report:
                        self.logger.info(
                            "Analytics report generated",
                            extra={"correlation_id": f"report_{int(time.time())}"},
                        )

                # Wait before next collection
                time.sleep(30)  # Collect metrics every 30 seconds

            except Exception as e:
                self.logger.error(f"Error in metrics collection loop: {e}")
                time.sleep(60)  # Wait longer on error

    def start(self):
        """Start the analytics system"""
        if self.running:
            self.logger.warning("Analytics system is already running")
            return

        self.running = True
        self.metrics_thread = threading.Thread(target=self.metrics_collection_loop)
        self.metrics_thread.daemon = True
        self.metrics_thread.start()

        self.logger.info("Production Analytics System started")
        print("✅ Production Analytics System started")
        print(f"📊 Metrics database: {self.db_path}")
        print(f"📁 Analytics logs: {self.logs_dir}")

    def stop(self):
        """Stop the analytics system"""
        self.running = False
        if self.metrics_thread:
            self.metrics_thread.join(timeout=5)

        self.logger.info("Production Analytics System stopped")
        print("⏹️  Production Analytics System stopped")

    def get_current_status(self) -> Dict[str, Any]:
        """Get current system status"""
        system_metrics = self.collect_system_metrics()

        service_health = {}
        for service_name, url in self.services.items():
            health = self.check_service_health(service_name, url)
            service_health[service_name] = health

        return {
            "system_metrics": system_metrics,
            "service_health": service_health,
            "analytics_status": "running" if self.running else "stopped",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }


def main():
    """Main entry point"""
    analytics = ProductionAnalytics()

    try:
        # Start analytics system
        analytics.start()

        # Keep running
        while True:
            time.sleep(60)

    except KeyboardInterrupt:
        print("\n🛑 Shutting down analytics system...")
        analytics.stop()
    except Exception as e:
        print(f"❌ Error: {e}")
        analytics.stop()


if __name__ == "__main__":
    main()
