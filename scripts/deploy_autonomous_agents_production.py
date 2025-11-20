#!/usr/bin/env python3
"""
Production-Ready Autonomous Agent Deployment
Fixes: Signal handling, real tasks, health verification
Authority: SOP v25.2 + Adversarial Analysis 2025-11-19
"""

import asyncio
import json
import logging
import signal
import sys
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Set
import psutil

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('/Users/nguythe/AiCan_2.0/logs/autonomous-agents-production.log')
    ]
)
logger = logging.getLogger(__name__)

class ProductionAgentOrchestrator:
    """Production-ready autonomous agent orchestrator with proper signal handling"""

    def __init__(self):
        self.running = False
        self.agents: Dict[str, asyncio.Task] = {}
        self.agent_status: Dict[str, dict] = {}
        self.start_time = None

        # Setup signal handlers FIRST
        self._setup_signal_handlers()

        logger.info("Production Agent Orchestrator initialized with signal handlers")

    def _setup_signal_handlers(self):
        """Setup proper signal handling to prevent broken pipe crashes"""

        # Ignore SIGPIPE (broken stdout/stderr)
        # This is critical - prevents crash when terminal disconnects
        try:
            signal.signal(signal.SIGPIPE, signal.SIG_IGN)
            logger.info("✅ SIGPIPE handler installed (prevents broken pipe crashes)")
        except AttributeError:
            # SIGPIPE not available on Windows
            logger.warning("SIGPIPE not available on this platform")

        # Graceful shutdown on SIGTERM/SIGINT
        def shutdown_handler(sig, frame):
            logger.info(f"Received signal {sig}, initiating graceful shutdown...")
            # Schedule async shutdown
            if self.running:
                asyncio.create_task(self.stop())

        signal.signal(signal.SIGTERM, shutdown_handler)
        signal.signal(signal.SIGINT, shutdown_handler)
        logger.info("✅ SIGTERM and SIGINT handlers installed")

    async def _real_monitoring_task(self):
        """Real monitoring task - writes actual metrics"""
        while self.running:
            try:
                # Collect real metrics
                metrics = {
                    "timestamp": datetime.now().isoformat(),
                    "memory_percent": psutil.virtual_memory().percent,
                    "cpu_percent": psutil.cpu_percent(interval=1),
                    "disk_percent": psutil.disk_usage('/').percent,
                    "agent_count": len([s for s in self.agent_status.values() if s.get("status") == "running"]),
                }

                # Write to metrics file (Prometheus-compatible)
                metrics_file = Path('/Users/nguythe/AiCan_2.0/logs/agent_metrics.prom')
                with open(metrics_file, 'w') as f:
                    f.write(f'# HELP aican_memory_percent Memory usage percentage\n')
                    f.write(f'# TYPE aican_memory_percent gauge\n')
                    f.write(f'aican_memory_percent {metrics["memory_percent"]}\n')
                    f.write(f'# HELP aican_cpu_percent CPU usage percentage\n')
                    f.write(f'# TYPE aican_cpu_percent gauge\n')
                    f.write(f'aican_cpu_percent {metrics["cpu_percent"]}\n')
                    f.write(f'# HELP aican_agent_count Number of running agents\n')
                    f.write(f'# TYPE aican_agent_count gauge\n')
                    f.write(f'aican_agent_count {metrics["agent_count"]}\n')

                # Log metrics
                logger.info(f"📊 Metrics: Mem {metrics['memory_percent']:.1f}%, "
                          f"CPU {metrics['cpu_percent']:.1f}%, "
                          f"Agents {metrics['agent_count']}")

                # Alert on high usage
                if metrics["memory_percent"] > 85:
                    logger.warning(f"⚠️ HIGH MEMORY: {metrics['memory_percent']:.1f}%")

                if metrics["cpu_percent"] > 90:
                    logger.warning(f"⚠️ HIGH CPU: {metrics['cpu_percent']:.1f}%")

                # Update status
                if "monitoring" in self.agent_status:
                    self.agent_status["monitoring"]["last_task"] = datetime.now().isoformat()
                    self.agent_status["monitoring"]["task_count"] = self.agent_status["monitoring"].get("task_count", 0) + 1

                await asyncio.sleep(60)  # Every minute

            except Exception as e:
                logger.error(f"Monitoring task error: {e}")
                await asyncio.sleep(30)

    async def _real_health_check_task(self):
        """Real health check - verifies agents are actually working"""
        while self.running:
            try:
                await asyncio.sleep(300)  # Every 5 minutes

                logger.info("🏥 Running health check on all agents...")

                for agent_id, status in self.agent_status.items():
                    if status.get("status") != "running":
                        continue

                    # Check if agent has completed tasks recently
                    task_count = status.get("task_count", 0)
                    last_task = status.get("last_task")

                    if task_count == 0:
                        logger.warning(f"⚠️ {agent_id}: No tasks completed yet")
                    elif last_task:
                        last_task_time = datetime.fromisoformat(last_task)
                        minutes_since = (datetime.now() - last_task_time).total_seconds() / 60
                        if minutes_since > 15:
                            logger.warning(f"⚠️ {agent_id}: No task in {minutes_since:.1f} minutes")

                logger.info("✅ Health check complete")

            except Exception as e:
                logger.error(f"Health check error: {e}")
                await asyncio.sleep(60)

    async def deploy_minimal_agents(self):
        """Deploy minimal set of P0 agents with real tasks"""
        logger.info("🚀 Deploying production agents (minimal viable set)...")

        # Deploy monitoring agent
        self.agent_status["monitoring"] = {
            "status": "starting",
            "start_time": datetime.now().isoformat(),
            "task_count": 0
        }

        task = asyncio.create_task(self._real_monitoring_task())
        self.agents["monitoring"] = task
        self.agent_status["monitoring"]["status"] = "running"
        logger.info("✅ Monitoring agent deployed")

        # Deploy health check agent
        self.agent_status["health"] = {
            "status": "starting",
            "start_time": datetime.now().isoformat(),
            "task_count": 0
        }

        task = asyncio.create_task(self._real_health_check_task())
        self.agents["health"] = task
        self.agent_status["health"]["status"] = "running"
        logger.info("✅ Health check agent deployed")

        logger.info(f"📊 Deployment complete: {len(self.agents)} agents running")

        return True

    async def start(self):
        """Start the production system"""
        self.running = True
        self.start_time = datetime.now()

        print("""
╔══════════════════════════════════════════════════════════════════╗
║      AiCan 2.0 Production Autonomous Agents (Fixed)              ║
║      Signal Handling: ✅  Real Tasks: ✅  Health Checks: ✅     ║
╚══════════════════════════════════════════════════════════════════╝
        """)

        logger.info("🚀 Starting AiCan 2.0 Production Autonomous System")

        # Deploy agents
        success = await self.deploy_minimal_agents()

        if not success:
            logger.error("❌ Failed to deploy agents")
            return False

        logger.info("✅ AiCan 2.0 Production System operational")
        print("\n🎉 PRODUCTION AGENTS NOW RUNNING!")
        print("📝 Logs: tail -f /Users/nguythe/AiCan_2.0/logs/autonomous-agents-production.log")
        print("📊 Metrics: cat /Users/nguythe/AiCan_2.0/logs/agent_metrics.prom")
        print("🛑 Stop: Ctrl+C (graceful shutdown enabled)\n")

        return True

    async def stop(self):
        """Graceful shutdown"""
        if not self.running:
            return

        self.running = False
        logger.info("🛑 Stopping all agents...")

        # Cancel all agent tasks
        for agent_id, task in self.agents.items():
            if not task.done():
                task.cancel()
                logger.info(f"🛑 Stopping {agent_id}")

        # Wait for cancellation
        if self.agents:
            await asyncio.gather(*self.agents.values(), return_exceptions=True)

        # Final stats
        if self.start_time:
            uptime = datetime.now() - self.start_time
            total_tasks = sum(s.get("task_count", 0) for s in self.agent_status.values())

            print(f"\n📊 Final Statistics:")
            print(f"   Uptime: {uptime}")
            print(f"   Agents Deployed: {len(self.agents)}")
            print(f"   Tasks Completed: {total_tasks}")

        logger.info("✅ All agents stopped gracefully")

async def main():
    """Main entry point"""
    orchestrator = ProductionAgentOrchestrator()

    try:
        # Start system
        success = await orchestrator.start()

        if success:
            # Keep running until interrupted
            while orchestrator.running:
                await asyncio.sleep(60)

                # Periodic status
                uptime = datetime.now() - orchestrator.start_time
                active = len([s for s in orchestrator.agent_status.values() if s.get("status") == "running"])
                total_tasks = sum(s.get("task_count", 0) for s in orchestrator.agent_status.values())

                logger.info(f"🎯 Status: {active}/{len(orchestrator.agents)} agents active, "
                          f"{total_tasks} tasks, uptime {uptime}")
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
    print("🚀 AiCan 2.0 Production Autonomous Agents (Signal-Safe)")
    print("=" * 70)
    asyncio.run(main())
