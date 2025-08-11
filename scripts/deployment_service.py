#!/usr/bin/env python3
"""
Deployment Agent Service Launcher

This script launches the deployment agent as a service and manages its lifecycle.
"""

import asyncio
import sys
import signal
import logging
from pathlib import Path

# Add the parent directory to the path so we can import aican modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from aican.agents.deployment_agent import DeploymentAgent  # noqa: E402
from aican.workflows import deployment_integration  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(
            '/Users/nguythe/AiCan_2.0/logs/deployment/'
            'deployment_service.log'
        ),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


class DeploymentService:
    """Service wrapper for the deployment agent"""
    
    def __init__(self):
        self.agent = None
        self.running = False
    self._monitor_task = None
    
    async def start(self):
        """Start the deployment service"""
        logger.info("Starting Deployment Agent Service")
        
        try:
            self.agent = DeploymentAgent()
            self.running = True
            
            # Register signal handlers
            signal.signal(signal.SIGINT, self._signal_handler)
            signal.signal(signal.SIGTERM, self._signal_handler)
            
            logger.info("Deployment Agent Service started successfully")
            
            # Start workflow signal monitor
            integration = (
                deployment_integration.DeploymentWorkflowIntegration()
            )
            self._monitor_task = asyncio.create_task(
                integration.monitor_workflow_signals()
            )
            
            # Keep the service running
            while self.running:
                await asyncio.sleep(1)
                
        except Exception as e:
            logger.error(f"Failed to start deployment service: {e}")
            raise
    
    def _signal_handler(self, signum: int, frame) -> None:
        """Handle shutdown signals"""
        logger.info(f"Received signal {signum}, shutting down...")
        self.running = False
    
    async def stop(self):
        """Stop the deployment service"""
        logger.info("Stopping Deployment Agent Service")
        self.running = False
        # Stop monitor task
        if self._monitor_task:
            self._monitor_task.cancel()
            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass
        logger.info("Deployment Agent Service stopped")


async def main():
    """Main service entry point"""
    service = DeploymentService()
    
    try:
        await service.start()
    except KeyboardInterrupt:
        logger.info("Service interrupted by user")
    except Exception as e:
        logger.error(f"Service error: {e}")
    finally:
        await service.stop()

if __name__ == "__main__":
    asyncio.run(main())
