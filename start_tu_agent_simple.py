#!/usr/bin/env python3
"""
Simplified Tu Agent Supervisor startup script
Focuses on core functionality with minimal dependencies
"""

import asyncio
import logging
import json
from datetime import datetime
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class SimpleTuAgent:
    def __init__(self):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.approval_queue = []
        self.running = True
        
    async def process_approvals(self):
        """Simple approval processing loop"""
        while self.running:
            try:
                # Check for pending approvals
                queue_file = self.base_path / "data" / "tu_agent" / "approval_queue.json"
                if queue_file.exists():
                    with open(queue_file, 'r') as f:
                        self.approval_queue = json.load(f)
                
                # Process queue
                if self.approval_queue:
                    logger.info(f"Processing {len(self.approval_queue)} pending approvals")
                    
                    # Auto-approve low-risk operations
                    approved = []
                    for request in self.approval_queue:
                        if request.get("risk_score", 1.0) < 0.3:
                            request["status"] = "approved"
                            request["approved_at"] = datetime.now().isoformat()
                            approved.append(request)
                    
                    # Update queue
                    remaining = [r for r in self.approval_queue if r not in approved]
                    with open(queue_file, 'w') as f:
                        json.dump(remaining, f, indent=2)
                    
                    if approved:
                        logger.info(f"Auto-approved {len(approved)} low-risk operations")
                
                # Update status
                status_file = self.base_path / "data" / "tu_agent" / "status.json"
                status_file.parent.mkdir(parents=True, exist_ok=True)
                with open(status_file, 'w') as f:
                    json.dump({
                        "status": "active",
                        "pid": os.getpid(),
                        "last_update": datetime.now().isoformat(),
                        "approvals_pending": len(self.approval_queue)
                    }, f, indent=2)
                
                await asyncio.sleep(5)  # Check every 5 seconds
                
            except Exception as e:
                logger.error(f"Error in approval processing: {e}")
                await asyncio.sleep(10)
    
    async def run(self):
        """Main run loop"""
        logger.info("Tu Agent Supervisor (Simple) starting...")
        
        try:
            await self.process_approvals()
        except KeyboardInterrupt:
            logger.info("Tu Agent stopped by user")
            self.running = False

import os

if __name__ == "__main__":
    agent = SimpleTuAgent()
    asyncio.run(agent.run())