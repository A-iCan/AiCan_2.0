#!/usr/bin/env python3
"""
DevAge Server Agent - Enterprise Server Management and Coordination
Provides comprehensive server lifecycle management, deployment coordination, and health monitoring
"""

import asyncio
import json
import logging
import time
import psutil
import signal
import sys
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
import aiohttp
import socket

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - SERVER_AGENT - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('.devage/server_agent.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class ServerInstance:
    """Data class for server instance management"""
    name: str
    port: int
    pid: Optional[int] = None
    status: str = 'stopped'
    process_command: str = ''
    health_endpoint: str = '/health'
    auto_restart: bool = True
    resource_limits: Dict[str, Any] = None
    last_health_check: Optional[datetime] = None

class ServerAgent:
    """Enterprise server agent for comprehensive server management"""
    
    def __init__(self):
        self.running = True
        self.servers: Dict[str, ServerInstance] = {}
        self.metrics = {
            'start_time': time.time(),
            'servers_managed': 0,
            'deployments_completed': 0,
            'health_checks_performed': 0,
            'auto_restarts': 0,
            'alerts_generated': 0
        }
        
        # Initialize default servers
        self._initialize_default_servers()
        
    def _initialize_default_servers(self):
        """Initialize default server configurations"""
        default_servers = [
            {
                'name': 'AiCanFly_Web',
                'port': 3007,
                'process_command': 'PORT=3007 npm run dev',
                'health_endpoint': '/api/health',
                'auto_restart': True
            },
            {
                'name': 'S2_Dashboard', 
                'port': 9004,
                'process_command': 'node services/s2-dashboard-enhanced.js',
                'health_endpoint': '/health',
                'auto_restart': True
            },
            {
                'name': 'S2_Research_Hub',
                'port': 9014,
                'process_command': 'node services/s2-research-hub.js',
                'health_endpoint': '/health',
                'auto_restart': True
            },
            {
                'name': 'DevAge_Webhook_Listener',
                'port': 8899,
                'process_command': 'python3 -m devage.webhook_listener',
                'health_endpoint': '/status',
                'auto_restart': True
            },
            {
                'name': 'Integration_Hub',
                'port': 8080,
                'process_command': 'node services/integration-hub/devage-s2-bridge.js',
                'health_endpoint': '/health',
                'auto_restart': True
            }
        ]
        
        for server_config in default_servers:
            server = ServerInstance(**server_config)
            self.servers[server.name] = server
            logger.info(f"🔧 Registered server: {server.name} on port {server.port}")
            
    async def start(self):
        """Start the server agent monitoring and management loop"""
        logger.info("🚀 Server Agent Starting - Enterprise Server Management")
        logger.info(f"📊 Managing {len(self.servers)} server instances")
        
        # Register signal handlers for graceful shutdown
        signal.signal(signal.SIGTERM, self._signal_handler)
        signal.signal(signal.SIGINT, self._signal_handler)
        
        # Start initial server deployment
        await self._deploy_all_servers()
        
        # Main monitoring loop
        while self.running:
            try:
                await self._server_management_cycle()
                await asyncio.sleep(30)  # Check every 30 seconds
            except Exception as e:
                logger.error(f"❌ Server management cycle error: {e}")
                await asyncio.sleep(10)
                
        logger.info("✅ Server Agent shutdown complete")
        
    async def _deploy_all_servers(self):
        """Deploy all registered servers"""
        logger.info("🚀 Starting deployment of all registered servers")
        
        deployment_results = []
        for server_name, server in self.servers.items():
            try:
                result = await self._deploy_server(server_name)
                deployment_results.append({'server': server_name, 'success': result})
                if result:
                    self.metrics['deployments_completed'] += 1
            except Exception as e:
                logger.error(f"❌ Failed to deploy {server_name}: {e}")
                deployment_results.append({'server': server_name, 'success': False, 'error': str(e)})
        
        # Log deployment summary
        successful = len([r for r in deployment_results if r['success']])
        total = len(deployment_results)
        logger.info(f"📊 Deployment Summary: {successful}/{total} servers deployed successfully")
        
        return deployment_results
        
    async def _deploy_server(self, server_name: str) -> bool:
        """Deploy a specific server instance"""
        if server_name not in self.servers:
            logger.error(f"❌ Unknown server: {server_name}")
            return False
            
        server = self.servers[server_name]
        
        # Check if server is already running
        if await self._is_server_running(server):
            logger.info(f"✅ Server {server_name} already running on port {server.port}")
            return True
            
        # Check port availability
        if not await self._is_port_available(server.port):
            logger.warning(f"⚠️ Port {server.port} is busy, attempting to free for {server_name}")
            await self._free_port(server.port)
            
        # Deploy server
        try:
            logger.info(f"🚀 Deploying {server_name} on port {server.port}")
            
            # Start server process
            process = await asyncio.create_subprocess_shell(
                server.process_command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=Path.cwd()
            )
            
            server.pid = process.pid
            server.status = 'starting'
            
            # Wait for server to be ready
            await asyncio.sleep(3)
            
            # Verify server health
            if await self._check_server_health(server):
                server.status = 'running'
                logger.info(f"✅ Successfully deployed {server_name} (PID: {server.pid})")
                return True
            else:
                server.status = 'failed'
                logger.error(f"❌ Server {server_name} failed health check")
                return False
                
        except Exception as e:
            server.status = 'failed'
            logger.error(f"❌ Failed to deploy {server_name}: {e}")
            return False
            
    async def _server_management_cycle(self):
        """Execute one complete server management cycle"""
        cycle_start = time.time()
        
        # Check health of all servers
        healthy_servers = 0
        for server_name, server in self.servers.items():
            if await self._check_server_health(server):
                healthy_servers += 1
            else:
                # Attempt auto-restart if enabled
                if server.auto_restart and server.status == 'running':
                    logger.warning(f"🔄 Auto-restarting unhealthy server: {server_name}")
                    await self._restart_server(server_name)
                    self.metrics['auto_restarts'] += 1
                    
        self.metrics['health_checks_performed'] += len(self.servers)
        
        # Generate alerts if needed
        if healthy_servers < len(self.servers):
            unhealthy_count = len(self.servers) - healthy_servers
            await self._generate_alert(
                'SERVERS_UNHEALTHY',
                f'{unhealthy_count} server(s) unhealthy'
            )
            
        # Log status
        uptime = time.time() - self.metrics['start_time']
        logger.info(f"📊 Server Status - Healthy: {healthy_servers}/{len(self.servers)}, "
                   f"Uptime: {uptime:.0f}s, Health Checks: {self.metrics['health_checks_performed']}")
        
        # Save status to file
        await self._save_status({
            'timestamp': datetime.now().isoformat(),
            'uptime_seconds': uptime,
            'servers_managed': len(self.servers),
            'healthy_servers': healthy_servers,
            'deployments_completed': self.metrics['deployments_completed'],
            'auto_restarts': self.metrics['auto_restarts'],
            'agent_status': 'running'
        })
        
    async def _check_server_health(self, server: ServerInstance) -> bool:
        """Check health of a specific server"""
        if not server.pid:
            return False
            
        # Check if process is still running
        try:
            process = psutil.Process(server.pid)
            if not process.is_running():
                server.status = 'stopped'
                return False
        except psutil.NoSuchProcess:
            server.status = 'stopped'
            return False
            
        # HTTP health check
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=5)) as session:
                url = f"http://localhost:{server.port}{server.health_endpoint}"
                async with session.get(url) as response:
                    server.last_health_check = datetime.now()
                    return response.status == 200
        except Exception:
            return False
            
    async def _restart_server(self, server_name: str) -> bool:
        """Restart a specific server"""
        if server_name not in self.servers:
            return False
            
        server = self.servers[server_name]
        
        # Stop existing process
        if server.pid:
            try:
                process = psutil.Process(server.pid)
                process.terminate()
                process.wait(timeout=10)
            except Exception as e:
                logger.warning(f"⚠️ Error stopping {server_name}: {e}")
                
        server.pid = None
        server.status = 'stopped'
        
        # Redeploy
        return await self._deploy_server(server_name)
        
    async def _is_server_running(self, server: ServerInstance) -> bool:
        """Check if server is currently running"""
        if not server.pid:
            return False
            
        try:
            process = psutil.Process(server.pid)
            return process.is_running()
        except psutil.NoSuchProcess:
            return False
            
    async def _is_port_available(self, port: int) -> bool:
        """Check if a port is available"""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                result = sock.connect_ex(('localhost', port))
                return result != 0
        except Exception:
            return False
            
    async def _free_port(self, port: int):
        """Attempt to free a port by killing processes using it"""
        try:
            result = subprocess.run(
                ['lsof', '-ti', f':{port}'],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                pids = result.stdout.strip().split('\n')
                for pid in pids:
                    if pid:
                        try:
                            subprocess.run(['kill', '-9', pid])
                            logger.info(f"🔄 Killed process {pid} on port {port}")
                        except Exception as e:
                            logger.warning(f"⚠️ Could not kill process {pid}: {e}")
        except Exception as e:
            logger.warning(f"⚠️ Error freeing port {port}: {e}")
            
    async def _generate_alert(self, alert_type: str, message: str):
        """Generate an alert and log it"""
        self.metrics['alerts_generated'] += 1
        alert = {
            'timestamp': datetime.now().isoformat(),
            'type': alert_type,
            'message': message,
            'alert_id': f"server-{self.metrics['alerts_generated']}"
        }
        
        logger.warning(f"🚨 ALERT #{self.metrics['alerts_generated']}: {alert_type} - {message}")
        
        # Save alert to file
        alerts_file = Path('.devage/server_alerts.jsonl')
        with open(alerts_file, 'a') as f:
            f.write(json.dumps(alert) + '\n')
            
    async def _save_status(self, status: dict):
        """Save current status to file"""
        status_file = Path('.devage/server_status.json')
        with open(status_file, 'w') as f:
            json.dump(status, f, indent=2)
            
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully"""
        logger.info(f"📡 Server Agent received signal {signum}, shutting down...")
        self.running = False

async def main():
    """Main entry point for server agent"""
    agent = ServerAgent()
    
    # Create required directories
    Path('.devage').mkdir(exist_ok=True)
    
    try:
        await agent.start()
    except KeyboardInterrupt:
        logger.info("🛑 Server Agent interrupted by user")
    except Exception as e:
        logger.error(f"❌ Server Agent fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())