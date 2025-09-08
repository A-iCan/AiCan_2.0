#!/usr/bin/env python3
"""
Production Health Check Service
Monitors all system components and provides real-time status
"""

import asyncio
import json
import logging
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import aiohttp
import psutil


class ProductionHealthMonitor:
    """Comprehensive health monitoring for production AiCan system"""

    def __init__(self, config_path: str = None):
        self.config_path = config_path or "/app/config/monitoring.json"
        self.health_data = {
            "system": {},
            "services": {},
            "agents": {},
            "databases": {},
            "external_apis": {},
            "overall_status": "UNKNOWN",
            "last_check": None,
            "uptime": 0,
        }
        self.start_time = time.time()
        self.setup_logging()

    def setup_logging(self):
        """Configure production logging"""
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            handlers=[
                logging.FileHandler("/app/logs/health-monitor.log"),
                logging.StreamHandler(),
            ],
        )
        self.logger = logging.getLogger(__name__)

    async def check_system_resources(self) -> Dict[str, Any]:
        """Monitor system resource utilization"""
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage("/")

            system_health = {
                "cpu_usage_percent": cpu_percent,
                "memory_total_gb": round(memory.total / (1024**3), 2),
                "memory_used_gb": round(memory.used / (1024**3), 2),
                "memory_percent": memory.percent,
                "disk_total_gb": round(disk.total / (1024**3), 2),
                "disk_used_gb": round(disk.used / (1024**3), 2),
                "disk_percent": round(disk.used / disk.total * 100, 2),
                "load_average": (
                    psutil.getloadavg() if hasattr(psutil, "getloadavg") else [0, 0, 0]
                ),
                "boot_time": psutil.boot_time(),
                "process_count": len(psutil.pids()),
            }

            # Health thresholds
            system_health["status"] = "HEALTHY"
            if cpu_percent > 85:
                system_health["status"] = "WARNING"
            if cpu_percent > 95 or memory.percent > 90 or disk.percent > 95:
                system_health["status"] = "CRITICAL"

            return system_health

        except Exception as e:
            self.logger.error(f"System resource check failed: {e}")
            return {"status": "ERROR", "error": str(e)}

    async def check_service_health(
        self, service_url: str, service_name: str
    ) -> Dict[str, Any]:
        """Check individual service health"""
        try:
            async with aiohttp.ClientSession() as session:
                start_time = time.time()
                async with session.get(
                    f"{service_url}/health", timeout=aiohttp.ClientTimeout(total=10)
                ) as response:
                    response_time = time.time() - start_time

                    if response.status == 200:
                        data = await response.json()
                        return {
                            "name": service_name,
                            "status": "HEALTHY",
                            "response_time_ms": round(response_time * 1000, 2),
                            "http_status": response.status,
                            "details": data,
                        }
                    else:
                        return {
                            "name": service_name,
                            "status": "UNHEALTHY",
                            "response_time_ms": round(response_time * 1000, 2),
                            "http_status": response.status,
                            "error": f"HTTP {response.status}",
                        }

        except asyncio.TimeoutError:
            return {
                "name": service_name,
                "status": "TIMEOUT",
                "error": "Request timed out after 10 seconds",
            }
        except Exception as e:
            return {"name": service_name, "status": "ERROR", "error": str(e)}

    async def check_database_health(self) -> Dict[str, Any]:
        """Check database connectivity and performance"""
        db_checks = {}

        # PostgreSQL check
        try:
            result = subprocess.run(
                ["pg_isready", "-h", "postgres", "-U", "aican", "-d", "aican_prod"],
                capture_output=True,
                text=True,
                timeout=5,
            )

            db_checks["postgresql"] = {
                "status": "HEALTHY" if result.returncode == 0 else "UNHEALTHY",
                "response_time_ms": 0,  # pg_isready doesn't provide timing
                "details": (
                    result.stdout.strip() if result.stdout else result.stderr.strip()
                ),
            }
        except Exception as e:
            db_checks["postgresql"] = {"status": "ERROR", "error": str(e)}

        # Redis check
        try:
            result = subprocess.run(
                ["redis-cli", "-h", "redis", "ping"],
                capture_output=True,
                text=True,
                timeout=5,
            )

            db_checks["redis"] = {
                "status": "HEALTHY" if result.stdout.strip() == "PONG" else "UNHEALTHY",
                "response_time_ms": 0,
                "details": result.stdout.strip(),
            }
        except Exception as e:
            db_checks["redis"] = {"status": "ERROR", "error": str(e)}

        return db_checks

    async def check_agent_processes(self) -> Dict[str, Any]:
        """Monitor AI agent processes"""
        agent_status = {}

        # Check for running agent processes
        expected_agents = [
            "tu_agent",
            "email_agent",
            "deployment_agent",
            "n8n_automation_agent",
            "notion_integration_agent",
        ]

        for agent_name in expected_agents:
            try:
                # Check if process is running
                result = subprocess.run(
                    ["pgrep", "-f", agent_name], capture_output=True, text=True
                )

                if result.returncode == 0:
                    pids = (
                        result.stdout.strip().split("\n")
                        if result.stdout.strip()
                        else []
                    )
                    agent_status[agent_name] = {
                        "status": "RUNNING",
                        "process_count": len(pids),
                        "pids": pids,
                    }
                else:
                    agent_status[agent_name] = {
                        "status": "NOT_RUNNING",
                        "process_count": 0,
                        "pids": [],
                    }
            except Exception as e:
                agent_status[agent_name] = {"status": "ERROR", "error": str(e)}

        return agent_status

    async def check_external_apis(self) -> Dict[str, Any]:
        """Test external API connectivity"""
        external_checks = {}

        # Test APIs (using httpbin for example)
        test_endpoints = {
            "internet_connectivity": "https://httpbin.org/get",
            "dns_resolution": "https://1.1.1.1/dns-query",
        }

        for name, url in test_endpoints.items():
            try:
                async with aiohttp.ClientSession() as session:
                    start_time = time.time()
                    async with session.get(
                        url, timeout=aiohttp.ClientTimeout(total=5)
                    ) as response:
                        response_time = time.time() - start_time

                        external_checks[name] = {
                            "status": (
                                "HEALTHY" if response.status == 200 else "UNHEALTHY"
                            ),
                            "response_time_ms": round(response_time * 1000, 2),
                            "http_status": response.status,
                        }
            except Exception as e:
                external_checks[name] = {"status": "ERROR", "error": str(e)}

        return external_checks

    async def run_comprehensive_health_check(self) -> Dict[str, Any]:
        """Execute all health checks and compile results"""
        check_start = time.time()
        self.logger.info("Starting comprehensive health check...")

        # Run all checks concurrently
        system_task = self.check_system_resources()
        database_task = self.check_database_health()
        agent_task = self.check_agent_processes()
        external_task = self.check_external_apis()

        # Service health checks
        service_tasks = [
            self.check_service_health("http://localhost:8080", "aican_core"),
            self.check_service_health("http://localhost:9090", "metrics"),
            self.check_service_health("http://localhost:3000", "grafana"),
        ]

        # Wait for all checks to complete
        results = await asyncio.gather(
            system_task,
            database_task,
            agent_task,
            external_task,
            *service_tasks,
            return_exceptions=True,
        )

        # Compile results
        self.health_data.update(
            {
                "system": (
                    results[0]
                    if not isinstance(results[0], Exception)
                    else {"status": "ERROR", "error": str(results[0])}
                ),
                "databases": (
                    results[1]
                    if not isinstance(results[1], Exception)
                    else {"status": "ERROR", "error": str(results[1])}
                ),
                "agents": (
                    results[2]
                    if not isinstance(results[2], Exception)
                    else {"status": "ERROR", "error": str(results[2])}
                ),
                "external_apis": (
                    results[3]
                    if not isinstance(results[3], Exception)
                    else {"status": "ERROR", "error": str(results[3])}
                ),
                "services": {
                    service["name"]: service
                    for service in results[4:]
                    if not isinstance(service, Exception)
                },
                "last_check": datetime.now(timezone.utc).isoformat(),
                "check_duration_seconds": round(time.time() - check_start, 2),
                "uptime_seconds": round(time.time() - self.start_time, 2),
            }
        )

        # Determine overall status
        self.health_data["overall_status"] = self._calculate_overall_status()

        self.logger.info(
            f"Health check completed in {self.health_data['check_duration_seconds']}s - Status: {self.health_data['overall_status']}"
        )

        return self.health_data

    def _calculate_overall_status(self) -> str:
        """Calculate overall system health status"""
        critical_count = 0
        warning_count = 0
        error_count = 0

        # Check system resources
        if self.health_data["system"].get("status") == "CRITICAL":
            critical_count += 1
        elif self.health_data["system"].get("status") == "WARNING":
            warning_count += 1
        elif self.health_data["system"].get("status") == "ERROR":
            error_count += 1

        # Check databases
        for db_name, db_status in self.health_data["databases"].items():
            if db_status.get("status") in ["UNHEALTHY", "ERROR"]:
                critical_count += 1

        # Check core services
        core_services = ["aican_core"]
        for service_name, service_data in self.health_data["services"].items():
            if (
                service_name in core_services
                and service_data.get("status") != "HEALTHY"
            ):
                critical_count += 1
            elif service_data.get("status") != "HEALTHY":
                warning_count += 1

        # Check critical agents
        critical_agents = ["tu_agent"]
        for agent_name, agent_data in self.health_data["agents"].items():
            if agent_name in critical_agents and agent_data.get("status") != "RUNNING":
                critical_count += 1
            elif agent_data.get("status") != "RUNNING":
                warning_count += 1

        # Determine overall status
        if critical_count > 0:
            return "CRITICAL"
        elif error_count > 0:
            return "ERROR"
        elif warning_count > 0:
            return "WARNING"
        else:
            return "HEALTHY"

    async def save_health_report(self, filepath: str = None):
        """Save health report to file"""
        if not filepath:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filepath = f"/app/logs/health_report_{timestamp}.json"

        Path(filepath).parent.mkdir(parents=True, exist_ok=True)

        with open(filepath, "w") as f:
            json.dump(self.health_data, f, indent=2, default=str)

        self.logger.info(f"Health report saved to {filepath}")

    async def start_continuous_monitoring(self, interval_seconds: int = 60):
        """Start continuous health monitoring"""
        self.logger.info(
            f"Starting continuous health monitoring (interval: {interval_seconds}s)"
        )

        while True:
            try:
                await self.run_comprehensive_health_check()
                await self.save_health_report("/app/logs/latest_health_report.json")

                # Log critical issues
                if self.health_data["overall_status"] in ["CRITICAL", "ERROR"]:
                    self.logger.error(
                        f"ALERT: System status is {self.health_data['overall_status']}"
                    )

                await asyncio.sleep(interval_seconds)

            except Exception as e:
                self.logger.error(f"Health monitoring error: {e}")
                await asyncio.sleep(30)  # Shorter interval on error


async def main():
    """Main entry point for health monitoring service"""
    monitor = ProductionHealthMonitor()

    # Run initial health check
    await monitor.run_comprehensive_health_check()
    await monitor.save_health_report()

    print(
        f"Initial health check completed - Status: {monitor.health_data['overall_status']}"
    )
    print(json.dumps(monitor.health_data, indent=2, default=str))

    # Start continuous monitoring
    await monitor.start_continuous_monitoring()


if __name__ == "__main__":
    asyncio.run(main())
