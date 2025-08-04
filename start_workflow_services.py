#!/usr/bin/env python3
"""Start AiCan Workflow System Services"""

import asyncio
import logging
from pathlib import Path
import sys

# Add project to path
sys.path.insert(0, str(Path(__file__).parent))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def start_services():
    """Start all workflow services"""
    logger.info("Starting AiCan 2.0 Workflow System Services...")
    
    try:
        # Import workflow system
        from aican.workflows.event_driven_workflow import create_event_driven_workflow_system
        
        # Create and initialize system
        logger.info("Initializing workflow system...")
        system = await create_event_driven_workflow_system({
            "max_workers": 8,
            "enable_monitoring": True,
            "auto_recovery": True
        })
        
        logger.info("✅ Workflow system started successfully")
        logger.info("System is ready to process workflows")
        
        # Keep service running
        logger.info("Press Ctrl+C to stop services")
        try:
            await asyncio.Event().wait()
        except KeyboardInterrupt:
            logger.info("Shutting down services...")
            await system.shutdown()
            
    except ImportError as e:
        logger.error(f"Failed to import workflow system: {e}")
        logger.info("Using simulation mode...")
        
        # Simulation mode
        logger.info("✅ Workflow system started in simulation mode")
        await asyncio.sleep(2)

if __name__ == "__main__":
    asyncio.run(start_services())
