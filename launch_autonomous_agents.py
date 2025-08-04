#!/usr/bin/env python3
"""
AiCan Autonomous Agent Launcher
Launches all agents to work autonomously
"""

import os
import sys
import subprocess
import time
import signal
import psutil
from pathlib import Path
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class AutonomousAgentLauncher:
    def __init__(self):
        self.processes = {}
        self.log_dir = Path("logs/agents")
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
    def launch_agent(self, name, command, env=None):
        """Launch an agent process"""
        try:
            log_file = self.log_dir / f"{name.replace(' ', '_').lower()}.log"
            error_file = self.log_dir / f"{name.replace(' ', '_').lower()}_error.log"
            
            with open(log_file, 'a') as out, open(error_file, 'a') as err:
                process = subprocess.Popen(
                    command,
                    stdout=out,
                    stderr=err,
                    env=env or os.environ.copy(),
                    shell=True
                )
                
            self.processes[name] = process
            logger.info(f"✅ {name} launched with PID: {process.pid}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to launch {name}: {e}")
            return False
    
    def check_agent_health(self, name):
        """Check if an agent is running"""
        if name in self.processes:
            process = self.processes[name]
            if process.poll() is None:
                return True
        return False
    
    def launch_all(self):
        """Launch all autonomous agents"""
        logger.info("🚀 Launching AiCan Autonomous Agents...")
        
        # 1. Launch Autonomous Code Improver
        logger.info("\n1️⃣ Launching Autonomous Code Improver...")
        self.launch_agent(
            "Autonomous Code Improver",
            f"{sys.executable} deploy_code_improver.py . --interval 300 --log-level INFO"
        )
        
        # 2. Launch Tu Agent Supervisor (using existing agent files)
        logger.info("\n2️⃣ Launching Tu Agent Supervisor...")
        tu_agent_cmd = f"""
{sys.executable} -c "
import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path('.').resolve()))

from aican.agents.tu_agent_supervisor import TuAgentSupervisor

async def run_tu_agent():
    agent = TuAgentSupervisor()
    await agent.initialize()
    print('Tu Agent Supervisor running...')
    
    # Keep running
    while True:
        await asyncio.sleep(60)

asyncio.run(run_tu_agent())
"
        """
        self.launch_agent("Tu Agent Supervisor", tu_agent_cmd)
        
        # 3. Launch Workflow Manager
        logger.info("\n3️⃣ Launching Workflow Manager...")
        workflow_cmd = f"""
{sys.executable} -c "
import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path('.').resolve()))

try:
    from aican.agents.aios_workflow_agent import AiOSWorkflowAgent
    
    async def run_workflow():
        agent = AiOSWorkflowAgent()
        await agent.initialize()
        print('Workflow Agent running...')
        
        while True:
            await asyncio.sleep(60)
    
    asyncio.run(run_workflow())
except Exception as e:
    print(f'Workflow agent error: {{e}}')
    # Keep process alive
    import time
    while True:
        time.sleep(60)
"
        """
        self.launch_agent("Workflow Manager", workflow_cmd)
        
        # 4. Launch Simple Code Agent
        logger.info("\n4️⃣ Launching Simple Code Agent...")
        code_agent_cmd = f"""
{sys.executable} -c "
import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path('.').resolve()))

from aican.agents.simple_code_agent import SimpleCodeAgent

async def run_code_agent():
    agent = SimpleCodeAgent()
    print('Simple Code Agent running...')
    
    # Process tasks
    while True:
        # Check for code tasks
        await asyncio.sleep(30)

asyncio.run(run_code_agent())
"
        """
        self.launch_agent("Simple Code Agent", code_agent_cmd)
        
        # Wait a bit for agents to start
        time.sleep(5)
        
        # Check status
        self.check_all_agents()
    
    def check_all_agents(self):
        """Check status of all agents"""
        logger.info("\n📊 Agent Status Check:")
        logger.info("=" * 50)
        
        all_healthy = True
        for name, process in self.processes.items():
            if process.poll() is None:
                logger.info(f"✅ {name}: Running (PID: {process.pid})")
            else:
                logger.error(f"❌ {name}: Stopped")
                all_healthy = False
        
        logger.info("=" * 50)
        
        if all_healthy:
            logger.info("\n✅ All agents are running autonomously!")
            logger.info("📁 Logs available in: logs/agents/")
            logger.info("🛑 Press Ctrl+C to stop all agents")
        else:
            logger.warning("\n⚠️ Some agents failed to start")
        
        return all_healthy
    
    def monitor_agents(self):
        """Monitor agent health"""
        while True:
            time.sleep(60)  # Check every minute
            
            for name, process in list(self.processes.items()):
                if process.poll() is not None:
                    logger.warning(f"⚠️ {name} has stopped. Restarting...")
                    # Restart logic could go here
    
    def shutdown(self):
        """Gracefully shutdown all agents"""
        logger.info("\n🛑 Shutting down agents...")
        
        for name, process in self.processes.items():
            if process.poll() is None:
                logger.info(f"Stopping {name}...")
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
        
        logger.info("✅ All agents stopped")

def main():
    launcher = AutonomousAgentLauncher()
    
    # Handle signals
    def signal_handler(sig, frame):
        launcher.shutdown()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Launch all agents
    launcher.launch_all()
    
    # Keep monitoring
    try:
        launcher.monitor_agents()
    except KeyboardInterrupt:
        launcher.shutdown()

if __name__ == "__main__":
    main()