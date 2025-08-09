#!/usr/bin/env python3
"""
Autonomous Agent Management System
Ensures all agents are running autonomously and carrying out their assigned tasks
"""

import asyncio
import json
import logging
import signal
import sys
import os
import subprocess
import time
import psutil
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional, Set, Tuple
from dataclasses import dataclass, field
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor

# Setup comprehensive logging
log_dir = Path("logs")
log_dir.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(log_dir / 'autonomous_agent_manager.log'),
        logging.FileHandler(log_dir / f'agent_manager_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log')
    ]
)

logger = logging.getLogger(__name__)

@dataclass
class AgentStatus:
    """Status of an autonomous agent"""
    name: str
    pid: Optional[int] = None
    status: str = "stopped"  # stopped, running, error, starting
    last_heartbeat: Optional[datetime] = None
    task_count: int = 0
    uptime: Optional[timedelta] = None
    errors: List[str] = field(default_factory=list)
    assigned_tasks: List[str] = field(default_factory=list)
    
@dataclass
class AgentDefinition:
    """Definition of an autonomous agent"""
    name: str
    script_path: str
    description: str
    required_tasks: List[str]
    health_check_interval: int = 60
    auto_restart: bool = True
    
class AutonomousAgentManager:
    """
    Comprehensive manager for all autonomous agents
    Ensures agents are running and performing their assigned tasks
    """
    
    def __init__(self):
        self.agents: Dict[str, AgentStatus] = {}
        self.agent_definitions: Dict[str, AgentDefinition] = {}
        self.running = False
        self.monitor_task = None
        self.start_time = None
        
        self._setup_agent_definitions()
        
    def _setup_agent_definitions(self):
        """Setup definitions for all available agents"""
        
        # Core autonomous agents
        self.agent_definitions["research_agent"] = AgentDefinition(
            name="ResearchAgent",
            script_path="autonomous_agents_simple.py",
            description="AI orchestration research and analysis",
            required_tasks=[
                "analyze_ai_patterns",
                "research_coordination_strategies", 
                "study_distributed_architectures",
                "evaluate_communication_protocols"
            ]
        )
        
        self.agent_definitions["optimization_agent"] = AgentDefinition(
            name="OptimizationAgent", 
            script_path="autonomous_agents_simple.py",
            description="System optimization and performance tuning",
            required_tasks=[
                "monitor_memory_usage",
                "optimize_cpu_utilization",
                "garbage_collection",
                "resource_cleanup"
            ]
        )
        
        self.agent_definitions["monitoring_agent"] = AgentDefinition(
            name="MonitoringAgent",
            script_path="autonomous_agents_simple.py", 
            description="Real-time system monitoring and alerting",
            required_tasks=[
                "track_system_metrics",
                "detect_anomalies",
                "generate_alerts",
                "log_performance_data"
            ]
        )
        
        self.agent_definitions["security_agent"] = AgentDefinition(
            name="SecurityAgent",
            script_path="autonomous_agents_simple.py",
            description="Security scanning and threat detection",
            required_tasks=[
                "perform_security_scans",
                "detect_violations",
                "audit_system_access",
                "monitor_suspicious_activity"
            ]
        )
        
        self.agent_definitions["coordination_agent"] = AgentDefinition(
            name="CoordinationAgent",
            script_path="autonomous_agents_simple.py",
            description="Agent coordination and Tu system integration",
            required_tasks=[
                "coordinate_agent_activities",
                "sync_with_tu_system",
                "manage_quantum_agents",
                "handle_inter_agent_communication"
            ]
        )
        
        # Tu Agent system
        self.agent_definitions["tu_agent"] = AgentDefinition(
            name="TuAgent",
            script_path="run_tu_agent.py",
            description="Master orchestrator with CEO-level decision making",
            required_tasks=[
                "strategic_planning",
                "resource_allocation", 
                "performance_review",
                "crisis_management",
                "decision_approval"
            ]
        )
        
        # Task Processor
        self.agent_definitions["task_processor"] = AgentDefinition(
            name="TaskProcessor",
            script_path="run_task_processor.py", 
            description="Process and execute workflow tasks",
            required_tasks=[
                "process_pending_tasks",
                "execute_workflows",
                "handle_task_queue",
                "manage_task_priorities"
            ]
        )
        
        # Workflow Manager
        self.agent_definitions["workflow_manager"] = AgentDefinition(
            name="WorkflowManager",
            script_path="run_workflow_manager.py",
            description="Manage and orchestrate workflows", 
            required_tasks=[
                "orchestrate_workflows",
                "manage_dependencies",
                "handle_workflow_state",
                "coordinate_execution"
            ]
        )
        
        # Code Improver
        self.agent_definitions["code_improver"] = AgentDefinition(
            name="CodeImprover",
            script_path="simple_code_improver_runner.py",
            description="Autonomous code improvement and optimization",
            required_tasks=[
                "analyze_code_quality",
                "suggest_improvements",
                "optimize_performance",
                "fix_security_issues"
            ]
        )
        
        # Autonomous Continue Agent
        self.agent_definitions["continue_agent"] = AgentDefinition(
            name="AutonomousContinueAgent",
            script_path="autonomous_continue_integrated.py",
            description="Autonomous AI model continuation without human intervention",
            required_tasks=[
                "detect_model_truncation",
                "send_continue_prompts",
                "monitor_task_completion",
                "handle_multi_platform_apis",
                "enforce_cost_limits",
                "automate_web_interfaces"
            ]
        )
        
    async def start_agent(self, agent_name: str) -> bool:
        """Start a specific agent"""
        if agent_name not in self.agent_definitions:
            logger.error(f"Unknown agent: {agent_name}")
            return False
            
        definition = self.agent_definitions[agent_name]
        
        # Check if already running
        if agent_name in self.agents and self.agents[agent_name].status == "running":
            logger.info(f"✅ {definition.name} already running")
            return True
            
        logger.info(f"🚀 Starting {definition.name}...")
        
        try:
            # Start the agent process
            script_path = Path(definition.script_path)
            if not script_path.exists():
                logger.error(f"❌ Script not found: {definition.script_path}")
                return False
                
            # Different startup methods for different agent types
            if agent_name == "research_agent":
                # The simple autonomous agents are started together
                process = await self._start_simple_agents()
            else:
                # Start individual agent scripts
                process = subprocess.Popen(
                    [sys.executable, str(script_path)],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    cwd=str(Path.cwd())
                )
                
            if process:
                # Create agent status
                self.agents[agent_name] = AgentStatus(
                    name=definition.name,
                    pid=process.pid if hasattr(process, 'pid') else None,
                    status="running",
                    last_heartbeat=datetime.now(),
                    assigned_tasks=definition.required_tasks.copy()
                )
                
                logger.info(f"✅ {definition.name} started successfully (PID: {process.pid if hasattr(process, 'pid') else 'N/A'})")
                return True
            else:
                logger.error(f"❌ Failed to start {definition.name}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error starting {definition.name}: {e}")
            return False
            
    async def _start_simple_agents(self):
        """Start the simple autonomous agents system"""
        try:
            # Check if already running
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    if 'autonomous_agents_simple.py' in ' '.join(proc.info['cmdline'] or []):
                        logger.info("✅ Simple autonomous agents already running")
                        return proc
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
                    
            # Start new process
            process = subprocess.Popen(
                [sys.executable, 'autonomous_agents_simple.py'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=str(Path.cwd())
            )
            
            # Wait a moment for initialization
            await asyncio.sleep(2)
            
            # Verify it's running
            if process.poll() is None:
                return process
            else:
                logger.error("Simple agents process failed to start")
                return None
                
        except Exception as e:
            logger.error(f"Error starting simple agents: {e}")
            return None
            
    async def start_all_agents(self) -> bool:
        """Start all defined agents"""
        logger.info("🚀 Starting all autonomous agents...")
        
        success_count = 0
        total_count = len(self.agent_definitions)
        
        # Start simple agents first (they run together)
        simple_agents = ["research_agent", "optimization_agent", "monitoring_agent", "security_agent", "coordination_agent"]
        if await self.start_agent("research_agent"):
            # Mark all simple agents as running
            for agent_name in simple_agents:
                if agent_name in self.agent_definitions:
                    definition = self.agent_definitions[agent_name]
                    self.agents[agent_name] = AgentStatus(
                        name=definition.name,
                        status="running",
                        last_heartbeat=datetime.now(),
                        assigned_tasks=definition.required_tasks.copy()
                    )
                    success_count += 1
        
        # Start other individual agents
        other_agents = [name for name in self.agent_definitions.keys() if name not in simple_agents]
        for agent_name in other_agents:
            if await self.start_agent(agent_name):
                success_count += 1
                
        logger.info(f"✅ Started {success_count}/{total_count} agents successfully")
        return success_count > 0
        
    async def check_agent_health(self, agent_name: str) -> bool:
        """Check if an agent is healthy and performing tasks"""
        if agent_name not in self.agents:
            return False
            
        agent = self.agents[agent_name]
        
        # Check if process is still running
        if agent.pid:
            try:
                process = psutil.Process(agent.pid)
                if not process.is_running():
                    agent.status = "stopped"
                    return False
            except psutil.NoSuchProcess:
                agent.status = "stopped"
                return False
                
        # Check heartbeat (last activity)
        if agent.last_heartbeat:
            time_since_heartbeat = datetime.now() - agent.last_heartbeat
            if time_since_heartbeat > timedelta(minutes=10):
                logger.warning(f"⚠️ {agent.name} hasn't had activity in {time_since_heartbeat}")
                
        # Check if tasks are being performed
        if not agent.assigned_tasks:
            logger.warning(f"⚠️ {agent.name} has no assigned tasks")
            
        return agent.status == "running"
        
    async def monitor_agents(self):
        """Continuously monitor all agents"""
        logger.info("📊 Starting agent monitoring...")
        
        while self.running:
            try:
                healthy_count = 0
                total_count = len(self.agents)
                
                for agent_name, agent in self.agents.items():
                    if await self.check_agent_health(agent_name):
                        healthy_count += 1
                    else:
                        # Try to restart failed agents
                        definition = self.agent_definitions.get(agent_name)
                        if definition and definition.auto_restart:
                            logger.warning(f"🔄 Restarting failed agent: {agent.name}")
                            await self.start_agent(agent_name)
                            
                logger.info(f"📊 Agent Health: {healthy_count}/{total_count} agents healthy")
                
                # Update overall status
                await self._update_system_status()
                
                # Wait before next check
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as e:
                logger.error(f"Error in agent monitoring: {e}")
                await asyncio.sleep(30)
                
    async def _update_system_status(self):
        """Update overall system status"""
        status = {
            "timestamp": datetime.now().isoformat(),
            "agents": {},
            "system_metrics": {
                "memory_percent": psutil.virtual_memory().percent,
                "cpu_percent": psutil.cpu_percent(),
                "disk_percent": psutil.disk_usage('/').percent,
                "process_count": len(psutil.pids())
            }
        }
        
        for agent_name, agent in self.agents.items():
            status["agents"][agent_name] = {
                "name": agent.name,
                "status": agent.status,
                "task_count": agent.task_count,
                "assigned_tasks": agent.assigned_tasks,
                "last_heartbeat": agent.last_heartbeat.isoformat() if agent.last_heartbeat else None
            }
            
        # Save status to file
        status_file = Path("agent_status.json")
        with open(status_file, 'w') as f:
            json.dump(status, f, indent=2)
            
    async def stop_agent(self, agent_name: str):
        """Stop a specific agent"""
        if agent_name not in self.agents:
            logger.warning(f"Agent {agent_name} not found")
            return
            
        agent = self.agents[agent_name]
        logger.info(f"🛑 Stopping {agent.name}...")
        
        if agent.pid:
            try:
                process = psutil.Process(agent.pid)
                process.terminate()
                await asyncio.sleep(2)
                if process.is_running():
                    process.kill()
                logger.info(f"✅ {agent.name} stopped")
            except psutil.NoSuchProcess:
                logger.info(f"✅ {agent.name} already stopped")
            except Exception as e:
                logger.error(f"Error stopping {agent.name}: {e}")
                
        agent.status = "stopped"
        
    async def stop_all_agents(self):
        """Stop all agents"""
        logger.info("🛑 Stopping all agents...")
        
        for agent_name in list(self.agents.keys()):
            await self.stop_agent(agent_name)
            
        logger.info("✅ All agents stopped")
        
    async def get_status_report(self) -> Dict[str, Any]:
        """Get comprehensive status report"""
        report = {
            "timestamp": datetime.now().isoformat(),
            "uptime": str(datetime.now() - self.start_time) if self.start_time else "Unknown",
            "total_agents": len(self.agent_definitions),
            "running_agents": sum(1 for a in self.agents.values() if a.status == "running"),
            "agents": {}
        }
        
        for agent_name, definition in self.agent_definitions.items():
            agent_status = self.agents.get(agent_name)
            report["agents"][agent_name] = {
                "name": definition.name,
                "description": definition.description,
                "required_tasks": definition.required_tasks,
                "status": agent_status.status if agent_status else "not_started",
                "task_count": agent_status.task_count if agent_status else 0,
                "assigned_tasks": agent_status.assigned_tasks if agent_status else [],
                "last_heartbeat": agent_status.last_heartbeat.isoformat() if agent_status and agent_status.last_heartbeat else None
            }
            
        return report
        
    async def run(self):
        """Main run loop"""
        self.running = True
        self.start_time = datetime.now()
        
        print("""
╔══════════════════════════════════════════════════════════════╗
║        🤖 AiCan 2.0 Autonomous Agent Manager                  ║
║           Ensuring All Agents Work Autonomously              ║
╚══════════════════════════════════════════════════════════════╝
        """)
        
        logger.info("🚀 Starting Autonomous Agent Manager...")
        
        # Start all agents
        if await self.start_all_agents():
            logger.info("✅ Agent manager started successfully")
            
            # Start monitoring
            self.monitor_task = asyncio.create_task(self.monitor_agents())
            
            # Display status
            await self._display_startup_status()
            
            try:
                # Keep running and monitoring
                await self.monitor_task
            except asyncio.CancelledError:
                logger.info("🛑 Agent manager stopped")
        else:
            logger.error("❌ Failed to start agents")
            
    async def _display_startup_status(self):
        """Display startup status"""
        print(f"\n✅ Autonomous Agent Manager Active")
        print(f"📊 Total Agents: {len(self.agent_definitions)}")
        print(f"🏃 Running Agents: {len([a for a in self.agents.values() if a.status == 'running'])}")
        print(f"\n🤖 Active Autonomous Agents:")
        
        for agent_name, agent in self.agents.items():
            if agent.status == "running":
                print(f"   • {agent.name} - {len(agent.assigned_tasks)} assigned tasks")
                
        print(f"\n📝 Logs: tail -f logs/autonomous_agent_manager.log")
        print(f"📊 Status: cat agent_status.json")
        print(f"🛑 Press Ctrl+C to stop")
        
    async def shutdown(self):
        """Shutdown agent manager"""
        self.running = False
        if self.monitor_task:
            self.monitor_task.cancel()
        await self.stop_all_agents()

async def main():
    """Main function"""
    manager = AutonomousAgentManager()
    
    # Setup signal handlers
    def signal_handler(sig, frame):
        logger.info("🛑 Shutdown signal received")
        asyncio.create_task(manager.shutdown())
        sys.exit(0)
        
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        await manager.run()
    except KeyboardInterrupt:
        await manager.shutdown()

if __name__ == "__main__":
    asyncio.run(main())