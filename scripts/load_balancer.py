#!/usr/bin/env python3
"""
AiCan 2.0 Load Balancer and Failover System
Provides high availability and load distribution for agent services
"""

import asyncio
import aiohttp
import json
import time
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional
from pathlib import Path
import logging

class ServiceLoadBalancer:
    def __init__(self):
        self.services = {
            'workflow': {
                'primary': 'http://localhost:8000',
                'backup': [],  # Can add backup instances
                'health_endpoint': '/health',
                'weight': 1.0,
                'current_load': 0,
                'max_load': 100,
                'status': 'unknown'
            },
            'orchestrator': {
                'primary': 'http://localhost:8001', 
                'backup': [],
                'health_endpoint': '/health',
                'weight': 1.0,
                'current_load': 0,
                'max_load': 100,
                'status': 'unknown'
            },
            'webhook': {
                'primary': 'http://localhost:8080',
                'backup': [],
                'health_endpoint': '/health', 
                'weight': 1.0,
                'current_load': 0,
                'max_load': 100,
                'status': 'unknown'
            }
        }
        
        self.failover_config = {
            'health_check_interval': 30,  # seconds
            'failure_threshold': 3,  # consecutive failures
            'recovery_threshold': 2,  # consecutive successes
            'circuit_breaker_timeout': 300  # 5 minutes
        }
        
        self.service_states = {}
        self.request_queue = asyncio.Queue()
        self.setup_logging()
        
    def setup_logging(self):
        """Setup logging for load balancer"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - LoadBalancer - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger('LoadBalancer')
        
    async def health_check(self, service_name: str, url: str) -> bool:
        """Check if a service is healthy"""
        try:
            timeout = aiohttp.ClientTimeout(total=5)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                health_url = url + self.services[service_name]['health_endpoint']
                async with session.get(health_url) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data.get('status') == 'healthy'
            return False
        except Exception as e:
            self.logger.warning(f"Health check failed for {service_name} at {url}: {e}")
            return False
    
    async def update_service_status(self, service_name: str):
        """Update service status and handle failover logic"""
        service = self.services[service_name]
        
        # Initialize state if not exists
        if service_name not in self.service_states:
            self.service_states[service_name] = {
                'consecutive_failures': 0,
                'consecutive_successes': 0,
                'circuit_breaker_opened': False,
                'circuit_breaker_opened_at': None,
                'last_health_check': None
            }
        
        state = self.service_states[service_name]
        
        # Check circuit breaker timeout
        if (state['circuit_breaker_opened'] and 
            state['circuit_breaker_opened_at'] and
            time.time() - state['circuit_breaker_opened_at'] > self.failover_config['circuit_breaker_timeout']):
            
            self.logger.info(f"Circuit breaker timeout reached for {service_name}, attempting recovery")
            state['circuit_breaker_opened'] = False
            state['consecutive_failures'] = 0
        
        # Skip health check if circuit breaker is open
        if state['circuit_breaker_opened']:
            service['status'] = 'circuit_open'
            return
        
        # Perform health check
        is_healthy = await self.health_check(service_name, service['primary'])
        state['last_health_check'] = time.time()
        
        if is_healthy:
            service['status'] = 'healthy'
            state['consecutive_failures'] = 0
            state['consecutive_successes'] += 1
            
            # Reset circuit breaker if recovery threshold met
            if (state['consecutive_successes'] >= self.failover_config['recovery_threshold'] and
                state['circuit_breaker_opened']):
                self.logger.info(f"Service {service_name} recovered, closing circuit breaker")
                state['circuit_breaker_opened'] = False
                
        else:
            service['status'] = 'unhealthy'
            state['consecutive_successes'] = 0
            state['consecutive_failures'] += 1
            
            # Open circuit breaker if failure threshold met
            if state['consecutive_failures'] >= self.failover_config['failure_threshold']:
                if not state['circuit_breaker_opened']:
                    self.logger.error(f"Opening circuit breaker for {service_name} after {state['consecutive_failures']} failures")
                    state['circuit_breaker_opened'] = True
                    state['circuit_breaker_opened_at'] = time.time()
                    service['status'] = 'circuit_open'
    
    async def get_best_endpoint(self, service_name: str) -> Optional[str]:
        """Get the best available endpoint for a service"""
        service = self.services.get(service_name)
        if not service:
            return None
        
        # Check if primary is available
        if service['status'] == 'healthy':
            return service['primary']
        
        # Try backup endpoints if primary is down
        for backup_url in service['backup']:
            if await self.health_check(service_name, backup_url):
                self.logger.info(f"Using backup endpoint {backup_url} for {service_name}")
                return backup_url
        
        # Return primary even if unhealthy (let the request fail with proper error)
        self.logger.warning(f"No healthy endpoints available for {service_name}")
        return service['primary']
    
    async def proxy_request(self, service_name: str, path: str, method: str = 'GET', 
                          data: Any = None, headers: Dict = None) -> Dict[str, Any]:
        """Proxy a request to the appropriate service endpoint"""
        endpoint = await self.get_best_endpoint(service_name)
        if not endpoint:
            return {
                'error': f'No endpoint available for service {service_name}',
                'status_code': 503
            }
        
        url = f"{endpoint.rstrip('/')}/{path.lstrip('/')}"
        
        try:
            timeout = aiohttp.ClientTimeout(total=30)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                kwargs = {'headers': headers or {}}
                
                if method.upper() == 'POST' and data:
                    if isinstance(data, dict):
                        kwargs['json'] = data
                    else:
                        kwargs['data'] = data
                
                async with session.request(method.upper(), url, **kwargs) as response:
                    try:
                        response_data = await response.json()
                    except:
                        response_data = await response.text()
                    
                    return {
                        'data': response_data,
                        'status_code': response.status,
                        'endpoint_used': endpoint
                    }
                    
        except Exception as e:
            self.logger.error(f"Request failed to {url}: {e}")
            return {
                'error': str(e),
                'status_code': 500,
                'endpoint_used': endpoint
            }
    
    async def start_health_monitoring(self):
        """Start continuous health monitoring"""
        self.logger.info("Starting health monitoring")
        
        while True:
            try:
                # Update status for all services
                tasks = []
                for service_name in self.services:
                    tasks.append(self.update_service_status(service_name))
                
                await asyncio.gather(*tasks)
                
                # Log current status
                healthy_services = sum(1 for s in self.services.values() if s['status'] == 'healthy')
                total_services = len(self.services)
                
                self.logger.info(f"Health check completed - {healthy_services}/{total_services} services healthy")
                
                # Log individual service status
                for name, service in self.services.items():
                    status = service['status']
                    state = self.service_states.get(name, {})
                    failures = state.get('consecutive_failures', 0)
                    
                    if status != 'healthy':
                        self.logger.warning(f"Service {name}: {status} (failures: {failures})")
                
                await asyncio.sleep(self.failover_config['health_check_interval'])
                
            except Exception as e:
                self.logger.error(f"Error in health monitoring: {e}")
                await asyncio.sleep(10)
    
    def get_status_report(self) -> Dict[str, Any]:
        """Get comprehensive status report"""
        return {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'services': {
                name: {
                    'primary_endpoint': service['primary'],
                    'backup_endpoints': service['backup'],
                    'status': service['status'],
                    'current_load': service['current_load'],
                    'max_load': service['max_load'],
                    'weight': service['weight'],
                    'state': self.service_states.get(name, {})
                }
                for name, service in self.services.items()
            },
            'failover_config': self.failover_config,
            'overall_health': {
                'healthy_services': sum(1 for s in self.services.values() if s['status'] == 'healthy'),
                'total_services': len(self.services),
                'circuit_breakers_open': sum(1 for state in self.service_states.values() 
                                           if state.get('circuit_breaker_opened', False))
            }
        }
    
    async def add_backup_endpoint(self, service_name: str, backup_url: str):
        """Add a backup endpoint for a service"""
        if service_name in self.services:
            self.services[service_name]['backup'].append(backup_url)
            self.logger.info(f"Added backup endpoint {backup_url} for {service_name}")
        else:
            self.logger.error(f"Service {service_name} not found")
    
    async def remove_backup_endpoint(self, service_name: str, backup_url: str):
        """Remove a backup endpoint for a service"""
        if service_name in self.services:
            if backup_url in self.services[service_name]['backup']:
                self.services[service_name]['backup'].remove(backup_url)
                self.logger.info(f"Removed backup endpoint {backup_url} for {service_name}")
        else:
            self.logger.error(f"Service {service_name} not found")

class LoadBalancerAPI:
    """HTTP API for the load balancer"""
    
    def __init__(self, load_balancer: ServiceLoadBalancer, port: int = 8090):
        self.load_balancer = load_balancer
        self.port = port
        self.app = None
    
    async def start_server(self):
        """Start the load balancer API server"""
        from aiohttp import web
        
        app = web.Application()
        
        # Status endpoint
        app.router.add_get('/status', self.get_status)
        
        # Health check endpoint
        app.router.add_get('/health', self.health_check)
        
        # Proxy endpoints
        app.router.add_route('*', '/proxy/{service}/{path:.*}', self.proxy_handler)
        
        runner = web.AppRunner(app)
        await runner.setup()
        
        site = web.TCPSite(runner, '0.0.0.0', self.port)
        await site.start()
        
        print(f"✅ Load Balancer API started on port {self.port}")
        return runner
    
    async def get_status(self, request):
        """Get load balancer status"""
        from aiohttp import web
        status = self.load_balancer.get_status_report()
        return web.json_response(status)
    
    async def health_check(self, request):
        """Load balancer health check"""
        from aiohttp import web
        return web.json_response({'status': 'healthy', 'service': 'load_balancer'})
    
    async def proxy_handler(self, request):
        """Handle proxy requests"""
        from aiohttp import web
        
        service = request.match_info['service']
        path = request.match_info['path']
        
        # Get request data
        headers = dict(request.headers)
        method = request.method
        
        try:
            if method in ['POST', 'PUT', 'PATCH']:
                if 'application/json' in headers.get('content-type', ''):
                    data = await request.json()
                else:
                    data = await request.text()
            else:
                data = None
        except:
            data = None
        
        # Proxy the request
        result = await self.load_balancer.proxy_request(service, path, method, data, headers)
        
        return web.json_response(result, status=result.get('status_code', 200))

async def main():
    """Main entry point"""
    # Initialize load balancer
    load_balancer = ServiceLoadBalancer()
    
    # Start health monitoring
    health_task = asyncio.create_task(load_balancer.start_health_monitoring())
    
    # Start API server
    api = LoadBalancerAPI(load_balancer)
    api_runner = await api.start_server()
    
    print("🔄 AiCan 2.0 Load Balancer & Failover System")
    print("=" * 50)
    print("✅ Health monitoring active")
    print("✅ Load balancer API running on http://localhost:8090")
    print("\nEndpoints:")
    print("  📊 Status: http://localhost:8090/status")
    print("  🏥 Health: http://localhost:8090/health") 
    print("  🔀 Proxy: http://localhost:8090/proxy/{service}/{path}")
    print("\nPress Ctrl+C to stop")
    
    try:
        # Wait for tasks
        await health_task
    except KeyboardInterrupt:
        print("\n🛑 Shutting down load balancer...")
        health_task.cancel()
        await api_runner.cleanup()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("👋 Load balancer stopped")