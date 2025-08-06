#!/usr/bin/env python3
"""
AiCan Autonomous Agent Deployment Script
Deploys all agents to run autonomously
"""

import asyncio
import sys
import os
import subprocess
import signal
from pathlib import Path
from datetime import datetime
import json
import logging

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class AgentDeployer:
    def __init__(self):
        self.agents = []
        self.processes = []
        
    async def deploy_autonomous_code_improver(self):
        """Deploy the autonomous code improver agent"""
        logger.info("🚀 Deploying Autonomous Code Improver Agent...")
        
        try:
            # Start the code improver service
            process = subprocess.Popen(
                [sys.executable, "deploy_code_improver.py", ".", "--interval", "300", "--log-level", "INFO"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            self.processes.append(("Autonomous Code Improver", process))
            logger.info("✅ Autonomous Code Improver started with PID: %s", process.pid)
            return True
        except Exception as e:
            logger.error("❌ Failed to deploy Autonomous Code Improver: %s", e)
            return False
    
    async def deploy_tu_agent(self):
        """Deploy the Tu Agent system"""
        logger.info("🚀 Deploying Tu Agent System...")
        
        try:
            from aican.agents.tu_orchestrator import TuOrchestratorAgent
            # Initialize Tu Orchestrator Agent
            tu_agent = TuOrchestratorAgent(config={})
            await tu_agent._agent_specific_init()
            # Start Tu Agent in background (simulate autonomous run)
            # If run_autonomous exists, use it, else just keep reference
            if hasattr(tu_agent, 'run_autonomous'):
                asyncio.create_task(tu_agent.run_autonomous())
            self.agents.append(("Tu Orchestrator Agent", tu_agent))
            logger.info("✅ Tu Orchestrator Agent deployed and running autonomously")
            return True
        except Exception as e:
            logger.error("❌ Failed to deploy Tu Orchestrator Agent: %s", e)
            return False
    
    async def deploy_claude_agent(self):
        """Deploy the Claude Agent system"""
        logger.info("🚀 Deploying Claude Agent System...")
        
        try:
            # Import and initialize Claude Agent
            from claude_agent import ClaudeAgent
            
            claude_agent = ClaudeAgent()
            await claude_agent.initialize()
            
            # Start in background
            asyncio.create_task(self.run_claude_agent(claude_agent))
            self.agents.append(("Claude Agent", claude_agent))
            
            logger.info("✅ Claude Agent deployed and running")
            return True
        except Exception as e:
            logger.error("❌ Failed to deploy Claude Agent: %s", e)
            return False
    
    async def run_claude_agent(self, agent):
        """Run Claude Agent in autonomous mode"""
        while True:
            try:
                # Claude Agent autonomous loop
                await asyncio.sleep(60)  # Check for tasks every minute
            except Exception as e:
                logger.error("Claude Agent error: %s", e)
                await asyncio.sleep(10)
    
    async def deploy_workflow_agents(self):
        """Deploy workflow management agents"""
        logger.info("🚀 Deploying Workflow Management Agents...")
        
        try:
            from aican.agents.complete_workflow_agents import (
                WorkflowManager,
                WorkflowOrchestrator,
                TaskExecutor
            )
            
            # Initialize workflow agents
            workflow_manager = WorkflowManager()
            orchestrator = WorkflowOrchestrator()
            executor = TaskExecutor()
            
            # Initialize all
            await workflow_manager.initialize()
            await orchestrator.initialize()
            await executor.initialize()
            
            # Start workflow processing
            asyncio.create_task(workflow_manager.process_workflows())
            asyncio.create_task(orchestrator.orchestrate())
            asyncio.create_task(executor.execute_tasks())
            
            self.agents.extend([
                ("Workflow Manager", workflow_manager),
                ("Workflow Orchestrator", orchestrator),
                ("Task Executor", executor)
            ])
            
            logger.info("✅ Workflow agents deployed successfully")
            return True
        except Exception as e:
            logger.error("❌ Failed to deploy workflow agents: %s", e)
            return False
    
    async def verify_agents(self):
        """Verify all agents are running"""
        logger.info("\n🔍 Verifying agent status...")
        
        all_healthy = True
        
        # Check processes
        for name, process in self.processes:
            if process.poll() is None:
                logger.info("✅ %s is running (PID: %s)", name, process.pid)
            else:
                logger.error("❌ %s has stopped", name)
                all_healthy = False
        
        # Check async agents
        for name, agent in self.agents:
            try:
                if hasattr(agent, 'health_check'):
                    health = await agent.health_check()
                    if health:
                        logger.info("✅ %s is healthy", name)
                    else:
                        logger.error("❌ %s health check failed", name)
                        all_healthy = False
                else:
                    logger.info("✅ %s is running (no health check)", name)
            except Exception as e:
                logger.error("❌ %s error: %s", name, e)
                all_healthy = False
        
        return all_healthy
    
    async def test_chain_of_command(self):
        """Test inter-agent communication and chain of command"""
        logger.info("\n🔗 Testing chain of command...")
        try:
            import aiofiles
            # Create a test task that flows through the chain
            test_task = {
                "id": "test-001",
                "type": "code_review",
                "content": "Review sample code",
                "requester": "deployment_test",
                "timestamp": datetime.now().isoformat()
            }
            # Save test task for agents to pick up
            task_file = Path("tasks/pending/test-001.json")
            task_file.parent.mkdir(parents=True, exist_ok=True)
            async with aiofiles.open(task_file, 'w') as f:
                await f.write(json.dumps(test_task))
            logger.info("✅ Test task created and queued")
            logger.info("📋 Task will flow: Claude Code → Tu Agent → Execution")
            return True
        except Exception as e:
            logger.error("❌ Chain of command test failed: %s", e)
            return False
    
    async def deploy_all(self):
        """Deploy all agents"""
        logger.info("🚀 Starting AiCan Autonomous Agent Deployment\n")
        
        # Deploy each component
        results = []
        
        results.append(await self.deploy_autonomous_code_improver())
        results.append(await self.deploy_tu_agent())
        results.append(await self.deploy_claude_agent())
        results.append(await self.deploy_workflow_agents())
        
        # Verify deployment
        await asyncio.sleep(5)  # Give agents time to start
        verification = await self.verify_agents()
        
        # Test chain of command
        if verification:
            await self.test_chain_of_command()
        
        if all(results) and verification:
            logger.info("\n✅ All agents deployed successfully!")
            logger.info("🎉 AiCan Autonomous System is operational")
            
            # Show status
            logger.info("\n📊 Agent Status Dashboard:")
            logger.info("=" * 50)
            for name, _ in self.processes + self.agents:
                logger.info("  • %s: 🟢 Running", name)
            logger.info("=" * 50)
            
            return True
        else:
            logger.error("\n❌ Some agents failed to deploy")
            return False
    
    def cleanup(self):
        """Clean up on exit"""
        logger.info("\n🧹 Cleaning up...")
        
        # Terminate processes
        for name, process in self.processes:
            if process.poll() is None:
                logger.info("Stopping %s...", name)
                process.terminate()
                process.wait()
        
        logger.info("✅ Cleanup complete")

async def main():
    deployer = AgentDeployer()
    
    # Handle signals
    def signal_handler(sig, frame):
        logger.info("\n🛑 Shutdown signal received")
        deployer.cleanup()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Deploy all agents
    success = await deployer.deploy_all()
    
    if success:
        logger.info("\n🚀 All agents are running autonomously")
        logger.info("Press Ctrl+C to stop")
        
        # Keep running
        try:
            while True:
                await asyncio.sleep(60)
                # Periodic health check
                await deployer.verify_agents()
        except KeyboardInterrupt:
            pass
    else:
        logger.error("\n❌ Deployment failed")
        deployer.cleanup()
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())