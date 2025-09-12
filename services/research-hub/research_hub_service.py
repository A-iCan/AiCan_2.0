#!/usr/bin/env python3
"""
Research Hub Microservice - Enterprise Stateless Design
Following Google SRE, AWS Well-Architected, and Salesforce microservice patterns
Port: 9014 | Health: /health | Metrics: /metrics
"""

import asyncio
import json
import time
import os
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum
import aiohttp
from aiohttp import web, ClientSession
import logging
from prometheus_client import Counter, Histogram, generate_latest
import signal
import sys

# Configure structured logging (Google Cloud Logging format)
logging.basicConfig(
    level=logging.INFO,
    format='{"timestamp": "%(asctime)s", "severity": "%(levelname)s", "message": "%(message)s", "service": "research-hub"}'
)
logger = logging.getLogger(__name__)

# Prometheus metrics (AWS CloudWatch compatible)
REQUEST_COUNT = Counter('research_hub_requests_total', 'Total requests', ['method', 'endpoint', 'status'])
REQUEST_DURATION = Histogram('research_hub_request_duration_seconds', 'Request duration')

class ServiceStatus(Enum):
    STARTING = "starting"
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"

@dataclass
class HealthCheck:
    status: str
    timestamp: str
    uptime_seconds: float
    version: str = "1.0.0"
    dependencies: Dict[str, bool] = None
    memory_mb: Optional[float] = None
    
    def __post_init__(self):
        if self.dependencies is None:
            self.dependencies = {}

class ResearchHubService:
    """Stateless Research Hub microservice with enterprise patterns"""
    
    def __init__(self, port: int = 9014):
        self.port = port
        self.start_time = time.time()
        self.status = ServiceStatus.STARTING
        self.app = web.Application(middlewares=[self._request_middleware])
        self.session: Optional[ClientSession] = None
        
        # Circuit breaker pattern (Salesforce style)
        self.circuit_breaker = {
            'failure_count': 0,
            'last_failure': None,
            'state': 'closed'  # closed, open, half-open
        }
        
        # Service registry for dependencies
        self.dependencies = {
            'continuous_verification': 'http://localhost:8080/status',
            'agent_persistence': 'http://localhost:8081/health'
        }
        
        self._setup_routes()
        self._setup_graceful_shutdown()
    
    def _setup_routes(self):
        """Setup REST API routes following OpenAPI 3.0 specification"""
        # Health and observability endpoints (Google SRE patterns)
        self.app.router.add_get('/health', self._health_check)
        self.app.router.add_get('/health/ready', self._readiness_check)
        self.app.router.add_get('/health/live', self._liveness_check)
        self.app.router.add_get('/metrics', self._metrics_endpoint)
        
        # Research API endpoints
        self.app.router.add_get('/api/v1/research/status', self._get_research_status)
        self.app.router.add_post('/api/v1/research/query', self._research_query)
        self.app.router.add_get('/api/v1/research/results/{query_id}', self._get_research_results)
        
        # Admin endpoints (Microsoft Azure DevOps style)
        self.app.router.add_get('/admin/info', self._service_info)
        self.app.router.add_post('/admin/circuit-breaker/reset', self._reset_circuit_breaker)
    
    async def _request_middleware(self, request: web.Request, handler):
        """Request middleware for observability and circuit breaking"""
        start_time = time.time()
        
        try:
            # Circuit breaker check
            if self._is_circuit_open():
                REQUEST_COUNT.labels(
                    method=request.method,
                    endpoint=request.path,
                    status='503'
                ).inc()
                raise web.HTTPServiceUnavailable(text="Circuit breaker open")
            
            response = await handler(request)
            
            # Record success metrics
            REQUEST_COUNT.labels(
                method=request.method,
                endpoint=request.path,
                status=str(response.status)
            ).inc()
            
            REQUEST_DURATION.observe(time.time() - start_time)
            
            # Reset circuit breaker on success
            self._record_success()
            
            return response
            
        except Exception as e:
            # Record failure metrics
            REQUEST_COUNT.labels(
                method=request.method,
                endpoint=request.path,
                status='500'
            ).inc()
            
            self._record_failure()
            
            logger.error(f"Request failed: {str(e)}")
            raise
    
    def _is_circuit_open(self) -> bool:
        """Salesforce-style circuit breaker implementation"""
        if self.circuit_breaker['state'] == 'closed':
            return False
            
        if self.circuit_breaker['state'] == 'open':
            # Check if we should move to half-open
            if (time.time() - self.circuit_breaker['last_failure']) > 60:  # 60s timeout
                self.circuit_breaker['state'] = 'half-open'
                return False
            return True
            
        # half-open state - allow one request through
        return False
    
    def _record_failure(self):
        """Record failure for circuit breaker"""
        self.circuit_breaker['failure_count'] += 1
        self.circuit_breaker['last_failure'] = time.time()
        
        if self.circuit_breaker['failure_count'] >= 5:  # Threshold
            self.circuit_breaker['state'] = 'open'
            logger.warning("Circuit breaker opened due to failures")
    
    def _record_success(self):
        """Record success for circuit breaker"""
        if self.circuit_breaker['state'] == 'half-open':
            self.circuit_breaker['state'] = 'closed'
            self.circuit_breaker['failure_count'] = 0
            logger.info("Circuit breaker closed - service recovered")
    
    async def _health_check(self, request: web.Request) -> web.Response:
        """AWS Application Load Balancer compatible health check"""
        try:
            uptime = time.time() - self.start_time
            
            # Check dependencies (Keizu LTD pattern)
            dependencies_healthy = await self._check_dependencies()
            
            # Determine overall health
            if all(dependencies_healthy.values()):
                status = ServiceStatus.HEALTHY.value
            elif any(dependencies_healthy.values()):
                status = ServiceStatus.DEGRADED.value
            else:
                status = ServiceStatus.UNHEALTHY.value
            
            health = HealthCheck(
                status=status,
                timestamp=datetime.now(timezone.utc).isoformat(),
                uptime_seconds=uptime,
                dependencies=dependencies_healthy,
                memory_mb=self._get_memory_usage()
            )
            
            # Update service status
            if status == ServiceStatus.HEALTHY.value:
                self.status = ServiceStatus.HEALTHY
            elif status == ServiceStatus.DEGRADED.value:
                self.status = ServiceStatus.DEGRADED
            else:
                self.status = ServiceStatus.UNHEALTHY
            
            status_code = 200 if status != ServiceStatus.UNHEALTHY.value else 503
            
            return web.json_response(
                asdict(health),
                status=status_code
            )
            
        except Exception as e:
            logger.error(f"Health check failed: {str(e)}")
            return web.json_response(
                {'status': 'unhealthy', 'error': str(e)},
                status=503
            )
    
    async def _readiness_check(self, request: web.Request) -> web.Response:
        """Kubernetes readiness probe compatible"""
        try:
            # Check if service is ready to handle requests
            if self.status == ServiceStatus.STARTING:
                return web.json_response({'ready': False}, status=503)
            
            # Check critical dependencies only
            critical_deps = await self._check_dependencies()
            ready = any(critical_deps.values())  # At least one dependency healthy
            
            return web.json_response(
                {'ready': ready, 'timestamp': datetime.now(timezone.utc).isoformat()},
                status=200 if ready else 503
            )
            
        except Exception as e:
            return web.json_response({'ready': False, 'error': str(e)}, status=503)
    
    async def _liveness_check(self, request: web.Request) -> web.Response:
        """Kubernetes liveness probe compatible"""
        # Simple liveness check - service is alive if it can respond
        return web.json_response({
            'alive': True,
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'uptime_seconds': time.time() - self.start_time
        })
    
    async def _metrics_endpoint(self, request: web.Request) -> web.Response:
        """Prometheus metrics endpoint"""
        metrics_data = generate_latest()
        return web.Response(
            text=metrics_data.decode('utf-8'),
            content_type='text/plain; version=0.0.4; charset=utf-8'
        )
    
    async def _check_dependencies(self) -> Dict[str, bool]:
        """Check health of dependent services"""
        dependency_status = {}
        
        if not self.session:
            # Mock dependency checks for now
            dependency_status = {
                'continuous_verification': True,  # We know this is running
                'agent_persistence': True         # We know this is running
            }
        else:
            for name, url in self.dependencies.items():
                try:
                    async with self.session.get(url, timeout=2) as response:
                        dependency_status[name] = response.status == 200
                except Exception:
                    dependency_status[name] = False
        
        return dependency_status
    
    def _get_memory_usage(self) -> float:
        """Get current memory usage in MB"""
        try:
            import psutil
            process = psutil.Process(os.getpid())
            return process.memory_info().rss / 1024 / 1024
        except ImportError:
            return None
    
    async def _get_research_status(self, request: web.Request) -> web.Response:
        """Get research service status"""
        return web.json_response({
            'service': 'research-hub',
            'status': self.status.value,
            'version': '1.0.0',
            'capabilities': [
                'query_processing',
                'result_aggregation',
                'research_coordination'
            ],
            'circuit_breaker': self.circuit_breaker['state']
        })
    
    async def _research_query(self, request: web.Request) -> web.Response:
        """Process research query (stateless)"""
        try:
            data = await request.json()
            query = data.get('query', '')
            
            if not query:
                return web.json_response(
                    {'error': 'Query required'},
                    status=400
                )
            
            # Simulate research processing (stateless)
            query_id = f"q_{int(time.time())}_{hash(query) % 10000}"
            
            # In real implementation, this would trigger async research
            result = {
                'query_id': query_id,
                'status': 'processing',
                'estimated_completion': datetime.now(timezone.utc).isoformat(),
                'query': query[:100]  # Truncate for logging
            }
            
            logger.info(f"Research query started: {query_id}")
            
            return web.json_response(result, status=202)  # Accepted
            
        except Exception as e:
            logger.error(f"Research query failed: {str(e)}")
            return web.json_response({'error': str(e)}, status=500)
    
    async def _get_research_results(self, request: web.Request) -> web.Response:
        """Get research results by query ID"""
        query_id = request.match_info['query_id']
        
        # Mock research results (in real implementation, retrieve from data store)
        results = {
            'query_id': query_id,
            'status': 'completed',
            'results': [
                {
                    'source': 'academic_paper',
                    'title': f'Research findings for query {query_id}',
                    'relevance_score': 0.95,
                    'summary': 'Mock research result summary'
                }
            ],
            'metadata': {
                'total_sources': 1,
                'processing_time_ms': 150,
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
        }
        
        return web.json_response(results)
    
    async def _service_info(self, request: web.Request) -> web.Response:
        """Service information endpoint"""
        return web.json_response({
            'service': 'research-hub',
            'version': '1.0.0',
            'port': self.port,
            'uptime_seconds': time.time() - self.start_time,
            'status': self.status.value,
            'patterns': [
                'Google SRE Golden Signals',
                'AWS Well-Architected',
                'Salesforce Circuit Breaker',
                'Microsoft Azure DevOps Quality Gates',
                'Keizu LTD Auto-scaling'
            ]
        })
    
    async def _reset_circuit_breaker(self, request: web.Request) -> web.Response:
        """Admin endpoint to reset circuit breaker"""
        self.circuit_breaker = {
            'failure_count': 0,
            'last_failure': None,
            'state': 'closed'
        }
        
        logger.info("Circuit breaker manually reset")
        
        return web.json_response({
            'message': 'Circuit breaker reset successfully',
            'state': 'closed'
        })
    
    def _setup_graceful_shutdown(self):
        """Setup graceful shutdown handlers"""
        def signal_handler(signum, frame):
            logger.info(f"Received signal {signum}, shutting down gracefully...")
            asyncio.create_task(self.shutdown())
        
        signal.signal(signal.SIGTERM, signal_handler)
        signal.signal(signal.SIGINT, signal_handler)
    
    async def start(self):
        """Start the service"""
        try:
            # Initialize HTTP client session
            self.session = ClientSession()
            
            # Update status to healthy
            self.status = ServiceStatus.HEALTHY
            
            logger.info(f"Research Hub starting on port {self.port}")
            
            # Start web server
            runner = web.AppRunner(self.app)
            await runner.setup()
            
            site = web.TCPSite(runner, 'localhost', self.port)
            await site.start()
            
            logger.info(f"Research Hub service started on http://localhost:{self.port}")
            logger.info("Health check: http://localhost:9014/health")
            logger.info("Metrics: http://localhost:9014/metrics")
            
            # Keep service running
            while True:
                await asyncio.sleep(1)
                
        except Exception as e:
            logger.error(f"Failed to start service: {str(e)}")
            await self.shutdown()
            sys.exit(1)
    
    async def shutdown(self):
        """Graceful shutdown"""
        logger.info("Shutting down Research Hub service...")
        
        self.status = ServiceStatus.UNHEALTHY
        
        if self.session:
            await self.session.close()
        
        logger.info("Research Hub service stopped")
        sys.exit(0)

async def main():
    """Main entry point"""
    service = ResearchHubService(port=9014)
    await service.start()

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Service interrupted by user")
    except Exception as e:
        logger.error(f"Service failed: {str(e)}")
        sys.exit(1)