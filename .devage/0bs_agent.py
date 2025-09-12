#!/usr/bin/env python3
"""
0bs (Observability) Agent - Enterprise Grade Monitoring and Orchestration
Provides real-time system monitoring, health checks, and coordination
"""

import asyncio
import json
import logging
import time
import psutil
import signal
import sys
from datetime import datetime
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - 0BS_AGENT - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('0bs_agent.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class ObservabilityAgent:
    """Enterprise observability and orchestration agent"""
    
    def __init__(self):
        self.running = True
        self.metrics = {
            'start_time': time.time(),
            'health_checks': 0,
            'alerts_generated': 0,
            'services_monitored': 0
        }
        self.monitored_services = [
            {'name': 'S2_Dashboard', 'port': 9004, 'endpoint': '/health'},
            {'name': 'S2_Research_Hub', 'port': 9014, 'endpoint': '/health'},
            {'name': 'Continuous_Verification', 'process': 'continuous_verification_agent.py'}
        ]
        
    async def start(self):
        """Start the 0bs agent monitoring loop"""
        logger.info("🚀 0bs Agent Starting - Enterprise Observability System")
        logger.info(f"📊 Monitoring {len(self.monitored_services)} services")
        
        # Register signal handlers for graceful shutdown
        signal.signal(signal.SIGTERM, self._signal_handler)
        signal.signal(signal.SIGINT, self._signal_handler)
        
        # Main monitoring loop
        while self.running:
            try:
                await self._monitoring_cycle()
                await asyncio.sleep(30)  # Check every 30 seconds
            except Exception as e:
                logger.error(f"❌ Monitoring cycle error: {e}")
                await asyncio.sleep(10)
                
        logger.info("✅ 0bs Agent shutdown complete")
    
    async def _monitoring_cycle(self):
        """Execute one complete monitoring cycle"""
        cycle_start = time.time()
        
        # System resource monitoring
        memory_percent = psutil.virtual_memory().percent
        cpu_percent = psutil.cpu_percent()
        disk_percent = psutil.disk_usage('/').percent
        
        # Service health checks
        healthy_services = 0
        for service in self.monitored_services:
            if await self._check_service_health(service):
                healthy_services += 1
        
        # Update metrics
        self.metrics['health_checks'] += 1
        self.metrics['services_monitored'] = len(self.monitored_services)
        
        # Generate alerts if needed
        if memory_percent > 90:
            await self._generate_alert('HIGH_MEMORY', f'Memory usage: {memory_percent:.1f}%')
        if cpu_percent > 95:
            await self._generate_alert('HIGH_CPU', f'CPU usage: {cpu_percent:.1f}%')
        if healthy_services < len(self.monitored_services):
            unhealthy = len(self.monitored_services) - healthy_services
            await self._generate_alert('SERVICE_DOWN', f'{unhealthy} service(s) unhealthy')
        
        # Log status
        uptime = time.time() - self.metrics['start_time']
        logger.info(f"📊 Health Check #{self.metrics['health_checks']} - "
                   f"Memory: {memory_percent:.1f}%, CPU: {cpu_percent:.1f}%, "
                   f"Services: {healthy_services}/{len(self.monitored_services)}, "
                   f"Uptime: {uptime:.0f}s")
        
        # Save status to file
        await self._save_status({
            'timestamp': datetime.now().isoformat(),
            'uptime_seconds': uptime,
            'health_checks_completed': self.metrics['health_checks'],
            'alerts_generated': self.metrics['alerts_generated'],
            'system_resources': {
                'memory_percent': memory_percent,
                'cpu_percent': cpu_percent,
                'disk_percent': disk_percent
            },
            'services_status': {
                'total': len(self.monitored_services),
                'healthy': healthy_services,
                'unhealthy': len(self.monitored_services) - healthy_services
            },
            'agent_status': 'running'
        })
    
    async def _check_service_health(self, service: dict) -> bool:
        """Check health of a specific service"""
        try:
            if 'port' in service:
                # HTTP service check
                import aiohttp
                async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=5)) as session:
                    url = f"http://localhost:{service['port']}{service.get('endpoint', '/health')}"
                    async with session.get(url) as response:
                        return response.status == 200
            elif 'process' in service:
                # Process check
                for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                    try:
                        if service['process'] in ' '.join(proc.info['cmdline'] or []):
                            return True
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        continue
                return False
        except Exception as e:
            logger.warning(f"⚠️  Health check failed for {service['name']}: {e}")
            return False
        
        return True
    
    async def _generate_alert(self, alert_type: str, message: str):
        """Generate an alert and log it"""
        self.metrics['alerts_generated'] += 1
        alert = {
            'timestamp': datetime.now().isoformat(),
            'type': alert_type,
            'message': message,
            'alert_id': f"0bs-{self.metrics['alerts_generated']}"
        }
        
        logger.warning(f"🚨 ALERT #{self.metrics['alerts_generated']}: {alert_type} - {message}")
        
        # Save alert to file
        alerts_file = Path('.devage/0bs_alerts.jsonl')
        with open(alerts_file, 'a') as f:
            f.write(json.dumps(alert) + '\n')
    
    async def _save_status(self, status: dict):
        """Save current status to file"""
        status_file = Path('.devage/0bs_status.json')
        with open(status_file, 'w') as f:
            json.dump(status, f, indent=2)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully"""
        logger.info(f"📡 0bs Agent received signal {signum}, shutting down...")
        self.running = False

async def main():
    """Main entry point for 0bs agent"""
    agent = ObservabilityAgent()
    
    # Create required directories
    Path('.devage').mkdir(exist_ok=True)
    
    try:
        await agent.start()
    except KeyboardInterrupt:
        logger.info("🛑 0bs Agent interrupted by user")
    except Exception as e:
        logger.error(f"❌ 0bs Agent fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())