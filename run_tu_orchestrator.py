#!/usr/bin/env python3
import asyncio
import sys
sys.path.append('/Users/nguythe/AiCan_2.0')
sys.path.append('/Users/nguythe/AiCan_2.0/packages/aican-core')

from tu_agent_refactored import TuMasterOrchestrator
from agents.state.models import create_initial_state

async def run_tu_orchestrator():
    """
    Run tu orchestrator
    """
    tu = TuMasterOrchestrator()
    await tu.initialize()
    print("Tu Master Orchestrator running...")
    
    # Keep running
    while True:
        await asyncio.sleep(60)
        status = await tu.get_agent_status()
        print(f"Tu Status: {status}")

if __name__ == "__main__":
    asyncio.run(run_tu_orchestrator())
