from typing import Any

import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path('.').resolve()))

try:
    from aican.agents.aios_workflow_agent import AiOSWorkflowAgent
    
    async def main() -> Any:
        """
        Main
        """
        agent = AiOSWorkflowAgent()
        await agent.initialize()
        print("Workflow Manager running...")
        while True:
            await asyncio.sleep(60)
    
    asyncio.run(main())
except Exception as e:
    print(f"Workflow manager not available: {e}")
    # Keep process alive as placeholder
    import time
    while True:
        time.sleep(60)
