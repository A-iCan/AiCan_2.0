#!/usr/bin/env python3
"""Run Tu Agent in autonomous mode"""

import asyncio
import sys
from pathlib import Path
import logging
from datetime import datetime
import json

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from aican.agents.tu_agent_supervisor import TuAgentSupervisor

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class TuAgentRunner:
    def __init__(self):
        self.tu_agent = None
        self.running = True
        
    async def initialize(self):
        """Initialize Tu Agent"""
        logger.info("🚀 Initializing Tu Agent...")
        self.tu_agent = TuAgentSupervisor()
        await self.tu_agent.initialize()
        logger.info("✅ Tu Agent initialized successfully")
        
    async def process_pending_tasks(self):
        """Process any pending approval tasks"""
        tasks_dir = Path("tasks/pending")
        if not tasks_dir.exists():
            return
            
        for task_file in tasks_dir.glob("*.json"):
            try:
                with open(task_file, 'r') as f:
                    task = json.load(f)
                
                logger.info(f"📋 Processing task: {task.get('id')}")
                
                # Process through Tu Agent
                result = await self.tu_agent.process_request({
                    'action': task.get('type', 'unknown'),
                    'details': task,
                    'requester': task.get('requester', 'system')
                })
                
                # Move to processed
                processed_dir = Path("tasks/processed")
                processed_dir.mkdir(parents=True, exist_ok=True)
                
                # Save result
                result_file = processed_dir / f"{task['id']}_result.json"
                with open(result_file, 'w') as f:
                    json.dump({
                        'task': task,
                        'result': result,
                        'processed_at': datetime.now().isoformat()
                    }, f, indent=2)
                
                # Remove from pending
                task_file.unlink()
                
                logger.info(f"✅ Task {task['id']} processed: {result.get('decision')}")
                
            except Exception as e:
                logger.error(f"❌ Error processing task {task_file}: {e}")
    
    async def monitor_system(self):
        """Monitor system activity"""
        while self.running:
            try:
                # Check for pending tasks
                await self.process_pending_tasks()
                
                # Monitor system health
                if hasattr(self.tu_agent, 'monitor_system_health'):
                    health = await self.tu_agent.monitor_system_health()
                    if health.get('alerts'):
                        for alert in health['alerts']:
                            logger.warning(f"⚠️ System Alert: {alert}")
                
                # Wait before next check
                await asyncio.sleep(10)  # Check every 10 seconds
                
            except Exception as e:
                logger.error(f"❌ Monitoring error: {e}")
                await asyncio.sleep(30)
    
    async def run(self):
        """Main run loop"""
        await self.initialize()
        
        logger.info("🚀 Tu Agent running in autonomous mode")
        logger.info("📍 Monitoring tasks/pending/ directory")
        logger.info("🔐 Full system access enabled")
        
        # Create task directories
        Path("tasks/pending").mkdir(parents=True, exist_ok=True)
        Path("tasks/processed").mkdir(parents=True, exist_ok=True)
        Path("tasks/approved").mkdir(parents=True, exist_ok=True)
        Path("tasks/rejected").mkdir(parents=True, exist_ok=True)
        
        # Start monitoring
        await self.monitor_system()
    
    def stop(self):
        """Stop the agent"""
        logger.info("🛑 Stopping Tu Agent...")
        self.running = False

async def main():
    runner = TuAgentRunner()
    
    try:
        await runner.run()
    except KeyboardInterrupt:
        logger.info("\n🛑 Shutdown requested")
        runner.stop()
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")
        runner.stop()

if __name__ == "__main__":
    asyncio.run(main())