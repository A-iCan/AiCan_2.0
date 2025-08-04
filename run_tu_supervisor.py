from typing import Any

import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path('.').resolve()))

from aican.agents.tu_agent_supervisor import TuAgentSupervisor

async def main() -> Any:
    """
    Main
    """
    agent = TuAgentSupervisor()
    await agent.initialize()
    print("Tu Agent Supervisor running...")
    
    # Keep running
    while True:
        await asyncio.sleep(60)

if __name__ == "__main__":
    asyncio.run(main())
