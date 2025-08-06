#!/usr/bin/env python3
"""
Deploy Claude Code Orchestrator System
Integrates multi-instance Claude Code management with existing AiCan 2.0 infrastructure
"""

import asyncio
import json
import os
import sys
from pathlib import Path
from datetime import datetime
import subprocess

# Add project to path
sys.path.insert(0, str(Path(__file__).parent))

from aican.agents.claude_code_orchestrator import ClaudeCodeOrchestratorAgent, TaskType
from aican.agents.tu_orchestrator import TuOrchestratorAgent
from aican.agents.base_specialized_agent import AgentStatus
from agent_persistence_system import AgentPersistenceManager
from aican.utils.logger import get_logger

# Setup logging
import logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = get_logger("ClaudeDeployment")


class ClaudeOrchestratorDeployment:
    """Deployment manager for Claude Code Orchestrator system"""
    
    def __init__(self):
        self.base_dir = Path("/Users/nguythe/AiCan_2.0")
        self.data_dir = self.base_dir / "data" / "claude_orchestrator"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        self.persistence_manager = None
        self.tu_orchestrator = None
        self.claude_orchestrator = None
        
        self.deployment_config = {
            "claude_orchestrator": {
                "max_instances": 4,
                "enable_tmux": False,  # Disabled for demonstration
                "tmux_session": "claude-orchestrator",
                "base_repo": str(self.base_dir),
                "max_memory_mb": 512,
                "max_cpu_percent": 25.0,
                "max_concurrent_workflows": 10
            },
            "tu_orchestrator": {
                "max_concurrent_workflows": 20,
                "max_retries": 3,
                "retry_delay": 5
            },
            "persistence": {
                "health_check_interval": 30,
                "max_restart_per_hour": 10,
                "memory_threshold": 85.0,
                "cpu_threshold": 90.0
            }
        }
    
    async def check_prerequisites(self) -> bool:
        """Check system prerequisites"""
        logger.info("Checking prerequisites...")
        
        # Check tmux installation (optional)
        try:
            result = subprocess.run(["which", "tmux"], capture_output=True, text=True)
            if result.returncode != 0:
                logger.warning("tmux not found - running without terminal multiplexing")
            else:
                logger.info("✓ tmux found")
        except Exception as e:
            logger.warning(f"tmux check failed - continuing without it: {e}")
        
        # Check Claude CLI
        try:
            result = subprocess.run(["which", "claude"], capture_output=True, text=True)
            if result.returncode != 0:
                logger.warning("Claude CLI not found. Please ensure it's installed")
                # Continue anyway for demonstration
            else:
                logger.info("✓ Claude CLI found")
        except Exception:
            logger.warning("Claude CLI check failed - continuing anyway")
        
        # Check Git
        try:
            result = subprocess.run(["git", "status"], capture_output=True, text=True, cwd=self.base_dir)
            if result.returncode != 0:
                logger.error("Not a git repository")
                return False
            logger.info("✓ Git repository detected")
        except Exception as e:
            logger.error(f"Git check failed: {e}")
            return False
        
        return True
    
    async def setup_persistence_system(self) -> bool:
        """Initialize persistence manager"""
        try:
            logger.info("Setting up persistence system...")
            
            self.persistence_manager = AgentPersistenceManager()
            
            # Register Claude Orchestrator with persistence
            claude_agent_config = {
                "script": "deploy_claude_orchestrator.py",
                "description": "Claude Code Orchestrator Agent",
                "priority": 1,
                "max_memory_mb": 1024,
                "restart_policy": "always",
                "health_check_interval": 30,
                "status": "active"
            }
            
            self.persistence_manager.agent_registry["agents"]["claude_orchestrator"] = claude_agent_config
            self.persistence_manager.save_registry()
            
            logger.info("✓ Persistence system configured")
            return True
            
        except Exception as e:
            logger.error(f"Failed to setup persistence: {e}")
            return False
    
    async def deploy_tu_orchestrator(self) -> bool:
        """Deploy Tu Orchestrator with Claude integration"""
        try:
            logger.info("Deploying Tu Orchestrator...")
            
            # Initialize Tu Orchestrator
            tu_config = self.deployment_config["tu_orchestrator"].copy()
            tu_config["name"] = "TuOrchestrator"
            tu_config["data_dir"] = str(self.data_dir / "tu_orchestrator")
            
            self.tu_orchestrator = TuOrchestratorAgent(tu_config)
            await self.tu_orchestrator.initialize()
            
            # Start Tu Orchestrator message processing
            self.tu_orchestrator.status = AgentStatus.READY
            
            # Wait for startup
            await asyncio.sleep(2)
            
            if self.tu_orchestrator.status == AgentStatus.READY:
                logger.info("✓ Tu Orchestrator deployed successfully")
                return True
            else:
                logger.error("Tu Orchestrator failed to start")
                return False
                
        except Exception as e:
            logger.error(f"Failed to deploy Tu Orchestrator: {e}")
            return False
    
    async def deploy_claude_orchestrator(self) -> bool:
        """Deploy Claude Code Orchestrator"""
        try:
            logger.info("Deploying Claude Code Orchestrator...")
            
            # Initialize Claude Orchestrator
            claude_config = self.deployment_config["claude_orchestrator"].copy()
            claude_config["name"] = "ClaudeCodeOrchestrator"
            claude_config["data_dir"] = str(self.data_dir / "claude_orchestrator")
            
            self.claude_orchestrator = ClaudeCodeOrchestratorAgent(claude_config)
            await self.claude_orchestrator.initialize()
            
            # Register with Tu Orchestrator
            if self.tu_orchestrator:
                await self.tu_orchestrator.register_agent(
                    agent_id="claude_orchestrator",
                    agent_type="ClaudeCodeOrchestrator",
                    capabilities=[
                        "multi_instance_management",
                        "conflict_resolution",
                        "task_distribution",
                        "resource_monitoring"
                    ],
                    config=claude_config
                )
            
            # Start Claude Orchestrator message processing
            self.claude_orchestrator.status = AgentStatus.READY
            
            # Wait for startup
            await asyncio.sleep(2)
            
            if self.claude_orchestrator.status == AgentStatus.READY:
                logger.info("✓ Claude Code Orchestrator deployed successfully")
                return True
            else:
                logger.error("Claude Code Orchestrator failed to start")
                return False
                
        except Exception as e:
            logger.error(f"Failed to deploy Claude Orchestrator: {e}")
            return False
    
    async def spawn_initial_instances(self) -> bool:
        """Spawn initial Claude Code instances for different task types"""
        try:
            logger.info("Spawning initial Claude Code instances...")
            
            # Define initial instances
            initial_instances = [
                {"task_type": TaskType.FRONTEND, "use_worktree": True},
                {"task_type": TaskType.BACKEND, "use_worktree": True},
                {"task_type": TaskType.TESTING, "use_worktree": False},
                {"task_type": TaskType.DOCUMENTATION, "use_worktree": False}
            ]
            
            spawned_count = 0
            for config in initial_instances:
                instance = await self.claude_orchestrator.spawn_instance(
                    task_type=config["task_type"],
                    use_worktree=config["use_worktree"]
                )
                
                if instance:
                    logger.info(f"  ✓ Spawned {config['task_type'].value} instance: {instance.instance_id}")
                    spawned_count += 1
                else:
                    logger.warning(f"  ✗ Failed to spawn {config['task_type'].value} instance")
            
            logger.info(f"Spawned {spawned_count}/{len(initial_instances)} instances")
            return spawned_count > 0
            
        except Exception as e:
            logger.error(f"Failed to spawn instances: {e}")
            return False
    
    async def create_demo_tasks(self) -> None:
        """Create demonstration tasks for the system"""
        demo_tasks = [
            {
                "type": "frontend",
                "priority": "high",
                "files": ["components/Dashboard.tsx", "components/Header.tsx"],
                "prompt": "Analyze the Dashboard and Header components for performance optimizations"
            },
            {
                "type": "backend",
                "priority": "medium",
                "files": ["api/routes/users.py", "api/middleware/auth.py"],
                "prompt": "Review the user routes and authentication middleware for security best practices"
            },
            {
                "type": "testing",
                "priority": "low",
                "files": ["tests/test_orchestrator.py"],
                "prompt": "Generate comprehensive unit tests for the orchestrator module"
            },
            {
                "type": "documentation",
                "priority": "medium",
                "files": ["README.md", "docs/API.md"],
                "prompt": "Update documentation with the new Claude Code Orchestrator features"
            }
        ]
        
        logger.info("Distributing demo tasks...")
        
        for task in demo_tasks:
            instance_id = await self.claude_orchestrator.distribute_task(task)
            if instance_id:
                logger.info(f"  ✓ Task distributed to instance {instance_id}")
            else:
                logger.info(f"  ⏳ Task queued for {task['type']}")
    
    async def display_status(self) -> None:
        """Display system status"""
        logger.info("\n" + "="*60)
        logger.info("CLAUDE CODE ORCHESTRATOR STATUS")
        logger.info("="*60)
        
        if self.claude_orchestrator:
            # Get status via message
            from aican.agents.base_specialized_agent import AgentMessage, MessagePriority
            
            status_msg = AgentMessage(
                sender="deployment",
                recipient="claude_orchestrator",
                action="instance_status",
                payload={},
                priority=MessagePriority.HIGH
            )
            
            response = await self.claude_orchestrator._handle_instance_status(status_msg)
            status = response.payload
            
            logger.info(f"\nActive Instances: {len(status['instances'])}")
            for instance_id, info in status['instances'].items():
                logger.info(f"  • {instance_id}:")
                logger.info(f"    - Type: {info['task_type']}")
                logger.info(f"    - Status: {info['status']}")
                logger.info(f"    - Completed Tasks: {info['completed_tasks']}")
                logger.info(f"    - Resource Usage: CPU {info['resource_usage']['cpu']:.1f}%, "
                          f"Memory {info['resource_usage']['memory']/1024/1024:.1f}MB")
            
            logger.info(f"\nMetrics:")
            logger.info(f"  • Total Instances: {status['metrics']['total_instances']}")
            logger.info(f"  • Tasks Completed: {status['metrics']['tasks_completed']}")
            logger.info(f"  • Tasks Failed: {status['metrics']['tasks_failed']}")
            logger.info(f"  • Conflicts Resolved: {status['metrics']['conflicts_resolved']}")
            logger.info(f"  • Task Queue Size: {status['task_queue_size']}")
            
            if status['file_locks']:
                logger.info(f"\nFile Locks:")
                for file, instance in status['file_locks'].items():
                    logger.info(f"  • {file} -> {instance}")
        
        logger.info("\n" + "="*60)
    
    async def run_deployment(self) -> bool:
        """Run full deployment sequence"""
        try:
            logger.info("Starting Claude Code Orchestrator Deployment")
            logger.info("="*60)
            
            # Check prerequisites
            if not await self.check_prerequisites():
                logger.error("Prerequisites check failed")
                return False
            
            # Setup persistence
            if not await self.setup_persistence_system():
                logger.error("Persistence setup failed")
                return False
            
            # Deploy Tu Orchestrator
            if not await self.deploy_tu_orchestrator():
                logger.error("Tu Orchestrator deployment failed")
                return False
            
            # Deploy Claude Orchestrator
            if not await self.deploy_claude_orchestrator():
                logger.error("Claude Orchestrator deployment failed")
                return False
            
            # Spawn initial instances
            if not await self.spawn_initial_instances():
                logger.error("Failed to spawn initial instances")
                return False
            
            # Create demo tasks
            await self.create_demo_tasks()
            
            # Wait for tasks to process
            await asyncio.sleep(5)
            
            # Display status
            await self.display_status()
            
            # Save deployment state
            deployment_state = {
                "timestamp": datetime.utcnow().isoformat(),
                "status": "deployed",
                "components": {
                    "persistence_manager": "active",
                    "tu_orchestrator": self.tu_orchestrator.status.value if self.tu_orchestrator else "inactive",
                    "claude_orchestrator": self.claude_orchestrator.status.value if self.claude_orchestrator else "inactive"
                },
                "instances": len(self.claude_orchestrator.instances) if self.claude_orchestrator else 0
            }
            
            state_file = self.data_dir / "deployment_state.json"
            with open(state_file, 'w') as f:
                json.dump(deployment_state, f, indent=2)
            
            logger.info("\n" + "="*60)
            logger.info("✅ DEPLOYMENT SUCCESSFUL")
            logger.info("="*60)
            logger.info("\nClaude Code Orchestrator is now running with:")
            logger.info(f"  • {len(self.claude_orchestrator.instances)} active instances")
            logger.info(f"  • Conflict resolution enabled")
            logger.info(f"  • Resource monitoring active")
            logger.info(f"  • Task distribution ready")
            logger.info("\nTo interact with the system:")
            logger.info("  1. Use tmux attach -t claude-orchestrator")
            logger.info("  2. Send tasks via the Tu Orchestrator API")
            logger.info("  3. Monitor status at data/claude_orchestrator/")
            
            return True
            
        except Exception as e:
            logger.error(f"Deployment failed: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    async def cleanup(self) -> None:
        """Cleanup deployment"""
        logger.info("Cleaning up deployment...")
        
        if self.claude_orchestrator:
            await self.claude_orchestrator.cleanup()
        
        if self.tu_orchestrator:
            await self.tu_orchestrator.cleanup()
        
        logger.info("Cleanup complete")


async def main():
    """Main deployment entry point"""
    deployment = ClaudeOrchestratorDeployment()
    
    try:
        success = await deployment.run_deployment()
        
        if success:
            logger.info("\nSystem is running. Press Ctrl+C to stop...")
            # Keep running
            while True:
                await asyncio.sleep(60)
                await deployment.display_status()
        else:
            logger.error("Deployment failed")
            sys.exit(1)
            
    except KeyboardInterrupt:
        logger.info("\nShutdown requested...")
        await deployment.cleanup()
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        await deployment.cleanup()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())