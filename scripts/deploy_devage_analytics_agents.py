#!/usr/bin/env python3
"""
Deploy DevAge Analytics & Monitoring Agents to Production Orchestrator.

Integrates 3 DevAge agents with the production autonomous agent service:
1. Usage Analytics Agent
2. Cost Monitoring Agent
3. Health Monitoring Agent
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from aican.agents.devage_analytics import (
    UsageAnalyticsAgent,
    CostMonitoringAgent,
    HealthMonitoringAgent,
)
from scripts.deploy_autonomous_agents_production import ProductionAgentOrchestrator
import logging

logger = logging.getLogger(__name__)


class DevAgeAnalyticsOrchestrator(ProductionAgentOrchestrator):
    """Extended orchestrator with DevAge analytics agents."""

    async def deploy_devage_agents(self):
        """Deploy DevAge analytics agents."""
        logger.info("🚀 Deploying DevAge analytics agents...")

        # Agent 1: Usage Analytics Agent
        self.agent_status["devage_usage_analytics"] = {
            "status": "starting",
            "start_time": None,
            "task_count": 0,
            "reports_generated": 0,
        }
        task = asyncio.create_task(self._devage_usage_analytics_task())
        self.agents["devage_usage_analytics"] = task
        self.agent_status["devage_usage_analytics"]["status"] = "running"
        logger.info("✅ DevAge Usage Analytics Agent deployed")

        # Agent 2: Cost Monitoring Agent
        self.agent_status["devage_cost_monitoring"] = {
            "status": "starting",
            "start_time": None,
            "task_count": 0,
            "reports_generated": 0,
        }
        task = asyncio.create_task(self._devage_cost_monitoring_task())
        self.agents["devage_cost_monitoring"] = task
        self.agent_status["devage_cost_monitoring"]["status"] = "running"
        logger.info("✅ DevAge Cost Monitoring Agent deployed")

        # Agent 3: Health Monitoring Agent
        self.agent_status["devage_health_monitoring"] = {
            "status": "starting",
            "start_time": None,
            "task_count": 0,
            "reports_generated": 0,
        }
        task = asyncio.create_task(self._devage_health_monitoring_task())
        self.agents["devage_health_monitoring"] = task
        self.agent_status["devage_health_monitoring"]["status"] = "running"
        logger.info("✅ DevAge Health Monitoring Agent deployed")

        logger.info(f"📊 DevAge deployment complete: {len([a for a in self.agents.keys() if 'devage' in a])} agents running")

    async def _devage_usage_analytics_task(self):
        """Usage Analytics Agent task loop."""
        agent = UsageAnalyticsAgent()
        from aican.agents.base import AgentContext

        context = AgentContext(agent_id="devage_usage_analytics", user_id="system")

        while self.running:
            try:
                # Execute analytics every hour
                await asyncio.sleep(60 * 60)

                if not self.running:
                    break

                logger.info("📊 Running usage analytics...")
                result = await agent.execute([], context)

                if result.completed:
                    self.agent_status["devage_usage_analytics"]["reports_generated"] += 1
                    self.agent_status["devage_usage_analytics"]["task_count"] += 1
                    self.agent_status["devage_usage_analytics"]["last_task"] = result.metadata.get("report_file", "")

                    active_users = result.metadata.get("active_users", 0)
                    logger.info(f"✅ Usage analytics complete: {active_users} active users")

            except Exception as e:
                logger.error(f"DevAge Usage Analytics Agent error: {e}", exc_info=True)
                await asyncio.sleep(60)

    async def _devage_cost_monitoring_task(self):
        """Cost Monitoring Agent task loop."""
        agent = CostMonitoringAgent()
        from aican.agents.base import AgentContext

        context = AgentContext(agent_id="devage_cost_monitoring", user_id="system")

        while self.running:
            try:
                # Execute cost monitoring every hour
                await asyncio.sleep(60 * 60)

                if not self.running:
                    break

                logger.info("💰 Running cost monitoring...")
                result = await agent.execute([], context)

                if result.completed:
                    self.agent_status["devage_cost_monitoring"]["reports_generated"] += 1
                    self.agent_status["devage_cost_monitoring"]["task_count"] += 1
                    self.agent_status["devage_cost_monitoring"]["last_task"] = result.metadata.get("report_file", "")

                    total_cost = result.metadata.get("total_cost_usd", 0)
                    logger.info(f"✅ Cost monitoring complete: ${total_cost:.2f} total cost")

            except Exception as e:
                logger.error(f"DevAge Cost Monitoring Agent error: {e}", exc_info=True)
                await asyncio.sleep(60)

    async def _devage_health_monitoring_task(self):
        """Health Monitoring Agent task loop."""
        agent = HealthMonitoringAgent()
        from aican.agents.base import AgentContext

        context = AgentContext(agent_id="devage_health_monitoring", user_id="system")

        while self.running:
            try:
                # Execute health monitoring every 5 minutes
                await asyncio.sleep(5 * 60)

                if not self.running:
                    break

                logger.info("🏥 Running health monitoring...")
                result = await agent.execute([], context)

                if result.completed:
                    self.agent_status["devage_health_monitoring"]["reports_generated"] += 1
                    self.agent_status["devage_health_monitoring"]["task_count"] += 1
                    self.agent_status["devage_health_monitoring"]["last_task"] = result.metadata.get("report_file", "")

                    uptime = result.metadata.get("uptime_percent", 0)
                    error_rate = result.metadata.get("error_rate_percent", 0)
                    logger.info(f"✅ Health monitoring complete: {uptime:.1f}% uptime, {error_rate:.2f}% error rate")

            except Exception as e:
                logger.error(f"DevAge Health Monitoring Agent error: {e}", exc_info=True)
                await asyncio.sleep(60)

    async def deploy_minimal_agents(self):
        """Deploy minimal set plus DevAge agents."""
        # Deploy base agents
        await super().deploy_minimal_agents()

        # Deploy DevAge agents
        await self.deploy_devage_agents()


async def main():
    """Main entry point."""
    orchestrator = DevAgeAnalyticsOrchestrator()

    try:
        success = await orchestrator.start()

        if success:
            while orchestrator.running:
                await asyncio.sleep(60)

                # Periodic status
                devage_agents = [a for a in orchestrator.agents.keys() if "devage" in a]
                usage_reports = orchestrator.agent_status.get("devage_usage_analytics", {}).get("reports_generated", 0)
                cost_reports = orchestrator.agent_status.get("devage_cost_monitoring", {}).get("reports_generated", 0)
                health_reports = orchestrator.agent_status.get("devage_health_monitoring", {}).get("reports_generated", 0)

                logger.info(
                    f"🎯 DevAge Status: {len(devage_agents)} agents, "
                    f"{usage_reports} usage reports, {cost_reports} cost reports, {health_reports} health reports"
                )
        else:
            logger.error("❌ Failed to start system")
            sys.exit(1)

    except KeyboardInterrupt:
        logger.info("🛑 Keyboard interrupt received")
        await orchestrator.stop()
    except Exception as e:
        logger.error(f"❌ System error: {e}", exc_info=True)
        await orchestrator.stop()
        sys.exit(1)


if __name__ == "__main__":
    print("🚀 DevAge Analytics & Monitoring Agents (Production)")
    print("=" * 70)
    asyncio.run(main())

