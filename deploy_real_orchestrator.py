#!/usr/bin/env python3
"""
Deploy REAL Claude Code Orchestrator with actual work execution
"""

import asyncio
import json
import subprocess
import os
import sys
from pathlib import Path
from datetime import datetime
import logging

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from aican.agents.claude_code_orchestrator import ClaudeCodeOrchestratorAgent, TaskType
from aican.agents.tu_orchestrator import TuOrchestratorAgent
from aican.agents.base_specialized_agent import AgentMessage, MessagePriority

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('data/claude_orchestrator/real_deployment.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('RealDeployment')

class RealClaudeDeployment:
    """Deploy real Claude Code instances with actual work"""
    
    def __init__(self):
        self.orchestrator = None
        self.tu_orchestrator = None
        self.data_dir = Path("data/claude_orchestrator")
        self.data_dir.mkdir(exist_ok=True)
        
        # Real tasks to execute
        self.real_tasks = [
            {
                "type": TaskType.FRONTEND,
                "description": "Analyze React components in the codebase",
                "command": "find . -name '*.tsx' -o -name '*.jsx' | head -20 | xargs grep -l 'import React'",
                "priority": MessagePriority.HIGH
            },
            {
                "type": TaskType.BACKEND,
                "description": "Analyze Python agent implementations",
                "command": "find aican/agents -name '*.py' | xargs grep -l 'class.*Agent'",
                "priority": MessagePriority.HIGH
            },
            {
                "type": TaskType.TESTING,
                "description": "Run accuracy tests on the system",
                "command": "python verify_claude_orchestrator_accuracy.py",
                "priority": MessagePriority.CRITICAL
            },
            {
                "type": TaskType.DOCUMENTATION,
                "description": "Generate documentation for orchestrator",
                "command": "grep -n 'def\\|class' aican/agents/claude_code_orchestrator.py | head -30",
                "priority": MessagePriority.NORMAL
            },
            {
                "type": TaskType.GENERAL,
                "description": "Analyze codebase structure",
                "command": "find . -type f -name '*.py' | wc -l",
                "priority": MessagePriority.NORMAL
            },
            {
                "type": TaskType.BACKEND,
                "description": "Check agent status files",
                "command": "ls -la data/agents/*.json 2>/dev/null | head -10",
                "priority": MessagePriority.HIGH
            },
            {
                "type": TaskType.TESTING,
                "description": "Verify deployment health",
                "command": "ps aux | grep -E 'python.*orchestrator' | grep -v grep",
                "priority": MessagePriority.HIGH
            },
            {
                "type": TaskType.FRONTEND,
                "description": "Check for UI components",
                "command": "find . -name '*.css' -o -name '*.scss' | head -10",
                "priority": MessagePriority.LOW
            }
        ]
    
    async def setup_orchestrators(self):
        """Initialize Tu and Claude orchestrators"""
        logger.info("Setting up orchestrators...")
        
        # Initialize Tu Orchestrator
        self.tu_orchestrator = TuOrchestratorAgent()
        await self.tu_orchestrator.initialize()
        logger.info("✓ Tu Orchestrator initialized")
        
        # Initialize Claude Code Orchestrator
        self.orchestrator = ClaudeCodeOrchestratorAgent()
        await self.orchestrator.initialize()
        logger.info("✓ Claude Code Orchestrator initialized")
        
        # Register with Tu
        self.tu_orchestrator.register_agent("claude_orchestrator", self.orchestrator)
        logger.info("✓ Registered with Tu Orchestrator")
    
    async def spawn_real_instances(self):
        """Spawn real Claude Code instances"""
        logger.info("\n" + "="*60)
        logger.info("SPAWNING REAL CLAUDE CODE INSTANCES")
        logger.info("="*60)
        
        instances = []
        instance_types = [
            (TaskType.FRONTEND, True),   # Use worktree
            (TaskType.BACKEND, True),    # Use worktree  
            (TaskType.TESTING, False),   # No worktree
            (TaskType.DOCUMENTATION, False)  # No worktree
        ]
        
        for task_type, use_worktree in instance_types:
            try:
                instance = await self.orchestrator.spawn_instance(
                    task_type=task_type,
                    use_worktree=use_worktree
                )
                
                if instance:
                    instances.append(instance)
                    logger.info(f"✓ Spawned {task_type.value} instance: {instance.instance_id}")
                    
                    # Save instance info
                    instance_file = self.data_dir / f"instance_{instance.instance_id}.json"
                    with open(instance_file, 'w') as f:
                        json.dump(instance.to_dict(), f, indent=2)
                else:
                    logger.warning(f"✗ Failed to spawn {task_type.value} instance")
                    
            except Exception as e:
                logger.error(f"Error spawning {task_type.value}: {e}")
        
        logger.info(f"\nSpawned {len(instances)}/{len(instance_types)} instances")
        return instances
    
    async def execute_real_task(self, task):
        """Execute a real task and capture output"""
        try:
            logger.info(f"\nExecuting: {task['description']}")
            
            # Run the actual command
            result = subprocess.run(
                task['command'],
                shell=True,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            # Log results
            if result.returncode == 0:
                output = result.stdout[:500]  # Truncate for logging
                logger.info(f"✓ Success: {output[:100]}...")
                return {"success": True, "output": output}
            else:
                logger.error(f"✗ Failed: {result.stderr[:100]}")
                return {"success": False, "error": result.stderr}
                
        except subprocess.TimeoutExpired:
            logger.warning("Task timed out")
            return {"success": False, "error": "timeout"}
        except Exception as e:
            logger.error(f"Task error: {e}")
            return {"success": False, "error": str(e)}
    
    async def distribute_real_tasks(self):
        """Distribute and execute real tasks"""
        logger.info("\n" + "="*60)
        logger.info("DISTRIBUTING REAL TASKS")
        logger.info("="*60)
        
        results = []
        
        for task in self.real_tasks:
            try:
                # Create task message
                task_msg = {
                    "type": task["type"].value,
                    "description": task["description"],
                    "command": task["command"],
                    "timestamp": datetime.now().isoformat()
                }
                
                # Distribute via orchestrator
                instance_id = await self.orchestrator.distribute_task(task_msg)
                
                if instance_id:
                    logger.info(f"→ Task assigned to instance {instance_id}")
                    
                    # Execute the real task
                    result = await self.execute_real_task(task)
                    results.append({
                        "task": task["description"],
                        "instance": instance_id,
                        "result": result
                    })
                    
                    # Update metrics
                    if result["success"]:
                        self.orchestrator.orchestration_metrics["tasks_completed"] += 1
                    else:
                        self.orchestrator.orchestration_metrics["tasks_failed"] += 1
                else:
                    logger.info(f"⏳ Task queued: {task['description']}")
                    
                # Small delay between tasks
                await asyncio.sleep(1)
                
            except Exception as e:
                logger.error(f"Error distributing task: {e}")
        
        return results
    
    async def monitor_real_activity(self):
        """Monitor real orchestrator activity"""
        logger.info("\n" + "="*60)
        logger.info("REAL-TIME MONITORING")
        logger.info("="*60)
        
        # Get current status
        status_msg = AgentMessage(
            sender="monitor",
            recipient="claude_orchestrator",
            action="instance_status",
            payload={},
            priority=MessagePriority.HIGH
        )
        
        response = await self.orchestrator.handle_message(status_msg)
        status = response.payload.get("status", {})
        
        # Display real status
        logger.info("\n📊 ORCHESTRATOR STATUS:")
        logger.info(f"  Active Instances: {len(status.get('instances', {}))}")
        logger.info(f"  Task Queue Size: {status.get('task_queue_size', 0)}")
        
        metrics = status.get('metrics', {})
        logger.info("\n📈 METRICS:")
        logger.info(f"  Tasks Completed: {metrics.get('tasks_completed', 0)}")
        logger.info(f"  Tasks Failed: {metrics.get('tasks_failed', 0)}")
        logger.info(f"  Conflicts Resolved: {metrics.get('conflicts_resolved', 0)}")
        logger.info(f"  Worktrees Created: {metrics.get('worktrees_created', 0)}")
        
        # Display instances
        instances = status.get('instances', {})
        if instances:
            logger.info("\n🖥️  INSTANCE DETAILS:")
            for inst_id, inst_data in instances.items():
                logger.info(f"  [{inst_id[:8]}] {inst_data['task_type']:12} "
                          f"Status: {inst_data['status']:8} "
                          f"Tasks: {inst_data['completed_tasks']}")
        
        # Save real status
        status_file = self.data_dir / "real_status.json"
        with open(status_file, 'w') as f:
            json.dump(status, f, indent=2)
        
        return status
    
    async def run_deployment(self):
        """Run the complete real deployment"""
        try:
            logger.info("\n" + "="*80)
            logger.info(" STARTING REAL CLAUDE CODE ORCHESTRATOR DEPLOYMENT ".center(80))
            logger.info("="*80)
            
            # Setup
            await self.setup_orchestrators()
            
            # Spawn instances
            instances = await self.spawn_real_instances()
            
            # Wait for instances to initialize
            await asyncio.sleep(2)
            
            # Distribute real tasks
            results = await self.distribute_real_tasks()
            
            # Monitor activity
            status = await self.monitor_real_activity()
            
            # Display results
            logger.info("\n" + "="*60)
            logger.info("TASK EXECUTION RESULTS")
            logger.info("="*60)
            
            success_count = sum(1 for r in results if r["result"]["success"])
            logger.info(f"\n✅ Successful: {success_count}/{len(results)}")
            logger.info(f"❌ Failed: {len(results) - success_count}/{len(results)}")
            
            # Keep running for monitoring
            logger.info("\n🎯 Real orchestrator is running!")
            logger.info("Monitor with: tail -f data/claude_orchestrator/real_deployment.log")
            
            # Background monitoring loop
            while True:
                await asyncio.sleep(30)
                await self.monitor_real_activity()
                
        except KeyboardInterrupt:
            logger.info("\n⏹️  Stopping orchestrator...")
        except Exception as e:
            logger.error(f"Deployment error: {e}")
            raise
        finally:
            if self.orchestrator:
                await self.orchestrator.cleanup()
            logger.info("Deployment stopped")

async def main():
    """Main entry point"""
    deployment = RealClaudeDeployment()
    await deployment.run_deployment()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n✋ Deployment interrupted")
    except Exception as e:
        print(f"❌ Deployment failed: {e}")