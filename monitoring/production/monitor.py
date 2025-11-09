#!/usr/bin/env python3
"""
Production Monitoring Script for OpenAI Deployment System
"""

import asyncio
import json
import logging
import psutil
import subprocess
import time
from datetime import datetime
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ProductionMonitor:
    def __init__(self):
        self.config_file = Path('/Users/nguythe/AiCan_2.0/config/production/monitoring.json')
        self.metrics_file = Path('/Users/nguythe/AiCan_2.0/logs/production/metrics.json')
        
    async def run_monitoring_cycle(self):
        """Run one monitoring cycle"""
        try:
            # Load configuration
            with open(self.config_file, 'r') as f:
                config = json.load(f)
                
            # Collect metrics
            metrics = {
                'timestamp': datetime.now().isoformat(),
                'cpu_percent': psutil.cpu_percent(interval=1),
                'memory_percent': psutil.virtual_memory().percent,
                'disk_percent': psutil.disk_usage('/').percent,
                'agent_count': self._count_agents(),
                'system_uptime': self._get_uptime()
            }
            
            # Check thresholds
            alerts = []
            thresholds = config.get('thresholds', {})
            
            if metrics['cpu_percent'] > thresholds.get('cpu', 85):
                alerts.append(f"High CPU: {metrics['cpu_percent']}%")
                
            if metrics['memory_percent'] > thresholds.get('memory', 90):
                alerts.append(f"High Memory: {metrics['memory_percent']}%")
                
            # Save metrics
            metrics['alerts'] = alerts
            with open(self.metrics_file, 'a') as f:
                f.write(json.dumps(metrics) + '\n')
                
            # Log alerts
            for alert in alerts:
                logger.warning(f"ALERT: {alert}")
                
        except Exception as e:
            logger.error(f"Monitoring cycle failed: {e}")
            
    def _count_agents(self) -> int:
        """Count running OpenAI agents"""
        try:
            result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
            count = 0
            for line in result.stdout.split('\n'):
                if 'openai' in line.lower() and 'python' in line and 'grep' not in line:
                    count += 1
            return count
        except:
            return 0
            
    def _get_uptime(self) -> float:
        """Get system uptime in hours"""
        try:
            uptime = time.time() - psutil.boot_time()
            return uptime / 3600
        except:
            return 0
            
    async def run(self):
        """Main monitoring loop"""
        logger.info("Starting production monitoring")
        
        while True:
            await self.run_monitoring_cycle()
            await asyncio.sleep(60)  # Run every minute
            
if __name__ == "__main__":
    monitor = ProductionMonitor()
    asyncio.run(monitor.run())
