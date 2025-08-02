#!/usr/bin/env python3
"""
AiCan 2.0 Autonomous Agent Runner
Deploys and runs AI agents autonomously with Tu Agent oversight
"""

import asyncio
import logging
import json
import signal
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
import threading
import psutil

# Add project root to path
sys.path.append(str(Path(__file__).parent))

try:
    from aican.deployment.enterprise_deployer import deploy_enterprise_system
    from aican.orchestration.universal_framework import get_universal_orchestrator, initialize_universal_framework
    from aican.persistence.state_manager import get_state_manager
    from aican.execution.real_execution_engine import get_execution_engine
    from enterprise_dashboard import TUSystemMonitor
except ImportError as e:
    print(f"Error importing required modules: {e}")
    print("Please ensure the system is properly deployed first.")
    sys.exit(1)

logger = logging.getLogger(__name__)

class AutonomousAgentRunner:
    """Autonomous agent runner with Tu Agent oversight"""
    
    def __init__(self, mode: str = "production"):
        self.mode = mode
        self.running = False
        self.agents_active = 0
        self.tu_monitor = TUSystemMonitor()
        self.orchestrator = None
        self.execution_engine = None
        self.state_manager = None
        self.monitoring_thread = None
        self.agent_tasks = []
        self.start_time = None
        
    async def initialize_system(self) -> bool:
        """Initialize the autonomous system"""
        logger.info("🚀 Initializing Autonomous Agent System...")
        
        try:
            # Deploy the system if not already deployed
            logger.info(f"📦 Deploying system in {self.mode} mode...")
            deployment_report = await deploy_enterprise_system(self.mode)
            
            if deployment_report['overall_status'] != 'success':
                logger.error("❌ Deployment failed")
                return False
            
            logger.info("✅ Deployment successful")
            
            # Initialize components
            logger.info("🔧 Initializing components...")
            
            # Initialize orchestration framework
            await initialize_universal_framework()
            self.orchestrator = get_universal_orchestrator()
            
            # Get execution engine
            self.execution_engine = get_execution_engine()
            
            # Get state manager
            self.state_manager = get_state_manager()
            
            # Start background cleanup
            await self.state_manager.start_background_cleanup(cleanup_interval_hours=6)
            
            logger.info("✅ All components initialized")
            return True
            
        except Exception as e:
            logger.error(f"❌ Initialization failed: {e}")
            return False
    
    async def start_autonomous_agents(self):
        """Start autonomous agents"""
        logger.info("🤖 Starting autonomous agents...")
        
        self.running = True
        self.start_time = datetime.now()
        
        # Start monitoring thread
        self.monitoring_thread = threading.Thread(target=self._monitor_system, daemon=True)
        self.monitoring_thread.start()
        
        # Define autonomous agent tasks
        agent_configs = [
            {
                "name": "research_agent",
                "specialization": "research",
                "task": self._run_research_agent,
                "interval": 300  # 5 minutes
            },
            {
                "name": "analysis_agent", 
                "specialization": "analysis",
                "task": self._run_analysis_agent,
                "interval": 600  # 10 minutes
            },
            {
                "name": "optimization_agent",
                "specialization": "optimization",
                "task": self._run_optimization_agent,
                "interval": 900  # 15 minutes
            },
            {
                "name": "monitoring_agent",
                "specialization": "monitoring",
                "task": self._run_monitoring_agent,
                "interval": 60  # 1 minute
            },
            {
                "name": "security_agent",
                "specialization": "security",
                "task": self._run_security_agent,
                "interval": 120  # 2 minutes
            }
        ]
        
        # Start agent tasks
        for config in agent_configs:
            task = asyncio.create_task(self._run_agent_loop(config))
            self.agent_tasks.append(task)
            self.agents_active += 1
            logger.info(f"✅ Started {config['name']} (interval: {config['interval']}s)")
        
        logger.info(f"🎯 {self.agents_active} autonomous agents running")
        
        # Wait for all tasks
        try:
            await asyncio.gather(*self.agent_tasks)
        except asyncio.CancelledError:
            logger.info("🛑 Agent tasks cancelled")
    
    async def _run_agent_loop(self, config: Dict[str, Any]):
        """Run an agent in a loop"""
        agent_name = config['name']
        task_func = config['task']
        interval = config['interval']
        
        while self.running:
            try:
                # Check Tu system status
                tu_status = self.tu_monitor.get_tu_status()
                if not tu_status.get('tu_status', {}).get('operational', False):
                    logger.warning(f"⚠️  Tu system not operational, {agent_name} pausing")
                    await asyncio.sleep(30)
                    continue
                
                # Run agent task
                logger.debug(f"🔄 {agent_name} executing task...")
                await task_func()
                
                # Save agent state
                await self._save_agent_state(agent_name, config['specialization'])
                
            except Exception as e:
                logger.error(f"❌ {agent_name} error: {e}")
            
            # Wait for next interval
            await asyncio.sleep(interval)
    
    async def _run_research_agent(self):
        """Research agent autonomous task"""
        if self.orchestrator:
            # Simulate research task
            workflow_config = {
                "type": "research",
                "query": "latest AI orchestration patterns",
                "max_results": 5
            }
            
            result = await self.orchestrator.execute_workflow(
                "research_workflow",
                workflow_config
            )
            
            logger.info("📚 Research agent completed task")
            return result
    
    async def _run_analysis_agent(self):
        """Analysis agent autonomous task"""
        if self.orchestrator:
            # Analyze system performance
            performance_data = {
                "memory_usage": psutil.virtual_memory().percent,
                "cpu_usage": psutil.cpu_percent(interval=1),
                "agent_count": self.agents_active,
                "uptime": (datetime.now() - self.start_time).total_seconds()
            }
            
            result = await self.orchestrator.execute_workflow(
                "analysis_workflow",
                {"data": performance_data, "type": "performance_analysis"}
            )
            
            logger.info("📊 Analysis agent completed task")
            return result
    
    async def _run_optimization_agent(self):
        """Optimization agent autonomous task"""
        # Trigger memory optimization
        from aican.core.memory_optimizer import get_memory_optimizer
        
        optimizer = get_memory_optimizer()
        if optimizer:
            await optimizer.optimize_memory()
            stats = optimizer.get_optimization_stats()
            logger.info(f"⚡ Optimization agent: Memory at {stats.get('current_memory_percent', 0):.1f}%")
    
    async def _run_monitoring_agent(self):
        """Monitoring agent autonomous task"""
        # Collect and log system metrics
        metrics = {
            "timestamp": datetime.now().isoformat(),
            "agents_active": self.agents_active,
            "memory_percent": psutil.virtual_memory().percent,
            "cpu_percent": psutil.cpu_percent(interval=1),
            "disk_percent": psutil.disk_usage('/').percent
        }
        
        # Save metrics
        if self.state_manager:
            await self.state_manager.save_metrics(
                f"system_metrics_{int(time.time())}",
                metrics
            )
        
        logger.debug(f"📈 Monitoring: Memory {metrics['memory_percent']:.1f}%, CPU {metrics['cpu_percent']:.1f}%")
    
    async def _run_security_agent(self):
        """Security agent autonomous task"""
        # Check security status
        from aican.security.constitutional_ai import get_constitutional_ai
        
        constitutional_ai = get_constitutional_ai()
        if constitutional_ai:
            violations = constitutional_ai.get_violation_summary(hours=1)
            if violations['total_violations'] > 0:
                logger.warning(f"🛡️ Security agent: {violations['total_violations']} violations detected")
            else:
                logger.debug("🛡️ Security agent: No violations")
    
    async def _save_agent_state(self, agent_name: str, specialization: str):
        """Save agent state"""
        if self.state_manager:
            state_data = {
                "agent_name": agent_name,
                "specialization": specialization,
                "last_execution": datetime.now().isoformat(),
                "status": "active",
                "uptime": (datetime.now() - self.start_time).total_seconds()
            }
            
            await self.state_manager.save_agent_state(agent_name, state_data)
    
    def _monitor_system(self):
        """Background system monitoring"""
        while self.running:
            try:
                # Get Tu status
                tu_status = self.tu_monitor.get_tu_status()
                
                # Log status periodically
                if int(time.time()) % 300 == 0:  # Every 5 minutes
                    tu_operational = tu_status.get('tu_status', {}).get('operational', False)
                    quantum_agents = tu_status.get('quantum_agents', {})
                    
                    logger.info(f"📡 Tu System: {'✅' if tu_operational else '❌'} | "
                              f"Quantum Agents: {quantum_agents.get('active', 0)}/{quantum_agents.get('total', 0)} | "
                              f"IQ Level: {tu_status.get('tu_status', {}).get('iq_level', 'Unknown')}")
                
                time.sleep(10)  # Check every 10 seconds
                
            except Exception as e:
                logger.error(f"Monitoring error: {e}")
                time.sleep(30)
    
    async def stop_autonomous_agents(self):
        """Stop all autonomous agents"""
        logger.info("🛑 Stopping autonomous agents...")
        
        self.running = False
        
        # Cancel all agent tasks
        for task in self.agent_tasks:
            task.cancel()
        
        # Wait for tasks to complete
        await asyncio.gather(*self.agent_tasks, return_exceptions=True)
        
        # Stop monitoring thread
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=5)
        
        # Final state save
        if self.state_manager:
            await self.state_manager.save_configuration(
                "autonomous_shutdown",
                {
                    "timestamp": datetime.now().isoformat(),
                    "uptime_seconds": (datetime.now() - self.start_time).total_seconds(),
                    "agents_run": self.agents_active
                }
            )
        
        logger.info("✅ All agents stopped")
    
    def get_status(self) -> Dict[str, Any]:
        """Get current system status"""
        uptime = (datetime.now() - self.start_time).total_seconds() if self.start_time else 0
        
        return {
            "running": self.running,
            "mode": self.mode,
            "agents_active": self.agents_active,
            "uptime_seconds": uptime,
            "uptime_formatted": f"{uptime / 3600:.1f} hours",
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "tu_status": self.tu_monitor.get_tu_status()
        }

async def run_autonomous_system(mode: str = "production"):
    """Main function to run autonomous system"""
    
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('autonomous_agents.log')
        ]
    )
    
    print("""
╔══════════════════════════════════════════════════════════════╗
║              🤖 AiCan 2.0 Autonomous Agent System            ║
║                    With Tu Agent Oversight                   ║
╚══════════════════════════════════════════════════════════════╝
    """)
    
    runner = AutonomousAgentRunner(mode)
    
    # Initialize system
    if not await runner.initialize_system():
        print("❌ Failed to initialize system")
        return
    
    # Setup signal handlers
    def signal_handler(sig, frame):
        logger.info("Received interrupt signal")
        asyncio.create_task(runner.stop_autonomous_agents())
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Start autonomous agents
    print("\n🚀 Starting autonomous agents...")
    print("Press Ctrl+C to stop\n")
    
    try:
        await runner.start_autonomous_agents()
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received")
    finally:
        await runner.stop_autonomous_agents()
        
        # Final status
        status = runner.get_status()
        print(f"\n📊 Final Status:")
        print(f"   Uptime: {status['uptime_formatted']}")
        print(f"   Agents Run: {status['agents_active']}")
        print(f"   Mode: {status['mode']}")
        print("\n✅ Autonomous system shutdown complete")

async def status_monitor():
    """Standalone status monitor"""
    print("📊 AiCan Autonomous Agent Status Monitor")
    print("Press Ctrl+C to exit\n")
    
    runner = AutonomousAgentRunner()
    
    while True:
        try:
            status = runner.get_status()
            tu_status = status['tu_status']
            
            print(f"\r🤖 Agents: {status['agents_active']} | "
                  f"⏱️  Uptime: {status['uptime_formatted']} | "
                  f"🧠 Tu IQ: {tu_status.get('tu_status', {}).get('iq_level', 'N/A')} | "
                  f"💾 Memory: {tu_status.get('system_metrics', {}).get('memory_percent', 0):.1f}%",
                  end='', flush=True)
            
            await asyncio.sleep(5)
            
        except KeyboardInterrupt:
            print("\n\n✅ Status monitor stopped")
            break

def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="AiCan 2.0 Autonomous Agent Runner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_autonomous_agents.py              # Run in production mode
  python run_autonomous_agents.py -m dev       # Run in development mode
  python run_autonomous_agents.py --status     # Monitor status only
        """
    )
    
    parser.add_argument(
        '--mode', '-m',
        choices=['development', 'production', 'enterprise'],
        default='production',
        help='Deployment mode (default: production)'
    )
    
    parser.add_argument(
        '--status', '-s',
        action='store_true',
        help='Run status monitor only'
    )
    
    args = parser.parse_args()
    
    if args.status:
        asyncio.run(status_monitor())
    else:
        asyncio.run(run_autonomous_system(args.mode))

if __name__ == "__main__":
    main()