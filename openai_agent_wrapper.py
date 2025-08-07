#!/usr/bin/env python3
"""
Wrapper for OpenAI agents to ensure they run continuously
"""

import asyncio
import logging
import os
import signal
import sys
import time
from datetime import datetime
from pathlib import Path

# Add project root to path
sys.path.append('/Users/nguythe/AiCan_2.0')

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class OpenAIAgentWrapper:
    """Wrapper to run OpenAI agents with monitoring"""
    
    def __init__(self, agent_module: str):
        self.agent_module = agent_module
        self.agent = None
        self.running = True
        self.heartbeat_file = Path(f"/Users/nguythe/AiCan_2.0/logs/heartbeat_{agent_module}.txt")
        
    def handle_shutdown(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"Received signal {signum}, shutting down {self.agent_module}")
        self.running = False
        
    async def load_agent(self):
        """Dynamically load the agent module"""
        try:
            if self.agent_module == 'openai_integration':
                from aican.agents.openai_integration_agent import OpenAIIntegrationAgent
                self.agent = OpenAIIntegrationAgent()
            elif self.agent_module == 'openai_workflow':
                # Import workflow integration
                import openai_aican_workflow_integration
                self.agent = openai_aican_workflow_integration
            elif self.agent_module == 'openai_vscode':
                # Import VS Code integration
                import vscode_openai_integration
                self.agent = vscode_openai_integration
            elif self.agent_module == 'openai_monitor':
                # Import health check
                import openai_integration_health_check
                self.agent = openai_integration_health_check
            else:
                logger.error(f"Unknown agent module: {self.agent_module}")
                return False
                
            logger.info(f"Loaded agent module: {self.agent_module}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load agent {self.agent_module}: {e}")
            return False
            
    async def write_heartbeat(self):
        """Write heartbeat to file"""
        try:
            self.heartbeat_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.heartbeat_file, 'w') as f:
                f.write(f"{datetime.now().isoformat()}\n")
                f.write(f"PID: {os.getpid()}\n")
                f.write(f"Module: {self.agent_module}\n")
        except Exception as e:
            logger.error(f"Failed to write heartbeat: {e}")
            
    async def run_agent(self):
        """Run the agent with appropriate method"""
        try:
            if hasattr(self.agent, 'run'):
                # Agent has async run method
                await self.agent.run()
            elif hasattr(self.agent, 'main'):
                # Agent has main function
                if asyncio.iscoroutinefunction(self.agent.main):
                    await self.agent.main()
                else:
                    self.agent.main()
            elif hasattr(self.agent, 'start'):
                # Agent has start method
                if asyncio.iscoroutinefunction(self.agent.start):
                    await self.agent.start()
                else:
                    self.agent.start()
            else:
                # For modules without specific entry points, just keep alive
                logger.info(f"Agent {self.agent_module} loaded, keeping alive")
                while self.running:
                    await asyncio.sleep(10)
                    await self.write_heartbeat()
                    
        except Exception as e:
            logger.error(f"Error running agent {self.agent_module}: {e}")
            raise
            
    async def run(self):
        """Main run loop"""
        logger.info(f"Starting OpenAI agent wrapper for {self.agent_module}")
        
        # Register signal handlers
        signal.signal(signal.SIGTERM, self.handle_shutdown)
        signal.signal(signal.SIGINT, self.handle_shutdown)
        
        # Load agent
        if not await self.load_agent():
            logger.error("Failed to load agent, exiting")
            sys.exit(1)
            
        # Write initial heartbeat
        await self.write_heartbeat()
        
        # Create heartbeat task
        async def heartbeat_loop():
            while self.running:
                await self.write_heartbeat()
                await asyncio.sleep(30)
                
        heartbeat_task = asyncio.create_task(heartbeat_loop())
        
        try:
            # Run the agent
            await self.run_agent()
        except Exception as e:
            logger.error(f"Agent {self.agent_module} crashed: {e}")
        finally:
            self.running = False
            heartbeat_task.cancel()
            
        logger.info(f"OpenAI agent wrapper for {self.agent_module} stopped")

async def main():
    """Main entry point"""
    if len(sys.argv) < 2:
        print("Usage: python openai_agent_wrapper.py <agent_module>")
        sys.exit(1)
        
    agent_module = sys.argv[1]
    wrapper = OpenAIAgentWrapper(agent_module)
    
    try:
        await wrapper.run()
    except KeyboardInterrupt:
        logger.info("Wrapper interrupted")
    except Exception as e:
        logger.error(f"Wrapper failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())