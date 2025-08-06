#!/usr/bin/env python3
"""
Base Deployment Classes
Consolidated common functionality from multiple deployment scripts
"""

import asyncio
import json
import logging
import signal
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
import threading
import time

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from aican.agents.registry import AGENT_REGISTRY, create_agent
from aican.state.models import AiCanAgentState, Task, TaskPriority, TaskStatus


class BaseDeployment:
    """Base class for deployment operations"""
    
    def __init__(self, name: str = "base_deployment"):
        self.name = name
        self.start_time = datetime.now()
        self.deployment_id = f"{name}_{int(time.time())}"
        self.status = "initialized"
        self.logs = []
        
        # Setup logging
        self.setup_logging()
    
    def setup_logging(self):
        """Setup deployment logging"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(f"deployment_{self.deployment_id}.log"),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(self.name)
    
    def log(self, message: str, level: str = "info"):
        """Log a deployment message"""
        timestamp = datetime.now().isoformat()
        log_entry = {
            "timestamp": timestamp,
            "level": level,
            "message": message
        }
        self.logs.append(log_entry)
        
        # Also log to Python logger
        getattr(self.logger, level.lower(), self.logger.info)(message)
    
    def set_status(self, status: str):
        """Update deployment status"""
        self.status = status
        self.log(f"Status changed to: {status}")
    
    def generate_report(self) -> Dict[str, Any]:
        """Generate deployment report"""
        duration = datetime.now() - self.start_time
        
        return {
            "deployment_id": self.deployment_id,
            "name": self.name,
            "status": self.status,
            "start_time": self.start_time.isoformat(),
            "duration_seconds": duration.total_seconds(),
            "logs_count": len(self.logs),
            "logs": self.logs[-10:] if len(self.logs) > 10 else self.logs  # Last 10 logs
        }
    
    def save_report(self, filename: Optional[str] = None):
        """Save deployment report to file"""
        if not filename:
            filename = f"deployment_report_{self.deployment_id}.json"
        
        report = self.generate_report()
        with open(filename, 'w') as f:
            json.dump(report, f, indent=2)
        
        self.log(f"Report saved to {filename}")


class AutonomousAgentNetworkBase(BaseDeployment):
    """Base class for autonomous agent networks"""
    
    def __init__(self, name: str = "autonomous_network"):
        super().__init__(name)
        self.agents = {}
        self.running = False
        self.agent_status = {}
        self.task_counter = 0
        self.coordination_interval = 30  # seconds
        self.health_check_interval = 15  # seconds
        
        # Agent capabilities mapping
        self.agent_capabilities = {
            "research": ["analyze", "investigate", "gather_info", "search"],
            "code": ["generate", "refactor", "debug", "review"],
            "data": ["process", "analyze", "transform", "visualize"],
            "testing": ["unit_test", "integration_test", "validate", "verify"],
            "deployment": ["deploy", "configure", "setup", "monitor"],
            "monitoring": ["track", "alert", "report", "dashboard"]
        }
        
        # Setup signal handlers
        self.setup_signal_handlers()
    
    def setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown"""
        def signal_handler(signum, frame):
            self.log(f"Received signal {signum}, shutting down gracefully...")
            self.shutdown()
            sys.exit(0)
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    async def initialize_agents(self, agent_types: List[str] = None):
        """Initialize specified agents or all available agents"""
        if agent_types is None:
            agent_types = list(AGENT_REGISTRY.keys())
        
        self.log(f"Initializing {len(agent_types)} agents: {agent_types}")
        
        for agent_type in agent_types:
            try:
                if agent_type in AGENT_REGISTRY:
                    agent = create_agent(agent_type)
                    self.agents[agent_type] = agent
                    self.agent_status[agent_type] = {
                        "status": "initialized",
                        "last_heartbeat": time.time(),
                        "tasks_completed": 0,
                        "tasks_failed": 0
                    }
                    self.log(f"✅ Agent '{agent_type}' initialized successfully")
                else:
                    self.log(f"❌ Unknown agent type: {agent_type}", "warning")
            except Exception as e:
                self.log(f"❌ Failed to initialize agent '{agent_type}': {str(e)}", "error")
    
    async def start_network(self):
        """Start the autonomous agent network"""
        self.set_status("starting")
        self.running = True
        
        # Start coordination and health monitoring
        coordination_task = asyncio.create_task(self.coordination_loop())
        health_task = asyncio.create_task(self.health_monitoring_loop())
        
        self.log("🚀 Autonomous agent network started successfully")
        self.set_status("running")
        
        # Wait for tasks to complete or interruption
        try:
            await asyncio.gather(coordination_task, health_task)
        except KeyboardInterrupt:
            self.log("Received interrupt signal")
        finally:
            await self.shutdown()
    
    async def coordination_loop(self):
        """Main coordination loop for agent network"""
        while self.running:
            try:
                await self.coordinate_agents()
                await asyncio.sleep(self.coordination_interval)
            except Exception as e:
                self.log(f"Error in coordination loop: {str(e)}", "error")
                await asyncio.sleep(5)  # Short delay before retry
    
    async def health_monitoring_loop(self):
        """Health monitoring loop for all agents"""
        while self.running:
            try:
                await self.check_agent_health()
                await asyncio.sleep(self.health_check_interval)
            except Exception as e:
                self.log(f"Error in health monitoring: {str(e)}", "error")
                await asyncio.sleep(5)  # Short delay before retry
    
    async def coordinate_agents(self):
        """Coordinate agents (to be overridden by subclasses)"""
        # Base implementation - count active agents
        active_agents = len([a for a in self.agent_status.values() if a["status"] == "running"])
        if active_agents > 0:
            self.log(f"🤝 Coordinating {active_agents} active agents")
    
    async def check_agent_health(self):
        """Check health of all agents"""
        current_time = time.time()
        for agent_type, status in self.agent_status.items():
            # Check if agent has been unresponsive
            time_since_heartbeat = current_time - status["last_heartbeat"]
            if time_since_heartbeat > 60:  # 1 minute timeout
                self.log(f"⚠️ Agent '{agent_type}' unresponsive for {time_since_heartbeat:.0f}s", "warning")
                status["status"] = "unresponsive"
    
    async def shutdown(self):
        """Shutdown the agent network gracefully"""
        self.set_status("shutting_down")
        self.running = False
        
        # Stop all agents
        for agent_type, agent in self.agents.items():
            try:
                if hasattr(agent, 'shutdown'):
                    await agent.shutdown()
                self.log(f"🛑 Agent '{agent_type}' stopped")
            except Exception as e:
                self.log(f"Error stopping agent '{agent_type}': {str(e)}", "error")
        
        self.set_status("stopped")
        self.log("🔚 Agent network shutdown complete")
        
        # Save final report
        self.save_report()


class SimpleDeployment(BaseDeployment):
    """Simplified deployment for single-purpose scripts"""
    
    def __init__(self, name: str, target_function=None):
        super().__init__(name)
        self.target_function = target_function
    
    async def run(self, *args, **kwargs):
        """Run the deployment"""
        self.set_status("running")
        
        try:
            if self.target_function:
                if asyncio.iscoroutinefunction(self.target_function):
                    result = await self.target_function(*args, **kwargs)
                else:
                    result = self.target_function(*args, **kwargs)
                self.set_status("completed")
                return result
            else:
                self.log("No target function specified", "warning")
                self.set_status("completed")
                return None
        except Exception as e:
            self.log(f"Deployment failed: {str(e)}", "error")
            self.set_status("failed")
            raise
        finally:
            self.save_report()


def create_deployment(deployment_type: str, **kwargs):
    """Factory function to create deployment instances"""
    if deployment_type == "autonomous":
        return AutonomousAgentNetworkBase(**kwargs)
    elif deployment_type == "simple":
        return SimpleDeployment(**kwargs)
    else:
        raise ValueError(f"Unknown deployment type: {deployment_type}")


if __name__ == "__main__":
    # Example usage
    async def example_deployment():
        deployment = AutonomousAgentNetworkBase("example")
        await deployment.initialize_agents(["research", "code"])
        await deployment.start_network()
    
    asyncio.run(example_deployment())