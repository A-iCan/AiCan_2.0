#!/usr/bin/env python3
import asyncio
import sys
import logging
from pathlib import Path

sys.path.insert(0, '/Users/nguythe/AiCan_2.0')

from vscode_copilot_tool_monitor import VSCodeCopilotToolMonitor

async def main():
    # Load configuration
    config_path = Path('/Users/nguythe/AiCan_2.0/config') / 'vscode_monitor_config.json'
    
    # Create and start monitor
    monitor = VSCodeCopilotToolMonitor(config_path)
    
    try:
        await monitor.start()
        
        # Log startup
        logging.info("VSCode Copilot Tool Monitor started successfully")
        
        # Keep running
        while True:
            await asyncio.sleep(60)
            
    except KeyboardInterrupt:
        logging.info("Shutdown requested")
    except Exception as e:
        logging.error(f"Monitor error: {e}")
    finally:
        await monitor.stop()

if __name__ == "__main__":
    asyncio.run(main())
