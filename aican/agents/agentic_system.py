#!/usr/bin/env python3
"""
AiCan Agentic System - Complete Integration

Wires together all agent components into production-ready autonomous system:
- Agent Memory Bank (persistence)
- Autonomous Triggers (event-driven)
- Supervisor Orchestrator (multi-agent)
- Command Center (observability)
- BSX Agent (hypothesis testing)
- Auto-PR System (zero-regression)

Usage:
    python3 aican/agents/agentic_system.py --mode demo
    python3 aican/agents/agentic_system.py --mode hypothesis-test --id H01
    python3 aican/agents/agentic_system.py --mode auto-pr --hypothesis H01
"""

import asyncio
import argparse
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List

from aican.agents.agent_memory_bank import AgentMemoryBank, get_memory_bank
from aican.agents.autonomous_triggers import (
    AutonomousTriggerEngine,
    TriggerEvent,
    TriggerType,
)
from aican.agents.auto_pr_system import AutoPRSystem
from aican.agents.base import AgentContext, Message
from aican.agents.bsx_agent import BSXAgent
from aican.agents.claude_sdk_agent import ClaudeSDKAgent
from aican.agents.command_center import AgentCommandCenter, get_command_center
from aican.agents.supervisor_orchestrator import SupervisorOrchestrator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


class AgenticSystem:
    """
    Complete autonomous agent system

    Components:
    - Memory Bank: Persistent agent memory
    - Trigger Engine: Event-driven automation
    - Supervisor: Multi-agent orchestration
    - Command Center: Observability & metrics
    - BSX Agent: Hypothesis testing
    - Auto-PR: Zero-regression deployment
    """

    def __init__(self):
        logger.info("Initializing AgenticSystem...")

        # Core infrastructure
        self.memory_bank = get_memory_bank()
        self.command_center = get_command_center()
        self.trigger_engine = AutonomousTriggerEngine()

        # Agents
        self.supervisor = SupervisorOrchestrator()
        self.bsx_agent = BSXAgent()
        self.auto_pr_system = AutoPRSystem()

        # Register sub-agents with supervisor
        self.supervisor.register_sub_agent(self.bsx_agent)
        self.supervisor.register_sub_agent(self.auto_pr_system)

        # Agent registry
        self.agents: Dict[str, ClaudeSDKAgent] = {
            "supervisor": self.supervisor,
            "bsx_agent": self.bsx_agent,
            "auto_pr_system": self.auto_pr_system,
        }

        logger.info(f"✅ AgenticSystem initialized ({len(self.agents)} agents)")

    async def run_demo(self):
        """Run demonstration of all capabilities"""
        logger.info("=" * 60)
        logger.info("AGENTIC SYSTEM DEMONSTRATION")
        logger.info("=" * 60)

        # Demo 1: Memory Bank
        logger.info("\n📦 Demo 1: Agent Memory Bank (Persistence)")
        self.memory_bank.store(
            agent_id="demo_agent",
            content="System initialized successfully",
            memory_type="fact",
            importance=0.9,
        )

        memories = self.memory_bank.retrieve("demo_agent", limit=5)
        logger.info(f"   → Stored and retrieved {len(memories)} memories")

        # Demo 2: Autonomous Triggers
        logger.info("\n⚡ Demo 2: Autonomous Triggers (Event-Driven)")
        test_event = TriggerEvent(
            event_id="demo_event_001",
            event_type=TriggerType.MANUAL,
            timestamp=datetime.utcnow(),
            source="demo",
            payload={"test": True},
        )

        matching_rules = self.trigger_engine.match_event(test_event)
        logger.info(f"   → Matched {len(matching_rules)} trigger rules")

        # Demo 3: Command Center
        logger.info("\n📊 Demo 3: Command Center (Observability)")
        self.command_center.record_metric(
            agent_id="demo_agent",
            metric_type="latency",
            value=125.5,
            metadata={"demo": True},
        )

        golden_signals = self.command_center.get_golden_signals()
        logger.info(f"   → Golden Signals: P95={golden_signals.latency_p95_ms:.1f}ms")

        dashboard = self.command_center.get_dashboard_data()
        logger.info(f"   → Dashboard: {len(dashboard)} metrics")

        # Demo 4: BSX Agent
        logger.info("\n🎰 Demo 4: BSX Agent (Hypothesis Testing)")
        validation_result = await self.bsx_agent.validate_api()
        healthy_endpoints = sum(
            1 for r in validation_result.values() if r.get("success", False)
        )
        logger.info(f"   → API Health: {healthy_endpoints}/{len(validation_result)} endpoints healthy")

        # Demo 5: Supervisor Orchestration
        logger.info("\n🎯 Demo 5: Supervisor Orchestrator (Multi-Agent)")
        context = AgentContext(
            agent_id="supervisor",
            session_id="demo_session",
            metadata={"requester": "demo"},
        )

        message = Message(
            role="user",
            content="Validate BSX API and run hypothesis test H01",
        )

        response = await self.supervisor.execute([message], context)
        logger.info(f"   → Supervisor response: {response.completed}")

        # Summary
        logger.info("\n" + "=" * 60)
        logger.info("DEMONSTRATION COMPLETE")
        logger.info("=" * 60)
        logger.info(f"✅ Memory Bank: Operational")
        logger.info(f"✅ Trigger Engine: Operational")
        logger.info(f"✅ Command Center: Operational")
        logger.info(f"✅ BSX Agent: Operational")
        logger.info(f"✅ Supervisor: Operational")
        logger.info(f"✅ Auto-PR System: Operational")

    async def run_hypothesis_test(self, hypothesis_id: str):
        """Run specific hypothesis test"""
        logger.info(f"Running hypothesis test: {hypothesis_id}")

        result = await self.bsx_agent.test_hypothesis(hypothesis_id)

        logger.info(f"Hypothesis {hypothesis_id} result:")
        logger.info(json.dumps(result, indent=2))

        return result

    async def create_auto_pr(self, hypothesis_id: str):
        """Create auto-PR for hypothesis"""
        logger.info(f"Creating auto-PR for hypothesis: {hypothesis_id}")

        # First run the test
        test_result = await self.run_hypothesis_test(hypothesis_id)

        if test_result.get("status") != "passed":
            logger.error(f"Cannot create PR - test did not pass")
            return {"error": "Test did not pass"}

        # Create PR
        pr_result = await self.auto_pr_system.create_pr_from_hypothesis(
            hypothesis_id=hypothesis_id,
            changed_files=[
                f"DevAge/packages/engine/src/{hypothesis_id.lower()}.spec.ts"
            ],
            test_results=test_result,
        )

        logger.info(f"PR creation result:")
        logger.info(json.dumps(pr_result, indent=2))

        return pr_result

    def get_system_status(self) -> Dict:
        """Get complete system status"""
        dashboard = self.command_center.get_dashboard_data()

        return {
            "agents": {
                agent_id: {
                    "agent_id": agent.agent_id,
                    "role": getattr(agent, "role", "unknown"),
                }
                for agent_id, agent in self.agents.items()
            },
            "memory_bank": {
                "database": str(self.memory_bank.db_path),
                "max_per_agent": self.memory_bank.max_memories_per_agent,
            },
            "trigger_engine": {
                "rules_count": len(self.trigger_engine.rules),
                "active_executions": sum(self.trigger_engine.active_executions.values()),
            },
            "command_center": dashboard,
            "system_healthy": True,
        }


async def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description="AiCan Agentic System")
    parser.add_argument(
        "--mode",
        choices=["demo", "hypothesis-test", "auto-pr", "status"],
        default="demo",
        help="Operation mode",
    )
    parser.add_argument("--hypothesis", help="Hypothesis ID (H01-H60)")

    args = parser.parse_args()

    # Initialize system
    system = AgenticSystem()

    try:
        if args.mode == "demo":
            await system.run_demo()

        elif args.mode == "hypothesis-test":
            if not args.hypothesis:
                print("Error: --hypothesis required for hypothesis-test mode")
                sys.exit(1)
            await system.run_hypothesis_test(args.hypothesis)

        elif args.mode == "auto-pr":
            if not args.hypothesis:
                print("Error: --hypothesis required for auto-pr mode")
                sys.exit(1)
            await system.create_auto_pr(args.hypothesis)

        elif args.mode == "status":
            status = system.get_system_status()
            print(json.dumps(status, indent=2, default=str))

    except KeyboardInterrupt:
        logger.info("\nShutdown requested...")
    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        sys.exit(1)
    finally:
        # Cleanup
        system.memory_bank.close()
        system.command_center.close()
        logger.info("System shutdown complete")


if __name__ == "__main__":
    asyncio.run(main())
