#!/usr/bin/env python3
"""
Simplified Autonomous Agent Deployment
Deploys all agents as autonomous systems without orchestrator dependency
"""

import asyncio
import json
import logging
import signal
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any
import threading
import time

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from aican.agents.registry import AGENT_REGISTRY, create_agent
from aican.state.models import AiCanAgentState, Task, TaskPriority, TaskStatus


class SimpleAutonomousNetwork:
    """Simplified autonomous agent network"""
    
    def __init__(self):
        self.agents = {}
        self.running = False
        self.agent_status = {}
        self.task_counter = 0
        
        # Task types each agent can handle autonomously
        self.agent_capabilities = {
            "research": ["analyze", "investigate", "gather_info", "search"],
            "code": ["generate", "refactor", "debug", "review"],
            "data": ["process", "analyze", "transform", "visualize"],
            "testing": ["unit_test", "integration_test", "validate", "verify"],
            "deployment": ["deploy", "configure", "setup", "monitor"],
            "monitoring": ["track", "alert", "report", "analyze"],
            "aios_workflow": ["orchestrate", "coordinate", "manage", "optimize"],
            "vscode_remote": ["connect", "setup", "configure", "manage"],
            "remote_security": ["secure", "audit", "protect", "scan"],
            "ai_integration": ["integrate", "enhance", "optimize", "automate"],
            "remote_monitoring": ["monitor", "track", "report", "alert"],
            "code_generation": ["generate", "create", "build", "develop"],
            "code_analysis": ["analyze", "review", "audit", "optimize"],
            "test_generation": ["generate_tests", "create_scenarios", "validate"],
            "documentation": ["document", "explain", "guide", "describe"]
        }
        
    async def initialize_agents(self):
        """Initialize all autonomous agents"""
        print("🤖 Deploying Autonomous Agent Network")
        print("=" * 50)
        
        for agent_type in AGENT_REGISTRY.keys():
            try:
                agent = create_agent(agent_type)
                self.agents[agent_type] = agent
                self.agent_status[agent_type] = {
                    "status": "autonomous",
                    "tasks_completed": 0,
                    "last_activity": datetime.now(),
                    "capabilities": self.agent_capabilities.get(agent_type, [])
                }
                print(f"  🤖 {agent_type} → AUTONOMOUS")
            except Exception as e:
                print(f"  ❌ {agent_type} → FAILED: {e}")
        
        print(f"\n✅ {len(self.agents)} agents deployed autonomously")
        return len(self.agents)
    
    async def run_autonomous_tasks(self):
        """Run autonomous tasks for all agents"""
        print("\n🔄 Starting Autonomous Task Execution")
        print("=" * 45)
        
        self.running = True
        
        # Create tasks for each agent
        tasks = []
        for agent_type in self.agents:
            task = asyncio.create_task(self._agent_autonomous_loop(agent_type))
            tasks.append(task)
        
        # Run all agents concurrently
        try:
            await asyncio.gather(*tasks)
        except KeyboardInterrupt:
            print("\n🛑 Shutting down autonomous network...")
            self.running = False
            
            # Cancel all tasks
            for task in tasks:
                task.cancel()
            
            # Wait for cleanup
            await asyncio.gather(*tasks, return_exceptions=True)
    
    async def _agent_autonomous_loop(self, agent_type: str):
        """Autonomous execution loop for a single agent"""
        agent = self.agents[agent_type]
        
        while self.running:
            try:
                # Generate autonomous task
                task = self._generate_autonomous_task(agent_type)
                
                # Execute task
                result = await self._execute_autonomous_task(agent, task, agent_type)
                
                # Update status
                if result.get("success", False):
                    self.agent_status[agent_type]["tasks_completed"] += 1
                    self.agent_status[agent_type]["last_activity"] = datetime.now()
                    print(f"✅ {agent_type}: Task completed ({self.agent_status[agent_type]['tasks_completed']} total)")
                else:
                    print(f"⚠️  {agent_type}: Task failed - {result.get('error', 'Unknown error')}")
                
                # Wait before next task (staggered timing)
                await asyncio.sleep(5 + (hash(agent_type) % 10))
                
            except asyncio.CancelledError:
                print(f"🛑 {agent_type} autonomous loop cancelled")
                break
            except Exception as e:
                print(f"❌ {agent_type} error: {e}")
                await asyncio.sleep(10)
    
    def _generate_autonomous_task(self, agent_type: str) -> Task:
        """Generate an autonomous task for the agent"""
        capabilities = self.agent_capabilities.get(agent_type, ["process"])
        capability = capabilities[self.task_counter % len(capabilities)]
        
        self.task_counter += 1
        
        return Task(
            id=f"auto_{agent_type}_{self.task_counter}",
            description=f"Autonomous {capability} task for {agent_type}",
            priority=TaskPriority.MEDIUM,
            status=TaskStatus.PENDING,
            assigned_to=agent_type,
            dependencies=[],
            artifacts=[],
            metrics={"autonomous": True, "capability": capability},
            created_at=datetime.now(),
            updated_at=datetime.now(),
            completed_at=None,
            error=None
        )
    
    async def _execute_autonomous_task(self, agent, task: Task, agent_type: str) -> Dict[str, Any]:
        """Execute autonomous task with the agent"""
        try:
            # Create minimal agent state
            state = AiCanAgentState(
                task_id=task.id,
                workflow_id=f"autonomous_{agent_type}",
                current_step="autonomous_execution",
                accumulated_data={},
                decisions_made=[],
                next_steps=[],
                artifacts={},
                confidence_scores={},
                error_log=[],
                metadata={"autonomous": True, "agent_type": agent_type},
                tasks=[task],
                agent_memories={},
                shared_context={},
                messages=[{
                    "role": "system", 
                    "content": f"Execute autonomous {task.description}"
                }],
                iteration=0,
                max_iterations=3,
                status="active"
            )
            
            # Execute with timeout
            result = await asyncio.wait_for(agent.run(state), timeout=30.0)
            return result
            
        except asyncio.TimeoutError:
            return {"success": False, "error": "Task timeout"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_status(self) -> Dict[str, Any]:
        """Get network status"""
        total_tasks = sum(status["tasks_completed"] for status in self.agent_status.values())
        
        return {
            "network_status": "autonomous" if self.running else "stopped",
            "total_agents": len(self.agents),
            "total_tasks_completed": total_tasks,
            "agents": {
                agent_type: {
                    "status": status["status"],
                    "tasks_completed": status["tasks_completed"],
                    "capabilities": status["capabilities"],
                    "last_activity": status["last_activity"].isoformat()
                }
                for agent_type, status in self.agent_status.items()
            },
            "last_update": datetime.now().isoformat()
        }


async def main():
    """Main deployment function"""
    network = SimpleAutonomousNetwork()
    
    # Handle Ctrl+C gracefully
    def signal_handler(signum, frame):
        print(f"\nReceived signal {signum}")
        network.running = False
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # Initialize all agents
        agent_count = await network.initialize_agents()
        
        if agent_count == 0:
            print("❌ No agents could be initialized")
            return
        
        print("\n" + "="*60)
        print("🎯 AUTONOMOUS AGENT NETWORK OPERATIONAL")
        print("="*60)
        print(f"• {agent_count} agents running independently")
        print("• Each agent executing autonomous tasks")
        print("• Self-managing and self-healing")
        print("• Press Ctrl+C to shutdown")
        print("="*60)
        
        # Start autonomous operation
        await network.run_autonomous_tasks()
        
        # Final status
        print("\n📊 Final Status:")
        status = network.get_status()
        print(f"Total tasks completed: {status['total_tasks_completed']}")
        
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.WARNING,  # Reduce noise
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # Run autonomous deployment
    asyncio.run(main())