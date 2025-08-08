#!/usr/bin/env python3
"""
Simple test agent for deployment testing
"""

import asyncio
import logging
import signal
import sys
import time
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TestAgent:
    def __init__(self):
        self.running = True
        self.name = sys.argv[0] if sys.argv else "test_agent"
        
    def handle_shutdown(self, signum, frame):
        logger.info(f"Received signal {signum}, shutting down")
        self.running = False
        
    async def run(self):
        """Main agent loop"""
        logger.info(f"Test agent {self.name} started at {datetime.now()}")
        
        # Register signal handlers
        signal.signal(signal.SIGTERM, self.handle_shutdown)
        signal.signal(signal.SIGINT, self.handle_shutdown)
        
        iteration = 0
        while self.running:
            iteration += 1
            if iteration % 10 == 0:
                logger.info(f"Agent {self.name} heartbeat #{iteration}")
                
            await asyncio.sleep(3)
            
        logger.info(f"Test agent {self.name} stopped")

async def main():
    agent = TestAgent()
    await agent.run()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Agent interrupted")
    except Exception as e:
        logger.error(f"Agent error: {e}")