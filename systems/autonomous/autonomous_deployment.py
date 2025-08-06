#!/usr/bin/env python3
"""
Autonomous Agent Deployment System
Deploys all AiCan agents as autonomous, self-coordinating systems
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
from aican.orchestrator.core import AiCanOrchestrator


class AutonomousAgentNetwork:
    """Network of autonomous agents that can self-coordinate and operate independently"""
    
    def __init__(self):
        self.agents = {}
        self.orchestrator = AiCanOrchestrator()
        self.running = False
        self.coordination_interval = 30  # seconds
        self.health_check_interval = 15  # seconds
        self.task_queue = asyncio.Queue()
        self.agent_status = {}
        self.coordination_thread = None
        self.health_thread = None
        
        # Autonomous coordination rules
        self.coordination_rules = {
            "research": ["code", "data", "aios_workflow"],
            "code": ["testing", "deployment", "code_analysis"],
            "data": ["research", "monitoring"],
            "testing": ["code", "deployment"],
            "deployment": ["monitoring", "remote_monitoring"],
            "monitoring": ["research", "data"],
            "aios_workflow": ["research", "code", "data"],
            "vscode_remote": ["code", "ai_integration"],
            "remote_security": ["deployment", "monitoring"],
            "ai_integration": ["aios_workflow", "code"],
            "remote_monitoring": ["monitoring", "deployment"],
            "code_generation": ["code", "testing"],
            "code_analysis": ["code", "testing"],
            "test_generation": ["testing", "code"],
            "documentation": ["code", "deployment"]
        }
        
        # Task delegation matrix
        self.task_delegation = {
            "research_task": "research",
            "code_task": "code",
            "data_task": "data", 
            "test_task": "testing",
            "deploy_task": "deployment",
            "monitor_task": "monitoring",
            "workflow_task": "aios_workflow",
            "remote_task": "vscode_remote",
            "security_task": "remote_security",
            "ai_task": "ai_integration",
            "generation_task": "code_generation",
            "analysis_task": "code_analysis",
            "doc_task": "documentation"
        }
        
    async def initialize(self):
        """Initialize all autonomous agents"""
        print("🤖 Initializing Autonomous Agent Network")
        print("=" * 50)
        
        # Create all available agents
        for agent_type in AGENT_REGISTRY.keys():
            try:
                agent = create_agent(agent_type)
                self.agents[agent_type] = agent
                self.agent_status[agent_type] = {
                    "status": "initialized",
                    "last_heartbeat": datetime.now(),
                    "tasks_completed": 0,
                    "tasks_failed": 0,
                    "coordination_score": 1.0,
                    "autonomy_level": "full"
                }
                print(f"  ✓ {agent_type} agent initialized")
            except Exception as e:
                print(f"  ✗ {agent_type} agent failed: {e}")
        
        # Initialize orchestrator
        await self.orchestrator.initialize()
        print(f"\n🎯 {len(self.agents)} autonomous agents ready")
        print("🔗 Inter-agent coordination enabled")
        
    async def start_autonomous_operation(self):
        """Start all agents in autonomous mode"""
        print("\n🚀 Starting Autonomous Operation")
        print("=" * 40)
        
        self.running = True
        
        # Start coordination system
        self.coordination_thread = threading.Thread(target=self._coordination_loop, daemon=True)
        self.coordination_thread.start()
        
        # Start health monitoring
        self.health_thread = threading.Thread(target=self._health_monitor_loop, daemon=True)
        self.health_thread.start()
        
        # Start each agent's autonomous operation
        for agent_type, agent in self.agents.items():
            try:
                # Create autonomous task for each agent
                autonomous_task = self._create_autonomous_task(agent_type)
                await self.task_queue.put((agent_type, autonomous_task))
                self.agent_status[agent_type]["status"] = "autonomous"
                print(f"  🤖 {agent_type} agent now autonomous")
            except Exception as e:
                print(f"  ⚠️  {agent_type} agent autonomy failed: {e}")
                self.agent_status[agent_type]["status"] = "error"
        
        # Start task processing
        await self._process_tasks()
        
    def _coordination_loop(self):
        """Background coordination between agents"""
        while self.running:
            try:
                self._coordinate_agents()
                time.sleep(self.coordination_interval)
            except Exception as e:
                print(f"Coordination error: {e}")
                time.sleep(5)
    
    def _health_monitor_loop(self):
        """Background health monitoring"""
        while self.running:
            try:
                self._monitor_agent_health()
                time.sleep(self.health_check_interval)
            except Exception as e:
                print(f"Health monitor error: {e}")
                time.sleep(5)
    
    def _coordinate_agents(self):
        """Coordinate tasks between agents"""
        now = datetime.now()
        
        for agent_type, status in self.agent_status.items():
            if status["status"] == "autonomous":
                # Check if agent needs coordination
                coordination_partners = self.coordination_rules.get(agent_type, [])
                
                for partner in coordination_partners:
                    if partner in self.agent_status:
                        partner_status = self.agent_status[partner]
                        
                        # Create coordination task if both agents are healthy
                        if (partner_status["status"] == "autonomous" and 
                            status["coordination_score"] > 0.7 and
                            partner_status["coordination_score"] > 0.7):
                            
                            self._create_coordination_task(agent_type, partner)
    
    def _monitor_agent_health(self):
        """Monitor health of all agents"""
        now = datetime.now()
        
        for agent_type, status in self.agent_status.items():
            # Update coordination scores based on performance
            if status["tasks_completed"] > 0:
                success_rate = status["tasks_completed"] / (status["tasks_completed"] + status["tasks_failed"])
                status["coordination_score"] = min(1.0, success_rate * 1.2)
            
            # Check heartbeat
            time_since_heartbeat = (now - status["last_heartbeat"]).seconds
            if time_since_heartbeat > 60:
                status["status"] = "disconnected"
                print(f"⚠️  {agent_type} agent disconnected")
            
            # Update heartbeat
            status["last_heartbeat"] = now
    
    def _create_autonomous_task(self, agent_type: str) -> Task:
        """Create an autonomous operation task for an agent"""
        return Task(
            id=f"autonomous_{agent_type}_{int(time.time())}",
            description=f"Autonomous operation for {agent_type} agent",
            priority=TaskPriority.MEDIUM,
            status=TaskStatus.PENDING,
            assigned_to=agent_type,
            dependencies=[],
            artifacts=[],
            metrics={},
            created_at=datetime.now(),
            updated_at=datetime.now(),
            completed_at=None,
            error=None
        )
    
    def _create_coordination_task(self, agent1: str, agent2: str):
        """Create coordination task between two agents"""
        task = Task(
            id=f"coord_{agent1}_{agent2}_{int(time.time())}",
            description=f"Coordination task between {agent1} and {agent2}",
            priority=TaskPriority.LOW,
            status=TaskStatus.PENDING,
            assigned_to=agent1,
            dependencies=[],
            artifacts=[],
            metrics={"coordination_partner": agent2},
            created_at=datetime.now(),
            updated_at=datetime.now(),
            completed_at=None,
            error=None
        )
        
        # Add to queue asynchronously
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(self.task_queue.put((agent1, task)))
            loop.close()
        except:
            pass  # Queue might be full or unavailable
    
    async def _process_tasks(self):
        """Process tasks from the queue autonomously"""
        print("\n🔄 Starting autonomous task processing...")
        
        while self.running:
            try:
                # Get task from queue with timeout
                agent_type, task = await asyncio.wait_for(
                    self.task_queue.get(), timeout=5.0
                )
                
                # Process task with the appropriate agent
                if agent_type in self.agents:
                    await self._execute_task(agent_type, task)
                
            except asyncio.TimeoutError:
                # No tasks, create new autonomous tasks
                await self._generate_autonomous_tasks()
                await asyncio.sleep(10)
            except Exception as e:
                print(f"Task processing error: {e}")
                await asyncio.sleep(5)
    
    async def _execute_task(self, agent_type: str, task: Task):
        """Execute a task with the specified agent"""
        try:
            agent = self.agents[agent_type]
            
            # Create agent state
            state = AiCanAgentState(
                task_id=task.id,
                workflow_id=f"autonomous_{agent_type}",
                current_step="execution",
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
                messages=[{"role": "system", "content": f"Autonomous task: {task.description}"}],
                iteration=0,
                max_iterations=5,
                status="active"
            )
            
            # Execute task
            result = await agent.run(state)
            
            if result.get("success", False):
                self.agent_status[agent_type]["tasks_completed"] += 1
                print(f"✓ {agent_type}: {task.description[:50]}...")
            else:
                self.agent_status[agent_type]["tasks_failed"] += 1
                print(f"✗ {agent_type}: Task failed - {result.get('error', 'Unknown error')}")
                
        except Exception as e:
            self.agent_status[agent_type]["tasks_failed"] += 1
            print(f"✗ {agent_type}: Execution error - {e}")
    
    async def _generate_autonomous_tasks(self):
        """Generate new autonomous tasks for agents"""
        for agent_type in self.agents:
            if self.agent_status[agent_type]["status"] == "autonomous":
                # Create a new autonomous task
                task = self._create_autonomous_task(agent_type)
                await self.task_queue.put((agent_type, task))
    
    def get_status_report(self) -> Dict[str, Any]:
        """Get comprehensive status report"""
        total_completed = sum(status["tasks_completed"] for status in self.agent_status.values())
        total_failed = sum(status["tasks_failed"] for status in self.agent_status.values())
        
        return {
            "network_status": "autonomous" if self.running else "stopped",
            "total_agents": len(self.agents),
            "active_agents": len([s for s in self.agent_status.values() if s["status"] == "autonomous"]),
            "total_tasks_completed": total_completed,
            "total_tasks_failed": total_failed,
            "success_rate": total_completed / (total_completed + total_failed) if (total_completed + total_failed) > 0 else 0,
            "agents": self.agent_status,
            "coordination_active": self.coordination_thread and self.coordination_thread.is_alive(),
            "health_monitoring": self.health_thread and self.health_thread.is_alive(),
            "last_update": datetime.now().isoformat()
        }
    
    async def shutdown(self):
        """Gracefully shutdown the autonomous network"""
        print("\n🛑 Shutting down autonomous agent network...")
        self.running = False
        
        # Wait for threads to finish
        if self.coordination_thread:
            self.coordination_thread.join(timeout=5)
        if self.health_thread:
            self.health_thread.join(timeout=5)
        
        print("✓ Autonomous network shutdown complete")


async def main():
    """Main entry point for autonomous deployment"""
    # Set up signal handlers for graceful shutdown
    network = AutonomousAgentNetwork()
    
    def signal_handler(signum, frame):
        print(f"\nReceived signal {signum}")
        asyncio.create_task(network.shutdown())
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # Initialize and start autonomous operation
        await network.initialize()
        
        print("\n" + "="*60)
        print("🎯 AUTONOMOUS AGENT NETWORK OPERATIONAL")
        print("="*60)
        print("• All agents operating independently")
        print("• Inter-agent coordination active")
        print("• Self-healing and monitoring enabled")
        print("• Press Ctrl+C to shutdown gracefully")
        print("="*60)
        
        # Start autonomous operation
        await network.start_autonomous_operation()
        
    except KeyboardInterrupt:
        await network.shutdown()
    except Exception as e:
        print(f"Fatal error: {e}")
        await network.shutdown()
        sys.exit(1)


if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run autonomous deployment
    asyncio.run(main())