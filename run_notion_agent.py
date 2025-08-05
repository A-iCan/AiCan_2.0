#!/usr/bin/env python3
import asyncio
import sys
sys.path.append('/Users/nguythe/AiCan_2.0')

from notion_integration_agent import NotionIntegrationAgent
from aican.state.models import create_initial_state

async def run_notion_agent():
    """
    Run notion agent
    """
    notion = NotionIntegrationAgent()
    await notion.initialize()
    print("Notion Integration Agent running...")
    
    # Keep running
    while True:
        await asyncio.sleep(60)
        status = await notion.get_status()
        print(f"Notion Status: {status}")

if __name__ == "__main__":
    asyncio.run(run_notion_agent())
