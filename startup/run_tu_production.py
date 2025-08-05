#!/usr/bin/env python3
import sys
sys.path.insert(0, '/Users/nguythe/AiCan_2.0')
sys.path.insert(0, '/Users/nguythe/AiCan_2.0/packages/aican-core')

# Import after setting paths
from tu_agent_refactored import TuMasterOrchestrator
from notion_integration_agent import NotionIntegrationAgent
import asyncio
import logging
from datetime import datetime

async def run_orchestrator():
    """
    Run orchestrator
    """
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    
    try:
        # Initialize Tu orchestrator
        tu = TuMasterOrchestrator()
        
        # Register Notion agent
        notion_agent = NotionIntegrationAgent()
        await tu.register_agent("notion", notion_agent, 
                               ["documentation", "workflow_sync", "integration"])
        
        logger.info("Tu Master Orchestrator started successfully")
        
        # Main loop
        while True:
            await asyncio.sleep(30)
            status = await tu.get_agent_status()
            logger.info(f"Orchestrator status: {status}")
            
    except Exception as e:
        logger.error(f"Orchestrator error: {e}")
        raise

if __name__ == "__main__":
    print(f"Starting Tu Master Orchestrator at {datetime.now()}")
    asyncio.run(run_orchestrator())
