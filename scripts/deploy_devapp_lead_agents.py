#!/usr/bin/env python3
"""
Deploy DevApp Lead Generation Agents to Production Orchestrator.

Integrates 3 DevApp agents with the production autonomous agent service:
1. YC + Clearbit Lead Agent
2. Outreach Automation Agent
3. Demo Scheduling Agent
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from aican.agents.devapp_lead_generation import (
    YCClearbitLeadAgent,
    OutreachAutomationAgent,
    DemoSchedulingAgent,
)
from scripts.deploy_autonomous_agents_production import ProductionAgentOrchestrator
import logging

logger = logging.getLogger(__name__)


class DevAppAgentOrchestrator(ProductionAgentOrchestrator):
    """Extended orchestrator with DevApp lead generation agents."""

    async def deploy_devapp_agents(self):
        """Deploy DevApp lead generation agents."""
        logger.info("🚀 Deploying DevApp lead generation agents...")

        # Agent 1: YC + Clearbit Lead Agent
        self.agent_status["devapp_yc_lead"] = {
            "status": "starting",
            "start_time": None,
            "task_count": 0,
            "leads_generated": 0,
        }
        task = asyncio.create_task(self._devapp_yc_lead_task())
        self.agents["devapp_yc_lead"] = task
        self.agent_status["devapp_yc_lead"]["status"] = "running"
        logger.info("✅ DevApp YC + Clearbit Lead Agent deployed")

        # Agent 2: Outreach Automation Agent
        self.agent_status["devapp_outreach"] = {
            "status": "starting",
            "start_time": None,
            "task_count": 0,
            "messages_sent": 0,
        }
        task = asyncio.create_task(self._devapp_outreach_task())
        self.agents["devapp_outreach"] = task
        self.agent_status["devapp_outreach"]["status"] = "running"
        logger.info("✅ DevApp Outreach Automation Agent deployed")

        # Agent 3: Demo Scheduling Agent
        self.agent_status["devapp_demo"] = {
            "status": "starting",
            "start_time": None,
            "task_count": 0,
            "demos_scheduled": 0,
        }
        task = asyncio.create_task(self._devapp_demo_task())
        self.agents["devapp_demo"] = task
        self.agent_status["devapp_demo"]["status"] = "running"
        logger.info("✅ DevApp Demo Scheduling Agent deployed")

        logger.info(f"📊 DevApp deployment complete: {len([a for a in self.agents.keys() if 'devapp' in a])} agents running")

    async def _devapp_yc_lead_task(self):
        """YC + Clearbit Lead Agent task loop."""
        agent = YCClearbitLeadAgent()
        from aican.agents.base import AgentContext

        context = AgentContext(agent_id="devapp_yc_lead", user_id="system")

        while self.running:
            try:
                # Execute lead generation every 6 hours
                await asyncio.sleep(6 * 60 * 60)

                if not self.running:
                    break

                logger.info("🔍 Running YC + Clearbit lead generation...")
                result = await agent.execute([], context)

                if result.completed:
                    leads_count = result.metadata.get("leads_generated", 0)
                    self.agent_status["devapp_yc_lead"]["leads_generated"] += leads_count
                    self.agent_status["devapp_yc_lead"]["task_count"] += 1
                    self.agent_status["devapp_yc_lead"]["last_task"] = result.metadata.get("leads_file", "")

                    logger.info(f"✅ Generated {leads_count} leads from YC + Clearbit")

            except Exception as e:
                logger.error(f"DevApp YC Lead Agent error: {e}", exc_info=True)
                await asyncio.sleep(60)

    async def _devapp_outreach_task(self):
        """Outreach Automation Agent task loop."""
        agent = OutreachAutomationAgent()
        from aican.agents.base import AgentContext

        context = AgentContext(agent_id="devapp_outreach", user_id="system")

        while self.running:
            try:
                # Execute outreach every 12 hours (after leads generated)
                await asyncio.sleep(12 * 60 * 60)

                if not self.running:
                    break

                logger.info("📧 Running outreach automation...")
                result = await agent.execute([], context)

                if result.completed:
                    contacted = result.metadata.get("total_contacted", 0)
                    successful = result.metadata.get("successful", 0)
                    self.agent_status["devapp_outreach"]["messages_sent"] += successful
                    self.agent_status["devapp_outreach"]["task_count"] += 1
                    self.agent_status["devapp_outreach"]["last_task"] = result.metadata.get("log_file", "")

                    logger.info(f"✅ Contacted {successful}/{contacted} leads")

            except Exception as e:
                logger.error(f"DevApp Outreach Agent error: {e}", exc_info=True)
                await asyncio.sleep(60)

    async def _devapp_demo_task(self):
        """Demo Scheduling Agent task loop."""
        agent = DemoSchedulingAgent()
        from aican.agents.base import AgentContext

        context = AgentContext(agent_id="devapp_demo", user_id="system")

        while self.running:
            try:
                # Execute demo scheduling every 24 hours (after outreach)
                await asyncio.sleep(24 * 60 * 60)

                if not self.running:
                    break

                logger.info("📅 Running demo scheduling...")
                result = await agent.execute([], context)

                if result.completed:
                    scheduled = result.metadata.get("scheduled", 0)
                    self.agent_status["devapp_demo"]["demos_scheduled"] += scheduled
                    self.agent_status["devapp_demo"]["task_count"] += 1
                    self.agent_status["devapp_demo"]["last_task"] = result.metadata.get("schedule_file", "")

                    logger.info(f"✅ Scheduled {scheduled} demos")

            except Exception as e:
                logger.error(f"DevApp Demo Agent error: {e}", exc_info=True)
                await asyncio.sleep(60)

    async def deploy_minimal_agents(self):
        """Deploy minimal set plus DevApp agents."""
        # Deploy base agents
        await super().deploy_minimal_agents()

        # Deploy DevApp agents
        await self.deploy_devapp_agents()


async def main():
    """Main entry point."""
    orchestrator = DevAppAgentOrchestrator()

    try:
        success = await orchestrator.start()

        if success:
            while orchestrator.running:
                await asyncio.sleep(60)

                # Periodic status
                devapp_agents = [a for a in orchestrator.agents.keys() if "devapp" in a]
                total_leads = orchestrator.agent_status.get("devapp_yc_lead", {}).get("leads_generated", 0)
                total_messages = orchestrator.agent_status.get("devapp_outreach", {}).get("messages_sent", 0)
                total_demos = orchestrator.agent_status.get("devapp_demo", {}).get("demos_scheduled", 0)

                logger.info(
                    f"🎯 DevApp Status: {len(devapp_agents)} agents, "
                    f"{total_leads} leads, {total_messages} messages, {total_demos} demos"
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
    print("🚀 DevApp Lead Generation Agents (Production)")
    print("=" * 70)
    asyncio.run(main())

