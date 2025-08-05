#!/usr/bin/env python3
import sys
sys.path.insert(0, '/Users/nguythe/AiCan_2.0')
sys.path.insert(0, '/Users/nguythe/AiCan_2.0/packages/aican-core')

from notion_integration_agent import NotionIntegrationAgent
import asyncio
import logging
from datetime import datetime

async def run_notion_agent():
    """
    Run notion agent
    """
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    
    try:
        # Initialize Notion agent
        notion = NotionIntegrationAgent()
        await notion.initialize()
        
        logger.info("Notion Integration Agent started successfully")
        
        # Main loop
        while True:
            await asyncio.sleep(60)
            status = await notion.get_status()
            logger.info(f"Notion agent status: {status}")
            
    except Exception as e:
        logger.error(f"Notion agent error: {e}")
        raise

if __name__ == "__main__":
    print(f"Starting Notion Integration Agent at {datetime.now()}")
    asyncio.run(run_notion_agent())
