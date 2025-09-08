#!/usr/bin/env python3
"""
AiCan Automated Rollback System
Monitors system health and triggers automated rollbacks when critical thresholds are breached
"""
import asyncio
import json
import logging
import subprocess
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional

import aiohttp
import psutil

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("rollback_system")


class AutomatedRollbackSystem:
    def __init__(self):
        self.health_threshold = 60.0  # Critical health score threshold
        self.error_rate_threshold = 1.0  # Errors per second threshold
        self.agent_failure_threshold = 3  # Max offline agents before rollback
        self.consecutive_failures = 0
        self.max_consecutive_failures = 3
        self.rollback_cooldown = 300  # 5 minutes between rollbacks
        self.last_rollback_time = None

        # Prometheus endpoints
        self.prometheus_url = "http://localhost:9090"
        self.metrics_endpoints = [
            "http://localhost:8000/metrics",  # AiCan metrics exporter
            "http://localhost:8889/metrics",  # Enterprise health monitor
        ]

        # Rollback strategies
        self.rollback_strategies = [
            self.restart_failed_agents,
            self.scale_down_load,
            self.enable_circuit_breakers,
            self.restore_previous_config,
            self.emergency_shutdown,
        ]

    async def get_system_metrics(self) -> Dict:
        """Get current system metrics"""
        try:
            # Get metrics from Prometheus
            async with aiohttp.ClientSession() as session:
                health_query = (
                    f"{self.prometheus_url}/api/v1/query?query=aican_health_score"
                )
                agents_query = (
                    f"{self.prometheus_url}/api/v1/query?query=aican_active_agents"
                )
                error_query = f"{self.prometheus_url}/api/v1/query?query=rate(aican_errors_total[5m])"

                health_resp = await session.get(health_query)
                agents_resp = await session.get(agents_query)
                error_resp = await session.get(error_query)

                health_data = await health_resp.json()
                agents_data = await agents_resp.json()
                error_data = await error_resp.json()

                # Extract values
                health_score = (
                    float(health_data["data"]["result"][0]["value"][1])
                    if health_data["data"]["result"]
                    else 100.0
                )
                active_agents = (
                    int(agents_data["data"]["result"][0]["value"][1])
                    if agents_data["data"]["result"]
                    else 5
                )
                error_rate = (
                    float(error_data["data"]["result"][0]["value"][1])
                    if error_data["data"]["result"]
                    else 0.0
                )

                return {
                    "health_score": health_score,
                    "active_agents": active_agents,
                    "error_rate": error_rate,
                    "timestamp": datetime.now().isoformat(),
                }

        except Exception as e:
            logger.error(f"Failed to get system metrics: {e}")
            return {
                "health_score": 0.0,
                "active_agents": 0,
                "error_rate": 999.0,
                "timestamp": datetime.now().isoformat(),
            }

    def should_trigger_rollback(self, metrics: Dict) -> tuple[bool, str]:
        """Determine if rollback should be triggered"""
        reasons = []

        # Check health score
        if metrics["health_score"] < self.health_threshold:
            reasons.append(
                f"Health score critical: {metrics['health_score']:.1f}% < {self.health_threshold}%"
            )

        # Check agent availability
        if metrics["active_agents"] < (5 - self.agent_failure_threshold):
            reasons.append(
                f"Too many agents offline: {metrics['active_agents']}/5 active"
            )

        # Check error rate
        if metrics["error_rate"] > self.error_rate_threshold:
            reasons.append(f"High error rate: {metrics['error_rate']:.3f} errors/sec")

        # Check system resources
        cpu_percent = psutil.cpu_percent()
        memory_percent = psutil.virtual_memory().percent

        if cpu_percent > 95:
            reasons.append(f"CPU overload: {cpu_percent}%")

        if memory_percent > 95:
            reasons.append(f"Memory exhaustion: {memory_percent}%")

        # Check cooldown period
        if self.last_rollback_time:
            time_since_last = datetime.now() - self.last_rollback_time
            if time_since_last.seconds < self.rollback_cooldown:
                logger.info(
                    f"Rollback suppressed due to cooldown: {self.rollback_cooldown - time_since_last.seconds}s remaining"
                )
                return False, "Cooldown period active"

        if reasons:
            return True, "; ".join(reasons)

        return False, "System stable"

    async def restart_failed_agents(self) -> bool:
        """Strategy 1: Restart failed autonomous agents"""
        try:
            logger.info("🔄 Executing rollback strategy: Restart failed agents")

            agents = [
                ("general_purpose", 8104),
                ("code_quality_researcher", 8102),
                ("workflow_manager", 8103),
                ("email_triage_assessor", 8105),
                ("notion_integration", 8106),
            ]

            restarted = 0
            for agent_name, port in agents:
                try:
                    # Check if agent is responsive
                    async with aiohttp.ClientSession() as session:
                        response = await session.get(
                            f"http://localhost:{port}/health", timeout=2
                        )
                        if response.status == 200:
                            continue  # Agent is healthy

                except:
                    # Agent is not responsive, restart it
                    logger.info(f"Restarting failed agent: {agent_name}")

                    # Kill existing process
                    subprocess.run(["pkill", "-f", agent_name], capture_output=True)
                    await asyncio.sleep(1)

                    # Start agent
                    agent_script = f"/Users/nguythe/aaa_system/agents/{agent_name}.py"
                    subprocess.Popen(["python3", agent_script])
                    restarted += 1

                    await asyncio.sleep(2)  # Give time to start

            if restarted > 0:
                logger.info(f"✅ Restarted {restarted} failed agents")
                return True
            else:
                logger.info("ℹ️ No agent restarts needed")
                return False

        except Exception as e:
            logger.error(f"Agent restart strategy failed: {e}")
            return False

    async def scale_down_load(self) -> bool:
        """Strategy 2: Reduce system load by scaling down non-critical processes"""
        try:
            logger.info("⬇️ Executing rollback strategy: Scale down load")

            # Stop non-critical PM2 processes
            result = subprocess.run(
                ["pm2", "stop", "non-critical"], capture_output=True, text=True
            )

            # Reduce monitoring frequency
            subprocess.run(
                ["pm2", "set", "pm2:log-date-format", "YYYY-MM-DD HH:mm:ss"],
                capture_output=True,
            )

            logger.info("✅ System load scaled down")
            return True

        except Exception as e:
            logger.error(f"Scale down strategy failed: {e}")
            return False

    async def enable_circuit_breakers(self) -> bool:
        """Strategy 3: Enable circuit breakers to prevent cascading failures"""
        try:
            logger.info("🔌 Executing rollback strategy: Enable circuit breakers")

            # Enable circuit breaker configuration
            circuit_breaker_config = {
                "enabled": True,
                "failure_threshold": 5,
                "timeout_ms": 10000,
                "half_open_max_calls": 3,
            }

            with open("/tmp/circuit_breaker.json", "w") as f:
                json.dump(circuit_breaker_config, f)

            logger.info("✅ Circuit breakers enabled")
            return True

        except Exception as e:
            logger.error(f"Circuit breaker strategy failed: {e}")
            return False

    async def restore_previous_config(self) -> bool:
        """Strategy 4: Restore previous known-good configuration"""
        try:
            logger.info("⏪ Executing rollback strategy: Restore previous config")

            # Git checkout to last stable commit
            result = subprocess.run(
                [
                    "git",
                    "log",
                    "--oneline",
                    "--grep=stable",
                    "-n",
                    "1",
                    "--pretty=format:%H",
                ],
                capture_output=True,
                text=True,
                cwd="/Users/nguythe/AiCan_2.0",
            )

            if result.stdout:
                stable_commit = result.stdout.strip()
                subprocess.run(
                    ["git", "checkout", stable_commit],
                    capture_output=True,
                    cwd="/Users/nguythe/AiCan_2.0",
                )
                logger.info(f"✅ Restored to stable commit: {stable_commit[:8]}")
                return True
            else:
                logger.warning("No stable commit found in git history")
                return False

        except Exception as e:
            logger.error(f"Config restore strategy failed: {e}")
            return False

    async def emergency_shutdown(self) -> bool:
        """Strategy 5: Emergency shutdown of non-essential services"""
        try:
            logger.info("🚨 Executing rollback strategy: Emergency shutdown")

            # Stop all PM2 processes except critical ones
            critical_processes = ["enterprise-monitor", "health-monitor"]

            result = subprocess.run(["pm2", "jlist"], capture_output=True, text=True)
            if result.returncode == 0:
                processes = json.loads(result.stdout)

                for proc in processes:
                    name = proc.get("name", "")
                    if name not in critical_processes:
                        subprocess.run(["pm2", "stop", name], capture_output=True)

            logger.info("✅ Emergency shutdown completed")
            return True

        except Exception as e:
            logger.error(f"Emergency shutdown failed: {e}")
            return False

    async def execute_rollback(self, reason: str) -> None:
        """Execute rollback strategies in sequence"""
        logger.warning(f"🚨 TRIGGERING AUTOMATED ROLLBACK: {reason}")
        self.last_rollback_time = datetime.now()

        # Send alert
        await self.send_rollback_alert(reason)

        # Execute strategies in order until one succeeds
        for i, strategy in enumerate(self.rollback_strategies, 1):
            try:
                logger.info(
                    f"Executing rollback strategy {i}/{len(self.rollback_strategies)}"
                )
                success = await strategy()

                if success:
                    logger.info(f"✅ Rollback strategy {i} successful")

                    # Wait and verify system recovery
                    await asyncio.sleep(30)
                    recovery_metrics = await self.get_system_metrics()

                    if recovery_metrics["health_score"] > self.health_threshold:
                        logger.info("✅ System recovery confirmed")
                        await self.send_recovery_alert(recovery_metrics)
                        self.consecutive_failures = 0
                        return
                    else:
                        logger.warning(f"⚠️ Strategy {i} did not restore system health")
                        continue
                else:
                    logger.warning(f"⚠️ Rollback strategy {i} failed")

            except Exception as e:
                logger.error(f"Rollback strategy {i} error: {e}")

        # All strategies failed
        self.consecutive_failures += 1
        logger.critical(
            f"🚨 ALL ROLLBACK STRATEGIES FAILED ({self.consecutive_failures}/{self.max_consecutive_failures})"
        )

        if self.consecutive_failures >= self.max_consecutive_failures:
            await self.send_critical_alert(
                "All automated rollback strategies have failed multiple times"
            )

    async def send_rollback_alert(self, reason: str) -> None:
        """Send rollback alert to monitoring systems"""
        alert_payload = {
            "timestamp": datetime.now().isoformat(),
            "severity": "critical",
            "event": "automated_rollback_triggered",
            "reason": reason,
            "system": "aican_enterprise",
        }

        logger.critical(f"ROLLBACK ALERT: {json.dumps(alert_payload, indent=2)}")
        # In production, send to alerting system (Slack, PagerDuty, etc.)

    async def send_recovery_alert(self, metrics: Dict) -> None:
        """Send system recovery notification"""
        alert_payload = {
            "timestamp": datetime.now().isoformat(),
            "severity": "info",
            "event": "system_recovery_confirmed",
            "health_score": metrics["health_score"],
            "active_agents": metrics["active_agents"],
        }

        logger.info(f"RECOVERY ALERT: {json.dumps(alert_payload, indent=2)}")

    async def send_critical_alert(self, message: str) -> None:
        """Send critical system alert"""
        alert_payload = {
            "timestamp": datetime.now().isoformat(),
            "severity": "critical",
            "event": "automated_rollback_failure",
            "message": message,
            "requires_manual_intervention": True,
        }

        logger.critical(f"CRITICAL ALERT: {json.dumps(alert_payload, indent=2)}")

    async def monitor_system(self) -> None:
        """Main monitoring loop"""
        logger.info("🚀 Automated Rollback System started")

        while True:
            try:
                # Get current system metrics
                metrics = await self.get_system_metrics()

                # Check if rollback should be triggered
                should_rollback, reason = self.should_trigger_rollback(metrics)

                if should_rollback:
                    await self.execute_rollback(reason)
                else:
                    # Reset consecutive failures on healthy system
                    if metrics["health_score"] > (self.health_threshold + 10):
                        self.consecutive_failures = 0

                # Log current status
                logger.info(
                    f"Health: {metrics['health_score']:.1f}% | "
                    f"Agents: {metrics['active_agents']}/5 | "
                    f"Errors: {metrics['error_rate']:.3f}/s | "
                    f"Status: {reason}"
                )

                await asyncio.sleep(30)  # Check every 30 seconds

            except Exception as e:
                logger.error(f"Monitoring loop error: {e}")
                await asyncio.sleep(60)  # Longer sleep on error


async def main():
    """Main entry point"""
    rollback_system = AutomatedRollbackSystem()

    try:
        await rollback_system.monitor_system()
    except KeyboardInterrupt:
        logger.info("🛑 Automated Rollback System stopped")


if __name__ == "__main__":
    asyncio.run(main())
