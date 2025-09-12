"""
Service Mesh Implementation
Based on Google's Istio and AWS App Mesh patterns
"""

import asyncio
import logging
import time
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass
from enum import Enum
import httpx
import json
from urllib.parse import urljoin

logger = logging.getLogger(__name__)


class ServiceStatus(Enum):
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    STARTING = "starting"
    STOPPING = "stopping"


@dataclass
class ServiceEndpoint:
    """Service endpoint configuration"""
    name: str
    url: str
    port: int
    health_check_path: str = "/health"
    timeout: float = 30.0
    retry_attempts: int = 3
    circuit_breaker_threshold: int = 5


@dataclass
class ServiceMetrics:
    """Service performance metrics"""
    requests_total: int = 0
    requests_successful: int = 0
    requests_failed: int = 0
    average_response_time: float = 0.0
    last_health_check: float = 0.0
    status: ServiceStatus = ServiceStatus.STARTING


class CircuitBreaker:
    """Circuit breaker pattern for service resilience"""
    
    def __init__(self, failure_threshold: int = 5, timeout: float = 60.0):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.failure_count = 0
        self.last_failure_time = 0
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
    
    def can_execute(self) -> bool:
        """Check if request can be executed"""
        if self.state == "CLOSED":
            return True
        elif self.state == "OPEN":
            if time.time() - self.last_failure_time > self.timeout:
                self.state = "HALF_OPEN"
                return True
            return False
        else:  # HALF_OPEN
            return True
    
    def record_success(self):
        """Record successful request"""
        self.failure_count = 0
        self.state = "CLOSED"
    
    def record_failure(self):
        """Record failed request"""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"


class LoadBalancer:
    """Load balancer for service distribution"""
    
    def __init__(self, strategy: str = "round_robin"):
        self.strategy = strategy
        self.current_index = 0
    
    def select_endpoint(self, endpoints: List[ServiceEndpoint]) -> Optional[ServiceEndpoint]:
        """Select endpoint based on strategy"""
        if not endpoints:
            return None
        
        if self.strategy == "round_robin":
            endpoint = endpoints[self.current_index % len(endpoints)]
            self.current_index += 1
            return endpoint
        elif self.strategy == "random":
            import random
            return random.choice(endpoints)
        else:
            return endpoints[0]


class ServiceDiscovery:
    """Service discovery and registration"""
    
    def __init__(self):
        self.services: Dict[str, List[ServiceEndpoint]] = {}
        self.metrics: Dict[str, ServiceMetrics] = {}
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
    
    def register_service(self, service_name: str, endpoint: ServiceEndpoint):
        """Register a service endpoint"""
        if service_name not in self.services:
            self.services[service_name] = []
            self.metrics[service_name] = ServiceMetrics()
            self.circuit_breakers[service_name] = CircuitBreaker()
        
        self.services[service_name].append(endpoint)
        logger.info(f"Registered service {service_name} at {endpoint.url}")
    
    def discover_services(self, service_name: str) -> List[ServiceEndpoint]:
        """Discover available service endpoints"""
        return self.services.get(service_name, [])
    
    def get_healthy_services(self, service_name: str) -> List[ServiceEndpoint]:
        """Get healthy service endpoints"""
        endpoints = self.discover_services(service_name)
        healthy_endpoints = []
        
        for endpoint in endpoints:
            if self.is_service_healthy(endpoint):
                healthy_endpoints.append(endpoint)
        
        return healthy_endpoints
    
    def is_service_healthy(self, endpoint: ServiceEndpoint) -> bool:
        """Check if service is healthy"""
        metrics = self.metrics.get(endpoint.name)
        if not metrics:
            return False
        
        # Check if last health check was recent
        if time.time() - metrics.last_health_check > 60:  # 1 minute timeout
            return False
        
        return metrics.status == ServiceStatus.HEALTHY


class ServiceMesh:
    """Main service mesh implementation"""
    
    def __init__(self):
        self.discovery = ServiceDiscovery()
        self.load_balancer = LoadBalancer()
        self.http_client = httpx.AsyncClient(timeout=30.0)
        self.health_check_interval = 30  # seconds
        self._health_check_task = None
    
    async def start(self):
        """Start the service mesh"""
        logger.info("Starting service mesh...")
        self._health_check_task = asyncio.create_task(self._health_check_loop())
        logger.info("Service mesh started")
    
    async def stop(self):
        """Stop the service mesh"""
        logger.info("Stopping service mesh...")
        if self._health_check_task:
            self._health_check_task.cancel()
        await self.http_client.aclose()
        logger.info("Service mesh stopped")
    
    async def register_service(self, service_name: str, endpoint: ServiceEndpoint):
        """Register a service with the mesh"""
        self.discovery.register_service(service_name, endpoint)
    
    async def call_service(self, service_name: str, path: str, 
                          method: str = "GET", data: Dict[str, Any] = None,
                          headers: Dict[str, str] = None) -> Dict[str, Any]:
        """Call a service through the mesh"""
        # Get healthy endpoints
        healthy_endpoints = self.discovery.get_healthy_services(service_name)
        
        if not healthy_endpoints:
            raise Exception(f"No healthy endpoints available for service {service_name}")
        
        # Select endpoint using load balancer
        endpoint = self.load_balancer.select_endpoint(healthy_endpoints)
        
        if not endpoint:
            raise Exception(f"No endpoints available for service {service_name}")
        
        # Check circuit breaker
        circuit_breaker = self.discovery.circuit_breakers[service_name]
        if not circuit_breaker.can_execute():
            raise Exception(f"Circuit breaker open for service {service_name}")
        
        # Make request
        url = urljoin(endpoint.url, path)
        start_time = time.time()
        
        try:
            response = await self.http_client.request(
                method=method,
                url=url,
                json=data,
                headers=headers or {}
            )
            
            # Record success
            circuit_breaker.record_success()
            self._record_metrics(service_name, True, time.time() - start_time)
            
            return {
                "status_code": response.status_code,
                "data": response.json() if response.headers.get("content-type", "").startswith("application/json") else response.text,
                "headers": dict(response.headers)
            }
            
        except Exception as e:
            # Record failure
            circuit_breaker.record_failure()
            self._record_metrics(service_name, False, time.time() - start_time)
            logger.error(f"Service call failed: {e}")
            raise
    
    def _record_metrics(self, service_name: str, success: bool, response_time: float):
        """Record service metrics"""
        metrics = self.discovery.metrics[service_name]
        metrics.requests_total += 1
        
        if success:
            metrics.requests_successful += 1
        else:
            metrics.requests_failed += 1
        
        # Update average response time
        if metrics.requests_total > 0:
            metrics.average_response_time = (
                (metrics.average_response_time * (metrics.requests_total - 1) + response_time) 
                / metrics.requests_total
            )
    
    async def _health_check_loop(self):
        """Continuous health check loop"""
        while True:
            try:
                await self._perform_health_checks()
                await asyncio.sleep(self.health_check_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Health check error: {e}")
                await asyncio.sleep(5)
    
    async def _perform_health_checks(self):
        """Perform health checks on all services"""
        for service_name, endpoints in self.discovery.services.items():
            for endpoint in endpoints:
                try:
                    url = urljoin(endpoint.url, endpoint.health_check_path)
                    response = await self.http_client.get(url, timeout=5.0)
                    
                    metrics = self.discovery.metrics[service_name]
                    metrics.last_health_check = time.time()
                    
                    if response.status_code == 200:
                        metrics.status = ServiceStatus.HEALTHY
                    else:
                        metrics.status = ServiceStatus.UNHEALTHY
                        
                except Exception as e:
                    logger.warning(f"Health check failed for {endpoint.name}: {e}")
                    metrics = self.discovery.metrics[service_name]
                    metrics.status = ServiceStatus.UNHEALTHY
                    metrics.last_health_check = time.time()
    
    def get_service_metrics(self, service_name: str) -> Optional[ServiceMetrics]:
        """Get metrics for a service"""
        return self.discovery.metrics.get(service_name)
    
    def get_all_metrics(self) -> Dict[str, ServiceMetrics]:
        """Get metrics for all services"""
        return self.discovery.metrics.copy()


# Global service mesh instance
service_mesh = ServiceMesh()


async def get_service_mesh() -> ServiceMesh:
    """Get the global service mesh instance"""
    return service_mesh
