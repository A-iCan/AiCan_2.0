#!/usr/bin/env python3
"""
AiCan Prometheus Metrics Exporter
Exports enterprise health metrics to Prometheus for Grafana visualization
"""
import json
import logging
import subprocess
import time

import psutil
import requests
from prometheus_client import Counter, Gauge, Histogram, start_http_server

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("aican_metrics")

# Prometheus metrics
health_score_gauge = Gauge(
    "aican_health_score", "Overall system health score percentage"
)
active_agents_gauge = Gauge("aican_active_agents", "Number of active autonomous agents")
cpu_usage_gauge = Gauge("aican_cpu_usage", "CPU usage percentage")
memory_usage_gauge = Gauge("aican_memory_usage", "Memory usage percentage")
disk_usage_gauge = Gauge("aican_disk_usage", "Disk usage percentage")
pm2_processes_gauge = Gauge(
    "aican_pm2_processes", "Number of PM2 processes", ["status"]
)
agent_health_gauge = Gauge(
    "aican_agent_health", "Agent health status (1=healthy, 0=offline)", ["agent"]
)
response_time_histogram = Histogram(
    "aican_response_time_seconds", "Response time distribution"
)
error_counter = Counter("aican_errors_total", "Total number of errors", ["type"])


class AiCanMetricsExporter:
    def __init__(self):
        self.agents = [
            "general_purpose",
            "code_quality_researcher",
            "workflow_manager",
            "email_triage_assessor",
            "notion_integration",
        ]

    def get_system_metrics(self):
        """Collect system metrics"""
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage("/")

        return {
            "cpu_usage": cpu_percent,
            "memory_usage": memory.percent,
            "disk_usage": disk.percent,
        }

    def check_agent_health(self, agent_name, port):
        """Check individual agent health"""
        try:
            response = requests.get(f"http://localhost:{port}/health", timeout=2)
            if response.status_code == 200:
                return 1  # Healthy
        except:
            pass
        return 0  # Offline

    def get_pm2_status(self):
        """Get PM2 process status"""
        try:
            result = subprocess.run(
                ["pm2", "jlist"], capture_output=True, text=True, timeout=5
            )
            if result.returncode == 0:
                processes = json.loads(result.stdout)
                status_counts = {"online": 0, "stopped": 0, "errored": 0}

                for proc in processes:
                    status = proc.get("pm2_env", {}).get("status", "unknown")
                    if status in status_counts:
                        status_counts[status] += 1

                return status_counts
        except Exception as e:
            logger.warning(f"PM2 status check failed: {e}")

        return {"online": 0, "stopped": 0, "errored": 0}

    def calculate_health_score(self, system_metrics, agent_statuses, pm2_status):
        """Calculate overall health score"""
        score = 100

        # CPU penalty
        if system_metrics["cpu_usage"] > 90:
            score -= 20
        elif system_metrics["cpu_usage"] > 80:
            score -= 10

        # Memory penalty
        if system_metrics["memory_usage"] > 90:
            score -= 20
        elif system_metrics["memory_usage"] > 80:
            score -= 10

        # Agent health penalty
        offline_agents = sum(1 for status in agent_statuses.values() if status == 0)
        score -= offline_agents * 10

        # PM2 process penalty
        total_pm2 = sum(pm2_status.values())
        if total_pm2 > 0:
            healthy_ratio = pm2_status["online"] / total_pm2
            if healthy_ratio < 0.8:
                score -= (1 - healthy_ratio) * 20

        return max(0, min(100, score))

    def update_metrics(self):
        """Update all Prometheus metrics"""
        try:
            # System metrics
            system_metrics = self.get_system_metrics()
            cpu_usage_gauge.set(system_metrics["cpu_usage"])
            memory_usage_gauge.set(system_metrics["memory_usage"])
            disk_usage_gauge.set(system_metrics["disk_usage"])

            # Agent health checks
            agent_ports = {
                "general_purpose": 8104,
                "code_quality_researcher": 8102,
                "workflow_manager": 8103,
                "email_triage_assessor": 8105,
                "notion_integration": 8106,
            }

            agent_statuses = {}
            healthy_agents = 0

            for agent, port in agent_ports.items():
                status = self.check_agent_health(agent, port)
                agent_statuses[agent] = status
                agent_health_gauge.labels(agent=agent).set(status)
                if status == 1:
                    healthy_agents += 1

            active_agents_gauge.set(healthy_agents)

            # PM2 status
            pm2_status = self.get_pm2_status()
            for status, count in pm2_status.items():
                pm2_processes_gauge.labels(status=status).set(count)

            # Health score
            health_score = self.calculate_health_score(
                system_metrics, agent_statuses, pm2_status
            )
            health_score_gauge.set(health_score)

            logger.info(
                f"Metrics updated: Health={health_score:.1f}%, Agents={healthy_agents}/5, CPU={system_metrics['cpu_usage']:.1f}%"
            )

        except Exception as e:
            logger.error(f"Metrics update failed: {e}")
            error_counter.labels(type="metrics_update").inc()


def main():
    """Main metrics exporter loop"""
    exporter = AiCanMetricsExporter()

    # Start Prometheus HTTP server
    start_http_server(8000)
    logger.info("🚀 AiCan Metrics Exporter started on :8000")
    logger.info("📊 Metrics available at: http://localhost:8000/metrics")

    try:
        while True:
            exporter.update_metrics()
            time.sleep(10)  # Update every 10 seconds

    except KeyboardInterrupt:
        logger.info("🛑 Metrics exporter stopped")


if __name__ == "__main__":
    main()
