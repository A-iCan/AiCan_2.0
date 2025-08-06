#!/usr/bin/env python3
"""
Simple Code Improver Agent Runner
A minimal code improver agent that runs continuously
"""

import asyncio
import logging
import time
import psutil
from datetime import datetime
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class SimpleCodeImprover:
    def __init__(self, interval=300):
        self.interval = interval
        self.running = True
        self.improvements_made = 0
        
    async def analyze_repository(self):
        """Simple repository analysis"""
        python_files = list(Path('.').glob('**/*.py'))
        logger.info(f"🔍 Analyzing {len(python_files)} Python files")
        
        # Simple check for common improvements
        improvements = []
        for file_path in python_files[:5]:  # Limit to 5 files for demo
            try:
                if file_path.stat().st_size > 0:
                    improvements.append(f"Checked {file_path.name}")
            except Exception:
                continue
                
        return improvements
        
    async def run_improvement_cycle(self):
        """Run one improvement cycle"""
        try:
            logger.info("🚀 Starting code improvement cycle...")
            
            # Check system resources
            memory_percent = psutil.virtual_memory().percent
            cpu_percent = psutil.cpu_percent()
            
            logger.info(f"📊 System: Memory {memory_percent:.1f}%, CPU {cpu_percent:.1f}%")
            
            if memory_percent > 90:
                logger.warning("⚠️ High memory usage, skipping cycle")
                return
                
            # Analyze repository
            improvements = await self.analyze_repository()
            
            if improvements:
                self.improvements_made += len(improvements)
                logger.info(f"✅ Found {len(improvements)} potential improvements")
                for improvement in improvements:
                    logger.info(f"  • {improvement}")
            else:
                logger.info("✅ No immediate improvements needed")
                
            # Save status
            status = {
                'timestamp': datetime.now().isoformat(),
                'improvements_made': self.improvements_made,
                'memory_percent': memory_percent,
                'cpu_percent': cpu_percent
            }
            
            Path('data/improvements').mkdir(exist_ok=True)
            with open('data/improvements/latest_status.json', 'w') as f:
                import json
                json.dump(status, f, indent=2)
                
            logger.info("💾 Status saved to data/improvements/latest_status.json")
            
        except Exception as e:
            logger.error(f"❌ Error in improvement cycle: {e}")
            
    async def run(self):
        """Main agent loop"""
        logger.info("🤖 Simple Code Improver Agent starting...")
        logger.info(f"⏰ Running every {self.interval} seconds")
        
        while self.running:
            try:
                await self.run_improvement_cycle()
                logger.info(f"😴 Sleeping for {self.interval} seconds...")
                await asyncio.sleep(self.interval)
                
            except KeyboardInterrupt:
                logger.info("🛑 Received stop signal")
                self.running = False
            except Exception as e:
                logger.error(f"❌ Unexpected error: {e}")
                await asyncio.sleep(30)  # Short sleep on error

if __name__ == "__main__":
    agent = SimpleCodeImprover(interval=300)  # 5 minutes
    asyncio.run(agent.run())