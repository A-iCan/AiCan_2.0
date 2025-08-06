#!/usr/bin/env python3
import asyncio
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)

async def main():
    """
    Main
    """
    logger.info("🚀 Simple task processor started")
    logger.info("✅ Ready to process tasks after 2am reset")
    
    while True:
        logger.info(f"⏰ Heartbeat: {datetime.now()}")
        await asyncio.sleep(60)  # Heartbeat every minute

if __name__ == "__main__":
    asyncio.run(main())
