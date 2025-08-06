#!/usr/bin/env python3
"""Tu Agent Service Startup"""

import asyncio
import logging
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/tu_agent/services/tu_agent_service.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

async def main():
    logger.info("🚀 Starting Tu Agent Service...")
    
    try:
        # Import Tu Agent components
        from aican.agents.tu_agent_supervisor import TuAgentSupervisor
        from tu_agent_workflow_integration import TuAgentWorkflowIntegration
        from tu_agent_integration_manager import TuAgentIntegrationManager
        
        # Initialize Tu Agent
        logger.info("Initializing Tu Agent Supervisor...")
        tu_agent = TuAgentSupervisor()
        await tu_agent.initialize()
        
        # Initialize workflow integration
        logger.info("Setting up workflow integration...")
        workflow_integration = TuAgentWorkflowIntegration(tu_agent)
        
        # Initialize integration manager
        logger.info("Setting up agent integration manager...")
        integration_manager = TuAgentIntegrationManager(tu_agent)
        await integration_manager.initialize()
        
        logger.info("✅ Tu Agent Service Started Successfully")
        logger.info("🔗 Chain of Command: Claude Code → Tu Agent → User")
        
        # Keep service running
        while True:
            # Process pending approvals
            metrics = tu_agent.get_approval_metrics()
            logger.info(f"📊 Status: {metrics['pending_requests']} pending approvals")
            
            # Health check
            await asyncio.sleep(60)
            
    except KeyboardInterrupt:
        logger.info("⚠️ Shutdown requested...")
    except Exception as e:
        logger.error(f"❌ Service error: {e}")
        raise
    finally:
        logger.info("🛑 Tu Agent Service Stopped")

if __name__ == "__main__":
    asyncio.run(main())
