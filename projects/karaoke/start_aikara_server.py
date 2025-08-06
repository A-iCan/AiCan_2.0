#!/usr/bin/env python3
"""
Start AiKara Integration Server
"""

import asyncio
import subprocess
import sys
import os

async def start_server():
    """Start the AiKara integration server"""
    print("🎵 Starting AiKara Integration Server...")
    
    # Run the server
    try:
        process = await asyncio.create_subprocess_exec(
            sys.executable, 
            "aikara_karaoke_integration.py",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        
        # Read output
        while True:
            line = await process.stdout.readline()
            if not line:
                break
            print(line.decode().strip())
            
    except Exception as e:
        print(f"Error starting server: {e}")

if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    asyncio.run(start_server())