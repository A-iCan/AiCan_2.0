#!/usr/bin/env python3
"""
AiCan Enterprise Metrics Exporter
Prometheus-compatible metrics endpoint for SRE observability
"""

import asyncio
import json
import logging
import time
from datetime import datetime

import psutil
from aiohttp import ClientSession, web

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("metrics_exporter")


class MetricsExporter:
    def __init__(self, port=9091):
        self.port = port
        self.start_time = time.time()

    async def get_system_metrics(self):
        """Get system metrics in Prometheus format"""
        cpu_percent = psutil.cpu_percent(interval=0.1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        load_avg = psutil.getloadavg()

        return {
            "aican_cpu_usage_percent": cpu_percent,
            "aican_memory_usage_percent": memory.percent,
            "aican_memory_total_bytes": memory.total,
            "aican_memory_used_bytes": memory.used,
            "aican_disk_usage_percent": (disk.used / disk.total) * 100,
            "aican_disk_total_bytes": disk.total,
            "aican_disk_used_bytes": disk.used,
            "aican_load_1m": load_avg[0],
            "aican_load_5m": load_avg[1],
            "aican_load_15m": load_avg[2],
            "aican_process_count": len(psutil.pids()),
        }

    async def get_agent_metrics(self):
        """Get autonomous agent health metrics"""
        agents = {
            "code-quality-researcher": 8102,
            "workflow-manager": 8103,
            "general-purpose": 8104,
            "email-triage-assessor": 8105,
            "notion-integration": 8106,
        }

        metrics = {}
        healthy_agents = 0

        async with ClientSession() as session:
            for agent_name, port in agents.items():
                try:
                    async with session.get(
                        f"http://localhost:{port}/health", timeout=2
                    ) as resp:
                        if resp.status == 200:
                            healthy_agents += 1
                            metrics[
                                f'aican_agent_health{{agent_name="{agent_name}"}}'
                            ] = 1
                        else:
                            metrics[
                                f'aican_agent_health{{agent_name="{agent_name}"}}'
                            ] = 0
                except:
                    metrics[f'aican_agent_health{{agent_name="{agent_name}"}}'] = 0

        metrics["aican_agent_healthy_total"] = healthy_agents
        return metrics

    async def get_pm2_metrics(self):
        """Get PM2 process metrics"""
        try:
            import subprocess

            result = subprocess.run(["pm2", "jlist"], capture_output=True, text=True)
            if result.returncode == 0:
                processes = json.loads(result.stdout)
                online = sum(
                    1
                    for p in processes
                    if p.get("pm2_env", {}).get("status") == "online"
                )
                stopped = sum(
                    1
                    for p in processes
                    if p.get("pm2_env", {}).get("status") == "stopped"
                )
                errored = sum(
                    1
                    for p in processes
                    if p.get("pm2_env", {}).get("status") == "errored"
                )
                total = len(processes)

                return {
                    "aican_pm2_processes_online": online,
                    "aican_pm2_processes_stopped": stopped,
                    "aican_pm2_processes_errored": errored,
                    "aican_pm2_processes_total": total,
                    "aican_pm2_availability_percent": (online / total * 100)
                    if total > 0
                    else 0,
                }
        except Exception as e:
            logger.error(f"Failed to get PM2 metrics: {e}")

        return {
            "aican_pm2_processes_online": 0,
            "aican_pm2_processes_stopped": 0,
            "aican_pm2_processes_errored": 0,
            "aican_pm2_processes_total": 0,
            "aican_pm2_availability_percent": 0,
        }

    async def get_synergy_metrics(self):
        """Get Synergy component health metrics"""
        synergy_components = {
            "hub": 8201,
            "collab": 8202,
            "sidecar-1": 8203,
            "sidecar-2": 8204,
        }

        metrics = {}
        healthy_components = 0

        async with ClientSession() as session:
            for component_name, port in synergy_components.items():
                try:
                    async with session.get(
                        f"http://localhost:{port}/health", timeout=2
                    ) as resp:
                        if resp.status == 200:
                            healthy_components += 1
                            metrics[
                                f'aican_synergy_health{{component="{component_name}"}}'
                            ] = 1
                        else:
                            metrics[
                                f'aican_synergy_health{{component="{component_name}"}}'
                            ] = 0
                except:
                    metrics[f'aican_synergy_health{{component="{component_name}"}}'] = 0

        metrics["aican_synergy_healthy_components"] = healthy_components
        return metrics

    def calculate_health_score(
        self, system_metrics, agent_metrics, pm2_metrics, synergy_metrics
    ):
        """Calculate overall system health score"""
        score = 100

        # CPU penalty
        if system_metrics["aican_cpu_usage_percent"] > 90:
            score -= 20
        elif system_metrics["aican_cpu_usage_percent"] > 80:
            score -= 10
        elif system_metrics["aican_cpu_usage_percent"] > 70:
            score -= 5

        # Memory penalty
        if system_metrics["aican_memory_usage_percent"] > 95:
            score -= 20
        elif system_metrics["aican_memory_usage_percent"] > 85:
            score -= 10
        elif system_metrics["aican_memory_usage_percent"] > 75:
            score -= 5

        # Agent health bonus/penalty
        agent_health_ratio = agent_metrics["aican_agent_healthy_total"] / 5
        if agent_health_ratio < 0.8:
            score -= 15
        elif agent_health_ratio < 1.0:
            score -= 5

        # PM2 availability impact
        pm2_availability = pm2_metrics["aican_pm2_availability_percent"]
        if pm2_availability < 50:
            score -= 15
        elif pm2_availability < 70:
            score -= 10
        elif pm2_availability < 90:
            score -= 5

        return max(0, min(100, score))

    async def metrics_handler(self, request):
        """Prometheus metrics endpoint"""
        try:
            # Gather all metrics
            system_metrics = await self.get_system_metrics()
            agent_metrics = await self.get_agent_metrics()
            pm2_metrics = await self.get_pm2_metrics()
            synergy_metrics = await self.get_synergy_metrics()

            # Calculate health score
            health_score = self.calculate_health_score(
                system_metrics, agent_metrics, pm2_metrics, synergy_metrics
            )

            # Combine all metrics
            all_metrics = {
                **system_metrics,
                **agent_metrics,
                **pm2_metrics,
                **synergy_metrics,
            }
            all_metrics["aican_health_score"] = health_score
            all_metrics["aican_uptime_seconds"] = time.time() - self.start_time

            # Format as Prometheus metrics
            metrics_lines = []
            for metric_name, value in all_metrics.items():
                if "{" in metric_name:  # Handle labeled metrics
                    metrics_lines.append(f"{metric_name} {value}")
                else:
                    metrics_lines.append(f"{metric_name} {value}")

            # Add metadata
            metrics_text = (
                "# HELP aican_health_score Overall system health percentage\n"
            )
            metrics_text += "# TYPE aican_health_score gauge\n"
            metrics_text += "\n".join(metrics_lines)

            return web.Response(text=metrics_text, content_type="text/plain")

        except Exception as e:
            logger.error(f"Error generating metrics: {e}")
            return web.Response(text=f"# Error generating metrics: {e}", status=500)

    async def health_handler(self, request):
        """Health check endpoint"""
        return web.json_response(
            {
                "status": "healthy",
                "timestamp": datetime.now().isoformat(),
                "uptime_seconds": time.time() - self.start_time,
            }
        )

    async def start_server(self):
        """Start the metrics server"""
        app = web.Application()
        app.router.add_get("/metrics", self.metrics_handler)
        app.router.add_get("/health", self.health_handler)

        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, "localhost", self.port)

        logger.info(f"🚀 AiCan Metrics Exporter starting on port {self.port}")
        logger.info(f"📊 Prometheus metrics: http://localhost:{self.port}/metrics")
        logger.info(f"🏥 Health check: http://localhost:{self.port}/health")

        await site.start()

        # Keep running
        while True:
            await asyncio.sleep(30)
            logger.info(
                f"📈 Metrics exporter healthy - {datetime.now().strftime('%H:%M:%S')}"
            )


if __name__ == "__main__":
    exporter = MetricsExporter(port=9091)
    asyncio.run(exporter.start_server())
