"""
Service Discovery and Registry for Autonomous Agents

This module provides service discovery capabilities for the autonomous agent system,
allowing agents to find and communicate with each other dynamically.
"""

import asyncio
import json
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import aioredis
from consul import Consul
import etcd3
from abc import ABC, abstractmethod


logger = logging.getLogger(__name__)


class ServiceRegistry(ABC):
    """Abstract base class for service registry implementations"""
    
    @abstractmethod
    async def register(self, service_id: str, service_info: Dict[str, Any], ttl: int = 60):
        """Register a service"""
        pass
    
    @abstractmethod
    async def deregister(self, service_id: str):
        """Deregister a service"""
        pass
    
    @abstractmethod
    async def discover(self, service_type: str) -> List[Dict[str, Any]]:
        """Discover services of a given type"""
        pass
    
    @abstractmethod
    async def health_check(self, service_id: str) -> bool:
        """Check health of a service"""
        pass


class RedisServiceRegistry(ServiceRegistry):
    """Redis-based service registry"""
    
    def __init__(self, redis_url: str = "redis://localhost"):
        self.redis_url = redis_url
        self.redis = None
        self.health_check_interval = 30
    
    async def initialize(self):
        """Initialize Redis connection"""
        self.redis = await aioredis.create_redis_pool(
            self.redis_url,
            encoding='utf-8'
        )
    
    async def close(self):
        """Close Redis connection"""
        if self.redis:
            self.redis.close()
            await self.redis.wait_closed()
    
    async def register(self, service_id: str, service_info: Dict[str, Any], ttl: int = 60):
        """Register a service in Redis"""
        # Add registration timestamp
        service_info["registered_at"] = datetime.now().isoformat()
        service_info["service_id"] = service_id
        
        # Store service info
        await self.redis.setex(
            f"service:{service_id}",
            ttl,
            json.dumps(service_info)
        )
        
        # Add to service type set
        service_type = service_info.get("type", "unknown")
        await self.redis.sadd(f"services:{service_type}", service_id)
        
        logger.info(f"Registered service {service_id} of type {service_type}")
    
    async def deregister(self, service_id: str):
        """Deregister a service from Redis"""
        # Get service info to find type
        service_data = await self.redis.get(f"service:{service_id}")
        if service_data:
            service_info = json.loads(service_data)
            service_type = service_info.get("type", "unknown")
            
            # Remove from type set
            await self.redis.srem(f"services:{service_type}", service_id)
        
        # Remove service info
        await self.redis.delete(f"service:{service_id}")
        
        logger.info(f"Deregistered service {service_id}")
    
    async def discover(self, service_type: str) -> List[Dict[str, Any]]:
        """Discover services of a given type"""
        services = []
        
        # Get all service IDs of this type
        service_ids = await self.redis.smembers(f"services:{service_type}")
        
        for service_id in service_ids:
            service_data = await self.redis.get(f"service:{service_id}")
            if service_data:
                service_info = json.loads(service_data)
                services.append(service_info)
            else:
                # Clean up stale entry
                await self.redis.srem(f"services:{service_type}", service_id)
        
        return services
    
    async def health_check(self, service_id: str) -> bool:
        """Check if service is healthy"""
        health_data = await self.redis.get(f"health:{service_id}")
        if not health_data:
            return False
        
        health_info = json.loads(health_data)
        
        # Check if health data is recent
        last_update = datetime.fromisoformat(health_info["timestamp"])
        if datetime.now() - last_update > timedelta(minutes=2):
            return False
        
        return health_info.get("status") == "healthy"
    
    async def update_health(self, service_id: str, health_info: Dict[str, Any]):
        """Update service health information"""
        health_info["timestamp"] = datetime.now().isoformat()
        
        await self.redis.setex(
            f"health:{service_id}",
            120,  # 2 minute TTL
            json.dumps(health_info)
        )


class ConsulServiceRegistry(ServiceRegistry):
    """Consul-based service registry"""
    
    def __init__(self, consul_host: str = "localhost", consul_port: int = 8500):
        self.consul = Consul(host=consul_host, port=consul_port)
    
    async def register(self, service_id: str, service_info: Dict[str, Any], ttl: int = 60):
        """Register a service in Consul"""
        service_type = service_info.get("type", "unknown")
        
        # Register service
        self.consul.agent.service.register(
            name=service_type,
            service_id=service_id,
            address=service_info.get("host", "localhost"),
            port=service_info.get("port", 8000),
            tags=service_info.get("tags", []),
            check={
                "http": f"http://{service_info.get('host', 'localhost')}:{service_info.get('port', 8000)}/health",
                "interval": f"{ttl}s",
                "timeout": "10s"
            }
        )
        
        # Store additional metadata
        self.consul.kv.put(
            f"services/{service_id}/metadata",
            json.dumps(service_info)
        )
        
        logger.info(f"Registered service {service_id} in Consul")
    
    async def deregister(self, service_id: str):
        """Deregister a service from Consul"""
        self.consul.agent.service.deregister(service_id)
        self.consul.kv.delete(f"services/{service_id}/metadata")
        
        logger.info(f"Deregistered service {service_id} from Consul")
    
    async def discover(self, service_type: str) -> List[Dict[str, Any]]:
        """Discover services of a given type"""
        services = []
        
        # Query Consul for services
        _, consul_services = self.consul.health.service(service_type, passing=True)
        
        for service in consul_services:
            service_id = service["Service"]["ID"]
            
            # Get metadata
            _, metadata = self.consul.kv.get(f"services/{service_id}/metadata")
            if metadata and metadata["Value"]:
                service_info = json.loads(metadata["Value"])
            else:
                service_info = {
                    "service_id": service_id,
                    "type": service_type,
                    "host": service["Service"]["Address"],
                    "port": service["Service"]["Port"]
                }
            
            services.append(service_info)
        
        return services
    
    async def health_check(self, service_id: str) -> bool:
        """Check if service is healthy in Consul"""
        checks = self.consul.agent.checks()
        service_check = checks.get(f"service:{service_id}")
        
        return service_check and service_check["Status"] == "passing"
    
    async def update_health(self, service_id: str, health_info: Dict[str, Any]):
        """Update service health (handled by Consul checks)"""
        pass


class EtcdServiceRegistry(ServiceRegistry):
    """etcd-based service registry"""
    
    def __init__(self, etcd_host: str = "localhost", etcd_port: int = 2379):
        self.etcd = etcd3.client(host=etcd_host, port=etcd_port)
    
    async def register(self, service_id: str, service_info: Dict[str, Any], ttl: int = 60):
        """Register a service in etcd"""
        service_type = service_info.get("type", "unknown")
        service_info["registered_at"] = datetime.now().isoformat()
        
        # Create lease
        lease = self.etcd.lease(ttl)
        
        # Store service info
        self.etcd.put(
            f"/services/{service_type}/{service_id}",
            json.dumps(service_info),
            lease=lease
        )
        
        logger.info(f"Registered service {service_id} in etcd")
    
    async def deregister(self, service_id: str):
        """Deregister a service from etcd"""
        # Find and delete service
        for value, metadata in self.etcd.get_prefix("/services/"):
            if service_id in metadata.key.decode():
                self.etcd.delete(metadata.key)
                break
        
        logger.info(f"Deregistered service {service_id} from etcd")
    
    async def discover(self, service_type: str) -> List[Dict[str, Any]]:
        """Discover services of a given type"""
        services = []
        
        # Get all services of this type
        for value, metadata in self.etcd.get_prefix(f"/services/{service_type}/"):
            if value:
                service_info = json.loads(value.decode())
                services.append(service_info)
        
        return services
    
    async def health_check(self, service_id: str) -> bool:
        """Check if service exists (lease not expired)"""
        for value, metadata in self.etcd.get_prefix("/services/"):
            if service_id in metadata.key.decode():
                return True
        return False
    
    async def update_health(self, service_id: str, health_info: Dict[str, Any]):
        """Update service health in etcd"""
        health_info["timestamp"] = datetime.now().isoformat()
        
        # Store with short TTL
        lease = self.etcd.lease(120)
        self.etcd.put(
            f"/health/{service_id}",
            json.dumps(health_info),
            lease=lease
        )


class ServiceDiscovery:
    """Service discovery client for agents"""
    
    def __init__(self, registry: ServiceRegistry):
        self.registry = registry
        self.cache = {}
        self.cache_ttl = 30  # seconds
        self.last_cache_update = {}
    
    async def find_service(self, service_type: str, strategy: str = "random") -> Optional[Dict[str, Any]]:
        """Find a single service of given type"""
        services = await self.get_services(service_type)
        
        if not services:
            return None
        
        if strategy == "random":
            import random
            return random.choice(services)
        elif strategy == "round_robin":
            # Simple round-robin (would need state management for true RR)
            return services[0]
        elif strategy == "least_loaded":
            # Find least loaded service based on health info
            return await self._find_least_loaded(services)
        else:
            return services[0]
    
    async def get_services(self, service_type: str) -> List[Dict[str, Any]]:
        """Get all services of given type"""
        # Check cache
        now = datetime.now()
        if service_type in self.cache:
            last_update = self.last_cache_update.get(service_type)
            if last_update and (now - last_update).seconds < self.cache_ttl:
                return self.cache[service_type]
        
        # Discover services
        services = await self.registry.discover(service_type)
        
        # Filter healthy services
        healthy_services = []
        for service in services:
            service_id = service.get("service_id", service.get("id"))
            if await self.registry.health_check(service_id):
                healthy_services.append(service)
        
        # Update cache
        self.cache[service_type] = healthy_services
        self.last_cache_update[service_type] = now
        
        return healthy_services
    
    async def _find_least_loaded(self, services: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Find the least loaded service based on health metrics"""
        least_loaded = None
        min_load = float('inf')
        
        for service in services:
            service_id = service.get("service_id", service.get("id"))
            
            # Get health info from registry
            if hasattr(self.registry, 'redis'):
                health_data = await self.registry.redis.get(f"health:{service_id}")
                if health_data:
                    health_info = json.loads(health_data)
                    current_tasks = health_info.get("current_tasks", 0)
                    
                    if current_tasks < min_load:
                        min_load = current_tasks
                        least_loaded = service
        
        return least_loaded or services[0]
    
    async def call_service(self, service_type: str, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Call a service endpoint"""
        service = await self.find_service(service_type)
        
        if not service:
            raise Exception(f"No available service of type {service_type}")
        
        # Make HTTP request to service
        import aiohttp
        
        url = f"http://{service['host']}:{service['port']}{endpoint}"
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=data) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    raise Exception(f"Service call failed: {response.status}")


class ServiceMesh:
    """Service mesh for inter-agent communication"""
    
    def __init__(self, registry: ServiceRegistry):
        self.registry = registry
        self.discovery = ServiceDiscovery(registry)
        self.circuit_breakers = {}
        self.retry_policies = {}
    
    async def configure_circuit_breaker(self, service_type: str, 
                                      failure_threshold: int = 5,
                                      recovery_timeout: int = 60):
        """Configure circuit breaker for a service type"""
        self.circuit_breakers[service_type] = {
            "failures": 0,
            "threshold": failure_threshold,
            "is_open": False,
            "opened_at": None,
            "recovery_timeout": recovery_timeout
        }
    
    async def configure_retry(self, service_type: str,
                            max_retries: int = 3,
                            backoff_factor: float = 2.0):
        """Configure retry policy for a service type"""
        self.retry_policies[service_type] = {
            "max_retries": max_retries,
            "backoff_factor": backoff_factor
        }
    
    async def call_with_resilience(self, service_type: str, 
                                 endpoint: str, 
                                 data: Dict[str, Any]) -> Dict[str, Any]:
        """Call service with circuit breaker and retry logic"""
        
        # Check circuit breaker
        breaker = self.circuit_breakers.get(service_type, {})
        if breaker.get("is_open"):
            # Check if recovery timeout has passed
            if breaker["opened_at"]:
                elapsed = (datetime.now() - breaker["opened_at"]).seconds
                if elapsed < breaker["recovery_timeout"]:
                    raise Exception(f"Circuit breaker open for {service_type}")
                else:
                    # Reset circuit breaker
                    breaker["is_open"] = False
                    breaker["failures"] = 0
        
        # Get retry policy
        retry_policy = self.retry_policies.get(service_type, {
            "max_retries": 3,
            "backoff_factor": 2.0
        })
        
        # Attempt call with retries
        last_error = None
        for attempt in range(retry_policy["max_retries"]):
            try:
                result = await self.discovery.call_service(service_type, endpoint, data)
                
                # Reset failure count on success
                if service_type in self.circuit_breakers:
                    self.circuit_breakers[service_type]["failures"] = 0
                
                return result
                
            except Exception as e:
                last_error = e
                
                # Update circuit breaker
                if service_type in self.circuit_breakers:
                    breaker = self.circuit_breakers[service_type]
                    breaker["failures"] += 1
                    
                    if breaker["failures"] >= breaker["threshold"]:
                        breaker["is_open"] = True
                        breaker["opened_at"] = datetime.now()
                        logger.error(f"Circuit breaker opened for {service_type}")
                        raise
                
                # Exponential backoff
                if attempt < retry_policy["max_retries"] - 1:
                    wait_time = retry_policy["backoff_factor"] ** attempt
                    await asyncio.sleep(wait_time)
        
        raise last_error


# Example usage
async def example_usage():
    """Example of using service discovery"""
    
    # Initialize Redis registry
    registry = RedisServiceRegistry()
    await registry.initialize()
    
    # Register a service
    await registry.register(
        "agent-research-001",
        {
            "type": "research",
            "host": "localhost",
            "port": 8001,
            "capabilities": ["web_search", "summarization"]
        }
    )
    
    # Create discovery client
    discovery = ServiceDiscovery(registry)
    
    # Find a research agent
    research_agent = await discovery.find_service("research")
    print(f"Found research agent: {research_agent}")
    
    # Create service mesh
    mesh = ServiceMesh(registry)
    await mesh.configure_circuit_breaker("research", failure_threshold=3)
    await mesh.configure_retry("research", max_retries=3)
    
    # Call service with resilience
    try:
        result = await mesh.call_with_resilience(
            "research",
            "/task",
            {"task_id": "123", "description": "Research AI trends"}
        )
        print(f"Service call result: {result}")
    except Exception as e:
        print(f"Service call failed: {e}")
    
    # Cleanup
    await registry.close()


if __name__ == "__main__":
    asyncio.run(example_usage())