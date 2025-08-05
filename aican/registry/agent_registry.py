"""
Agent Registry and Discovery System

This module provides centralized agent registration, discovery, and lifecycle management
for the AiCan 2.0 multi-agent system.
"""

import asyncio
import json
import redis
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Set, Callable
from enum import Enum
import uuid
from pathlib import Path

from aican.utils.logger import get_logger


class AgentState(Enum):
    """Agent lifecycle states"""
    REGISTERING = "registering"
    ACTIVE = "active"
    BUSY = "busy"
    IDLE = "idle"
    MAINTENANCE = "maintenance"
    ERROR = "error"
    OFFLINE = "offline"
    DEREGISTERING = "deregistering"


class ServiceDiscoveryMode(Enum):
    """Service discovery modes"""
    STATIC = "static"      # Static configuration
    DYNAMIC = "dynamic"    # Dynamic registration
    HYBRID = "hybrid"      # Both static and dynamic


class AgentCapability:
    """Agent capability descriptor"""
    
    def __init__(
        self,
        name: str,
        version: str,
        description: str,
        parameters: Dict[str, Any] = None,
        requirements: Dict[str, Any] = None
    ):
        self.name = name
        self.version = version
        self.description = description
        self.parameters = parameters or {}
        self.requirements = requirements or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert capability to dictionary"""
        return {
            "name": self.name,
            "version": self.version,
            "description": self.description,
            "parameters": self.parameters,
            "requirements": self.requirements
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AgentCapability':
        """Create capability from dictionary"""
        return cls(
            name=data["name"],
            version=data["version"],
            description=data["description"],
            parameters=data.get("parameters", {}),
            requirements=data.get("requirements", {})
        )


class AgentRegistration:
    """Agent registration record"""
    
    def __init__(
        self,
        agent_id: str,
        agent_type: str,
        name: str,
        description: str,
        capabilities: List[AgentCapability],
        endpoint: str,
        metadata: Dict[str, Any] = None
    ):
        self.agent_id = agent_id
        self.agent_type = agent_type
        self.name = name
        self.description = description
        self.capabilities = capabilities
        self.endpoint = endpoint
        self.metadata = metadata or {}
        
        # Runtime information
        self.state = AgentState.REGISTERING
        self.registered_at = datetime.utcnow()
        self.last_heartbeat = datetime.utcnow()
        self.heartbeat_interval = 30
        self.health_status = "unknown"
        self.performance_metrics = {}
        self.tags = set()
        
    def to_dict(self) -> Dict[str, Any]:
        """Convert registration to dictionary"""
        return {
            "agent_id": self.agent_id,
            "agent_type": self.agent_type,
            "name": self.name,
            "description": self.description,
            "capabilities": [cap.to_dict() for cap in self.capabilities],
            "endpoint": self.endpoint,
            "metadata": self.metadata,
            "state": self.state.value,
            "registered_at": self.registered_at.isoformat(),
            "last_heartbeat": self.last_heartbeat.isoformat(),
            "heartbeat_interval": self.heartbeat_interval,
            "health_status": self.health_status,
            "performance_metrics": self.performance_metrics,
            "tags": list(self.tags)
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AgentRegistration':
        """Create registration from dictionary"""
        capabilities = [
            AgentCapability.from_dict(cap_data)
            for cap_data in data["capabilities"]
        ]
        
        registration = cls(
            agent_id=data["agent_id"],
            agent_type=data["agent_type"],
            name=data["name"],
            description=data["description"],
            capabilities=capabilities,
            endpoint=data["endpoint"],
            metadata=data.get("metadata", {})
        )
        
        # Restore runtime information
        registration.state = AgentState(data.get("state", AgentState.REGISTERING.value))
        registration.registered_at = datetime.fromisoformat(data["registered_at"])
        registration.last_heartbeat = datetime.fromisoformat(data["last_heartbeat"])
        registration.heartbeat_interval = data.get("heartbeat_interval", 30)
        registration.health_status = data.get("health_status", "unknown")
        registration.performance_metrics = data.get("performance_metrics", {})
        registration.tags = set(data.get("tags", []))
        
        return registration
    
    def is_healthy(self, timeout: int = 90) -> bool:
        """Check if agent is healthy based on heartbeat"""
        return (datetime.utcnow() - self.last_heartbeat).total_seconds() < timeout
    
    def has_capability(self, capability_name: str, version: str = None) -> bool:
        """Check if agent has a specific capability"""
        for cap in self.capabilities:
            if cap.name == capability_name:
                if version is None or cap.version == version:
                    return True
        return False
    
    def matches_tags(self, tags: Set[str]) -> bool:
        """Check if agent matches all specified tags"""
        return tags.issubset(self.tags)


class AgentRegistry:
    """Centralized agent registry and discovery system"""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize agent registry"""
        self.config = config
        self.logger = get_logger("AgentRegistry")
        
        # Redis connection for persistence
        redis_config = config.get("redis", {})
        self.redis_client = redis.Redis(
            host=redis_config.get("host", "localhost"),
            port=redis_config.get("port", 6379),
            db=redis_config.get("db", 1),
            decode_responses=True
        )
        
        # Registry storage
        self.registrations: Dict[str, AgentRegistration] = {}
        self.type_index: Dict[str, Set[str]] = {}
        self.capability_index: Dict[str, Set[str]] = {}
        self.tag_index: Dict[str, Set[str]] = {}
        
        # Discovery configuration
        self.discovery_mode = ServiceDiscoveryMode(
            config.get("discovery_mode", ServiceDiscoveryMode.DYNAMIC.value)
        )
        self.heartbeat_timeout = config.get("heartbeat_timeout", 90)
        self.cleanup_interval = config.get("cleanup_interval", 60)
        
        # Event callbacks
        self.event_callbacks: Dict[str, List[Callable]] = {
            "agent_registered": [],
            "agent_deregistered": [],
            "agent_state_changed": [],
            "agent_unhealthy": []
        }
        
        # Metrics
        self.metrics = {
            "total_registrations": 0,
            "active_agents": 0,
            "discovery_requests": 0,
            "heartbeats_received": 0,
            "failed_heartbeats": 0
        }
        
        # Background tasks
        self._background_tasks: List[asyncio.Task] = []
        self._running = False
        
        self.logger.info("Agent registry initialized")
    
    async def start(self) -> None:
        """Start the agent registry"""
        self._running = True
        
        # Load existing registrations from persistence
        await self._load_registrations()
        
        # Start background tasks
        self._background_tasks = [
            asyncio.create_task(self._monitor_agent_health()),
            asyncio.create_task(self._cleanup_stale_agents()),
            asyncio.create_task(self._persist_registrations()),
            asyncio.create_task(self._update_metrics())
        ]
        
        self.logger.info("Agent registry started")
    
    async def stop(self) -> None:
        """Stop the agent registry"""
        self._running = False
        
        # Save current state
        await self._save_registrations()
        
        # Cancel background tasks
        for task in self._background_tasks:
            task.cancel()
        
        # Wait for tasks to complete
        await asyncio.gather(*self._background_tasks, return_exceptions=True)
        
        self.logger.info("Agent registry stopped")
    
    async def register_agent(
        self,
        agent_id: str,
        agent_type: str,
        name: str,
        description: str,
        capabilities: List[Dict[str, Any]],
        endpoint: str,
        metadata: Dict[str, Any] = None,
        tags: List[str] = None
    ) -> bool:
        """Register a new agent"""
        try:
            # Convert capabilities
            agent_capabilities = [
                AgentCapability.from_dict(cap_data)
                for cap_data in capabilities
            ]
            
            # Create registration
            registration = AgentRegistration(
                agent_id=agent_id,
                agent_type=agent_type,
                name=name,
                description=description,
                capabilities=agent_capabilities,
                endpoint=endpoint,
                metadata=metadata or {}
            )
            
            # Add tags
            if tags:
                registration.tags.update(tags)
            
            # Store registration
            self.registrations[agent_id] = registration
            
            # Update indices
            self._update_indices(registration)
            
            # Update state
            registration.state = AgentState.ACTIVE
            
            # Trigger event callbacks
            await self._trigger_event("agent_registered", registration)
            
            # Update metrics
            self.metrics["total_registrations"] += 1
            self.metrics["active_agents"] = len([
                reg for reg in self.registrations.values()
                if reg.state == AgentState.ACTIVE
            ])
            
            self.logger.info(f"Registered agent: {agent_id} ({agent_type})")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to register agent {agent_id}: {e}")
            return False
    
    async def deregister_agent(self, agent_id: str) -> bool:
        """Deregister an agent"""
        try:
            if agent_id not in self.registrations:
                return False
            
            registration = self.registrations[agent_id]
            registration.state = AgentState.DEREGISTERING
            
            # Remove from indices
            self._remove_from_indices(registration)
            
            # Remove from registry
            del self.registrations[agent_id]
            
            # Trigger event callbacks
            await self._trigger_event("agent_deregistered", registration)
            
            # Update metrics
            self.metrics["active_agents"] = len([
                reg for reg in self.registrations.values()
                if reg.state == AgentState.ACTIVE
            ])
            
            self.logger.info(f"Deregistered agent: {agent_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to deregister agent {agent_id}: {e}")
            return False
    
    async def update_agent_heartbeat(
        self,
        agent_id: str,
        health_status: str = "healthy",
        performance_metrics: Dict[str, Any] = None,
        state: AgentState = None
    ) -> bool:
        """Update agent heartbeat and status"""
        try:
            if agent_id not in self.registrations:
                return False
            
            registration = self.registrations[agent_id]
            old_state = registration.state
            
            # Update heartbeat
            registration.last_heartbeat = datetime.utcnow()
            registration.health_status = health_status
            
            if performance_metrics:
                registration.performance_metrics.update(performance_metrics)
            
            if state and state != old_state:
                registration.state = state
                await self._trigger_event("agent_state_changed", registration)
            
            self.metrics["heartbeats_received"] += 1
            
            self.logger.debug(f"Updated heartbeat for agent: {agent_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to update heartbeat for {agent_id}: {e}")
            self.metrics["failed_heartbeats"] += 1
            return False
    
    def discover_agents(
        self,
        agent_type: str = None,
        capabilities: List[str] = None,
        tags: List[str] = None,
        health_status: str = None,
        include_inactive: bool = False
    ) -> List[AgentRegistration]:
        """Discover agents based on criteria"""
        try:
            self.metrics["discovery_requests"] += 1
            
            candidates = list(self.registrations.values())
            
            # Filter by state
            if not include_inactive:
                candidates = [
                    reg for reg in candidates
                    if reg.state in [AgentState.ACTIVE, AgentState.IDLE, AgentState.BUSY]
                ]
            
            # Filter by type
            if agent_type:
                candidates = [
                    reg for reg in candidates
                    if reg.agent_type == agent_type
                ]
            
            # Filter by capabilities
            if capabilities:
                candidates = [
                    reg for reg in candidates
                    if all(reg.has_capability(cap) for cap in capabilities)
                ]
            
            # Filter by tags
            if tags:
                tag_set = set(tags)
                candidates = [
                    reg for reg in candidates
                    if reg.matches_tags(tag_set)
                ]
            
            # Filter by health status
            if health_status:
                candidates = [
                    reg for reg in candidates
                    if reg.health_status == health_status
                ]
            
            # Filter by health timeout
            candidates = [
                reg for reg in candidates
                if reg.is_healthy(self.heartbeat_timeout)
            ]
            
            self.logger.debug(f"Discovery found {len(candidates)} agents")
            return candidates
            
        except Exception as e:
            self.logger.error(f"Failed to discover agents: {e}")
            return []
    
    def get_agent(self, agent_id: str) -> Optional[AgentRegistration]:
        """Get specific agent registration"""
        return self.registrations.get(agent_id)
    
    def get_agents_by_type(self, agent_type: str) -> List[AgentRegistration]:
        """Get all agents of specific type"""
        agent_ids = self.type_index.get(agent_type, set())
        return [self.registrations[aid] for aid in agent_ids if aid in self.registrations]
    
    def get_agents_by_capability(self, capability: str) -> List[AgentRegistration]:
        """Get all agents with specific capability"""
        agent_ids = self.capability_index.get(capability, set())
        return [self.registrations[aid] for aid in agent_ids if aid in self.registrations]
    
    def get_agents_by_tag(self, tag: str) -> List[AgentRegistration]:
        """Get all agents with specific tag"""
        agent_ids = self.tag_index.get(tag, set())
        return [self.registrations[aid] for aid in agent_ids if aid in self.registrations]
    
    def _update_indices(self, registration: AgentRegistration) -> None:
        """Update search indices"""
        agent_id = registration.agent_id
        
        # Type index
        if registration.agent_type not in self.type_index:
            self.type_index[registration.agent_type] = set()
        self.type_index[registration.agent_type].add(agent_id)
        
        # Capability index
        for capability in registration.capabilities:
            if capability.name not in self.capability_index:
                self.capability_index[capability.name] = set()
            self.capability_index[capability.name].add(agent_id)
        
        # Tag index
        for tag in registration.tags:
            if tag not in self.tag_index:
                self.tag_index[tag] = set()
            self.tag_index[tag].add(agent_id)
    
    def _remove_from_indices(self, registration: AgentRegistration) -> None:
        """Remove from search indices"""
        agent_id = registration.agent_id
        
        # Type index
        if registration.agent_type in self.type_index:
            self.type_index[registration.agent_type].discard(agent_id)
            if not self.type_index[registration.agent_type]:
                del self.type_index[registration.agent_type]
        
        # Capability index
        for capability in registration.capabilities:
            if capability.name in self.capability_index:
                self.capability_index[capability.name].discard(agent_id)
                if not self.capability_index[capability.name]:
                    del self.capability_index[capability.name]
        
        # Tag index
        for tag in registration.tags:
            if tag in self.tag_index:
                self.tag_index[tag].discard(agent_id)
                if not self.tag_index[tag]:
                    del self.tag_index[tag]
    
    async def _monitor_agent_health(self) -> None:
        """Monitor agent health and trigger events"""
        while self._running:
            try:
                unhealthy_agents = []
                
                for registration in self.registrations.values():
                    if not registration.is_healthy(self.heartbeat_timeout):
                        unhealthy_agents.append(registration)
                        
                        # Update state if needed
                        if registration.state == AgentState.ACTIVE:
                            registration.state = AgentState.ERROR
                            await self._trigger_event("agent_state_changed", registration)
                
                # Trigger unhealthy events
                for registration in unhealthy_agents:
                    await self._trigger_event("agent_unhealthy", registration)
                
                await asyncio.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Error monitoring agent health: {e}")
                await asyncio.sleep(10)
    
    async def _cleanup_stale_agents(self) -> None:
        """Clean up stale agent registrations"""
        while self._running:
            try:
                cutoff_time = datetime.utcnow() - timedelta(seconds=self.heartbeat_timeout * 2)
                stale_agents = []
                
                for agent_id, registration in self.registrations.items():
                    if registration.last_heartbeat < cutoff_time:
                        stale_agents.append(agent_id)
                
                # Remove stale agents
                for agent_id in stale_agents:
                    await self.deregister_agent(agent_id)
                    self.logger.warning(f"Removed stale agent: {agent_id}")
                
                await asyncio.sleep(self.cleanup_interval)
                
            except Exception as e:
                self.logger.error(f"Error cleaning up stale agents: {e}")
                await asyncio.sleep(30)
    
    async def _persist_registrations(self) -> None:
        """Persist registrations to Redis"""
        while self._running:
            try:
                await self._save_registrations()
                await asyncio.sleep(300)  # Save every 5 minutes
                
            except Exception as e:
                self.logger.error(f"Error persisting registrations: {e}")
                await asyncio.sleep(60)
    
    async def _save_registrations(self) -> None:
        """Save registrations to Redis"""
        try:
            registry_data = {
                "registrations": {
                    agent_id: reg.to_dict()
                    for agent_id, reg in self.registrations.items()
                },
                "metrics": self.metrics,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            await asyncio.to_thread(
                self.redis_client.set,
                "agent_registry",
                json.dumps(registry_data)
            )
            
        except Exception as e:
            self.logger.error(f"Failed to save registrations: {e}")
    
    async def _load_registrations(self) -> None:
        """Load registrations from Redis"""
        try:
            data = await asyncio.to_thread(
                self.redis_client.get,
                "agent_registry"
            )
            
            if data:
                registry_data = json.loads(data)
                
                # Restore registrations
                for agent_id, reg_data in registry_data.get("registrations", {}).items():
                    registration = AgentRegistration.from_dict(reg_data)
                    self.registrations[agent_id] = registration
                    self._update_indices(registration)
                
                # Restore metrics
                self.metrics.update(registry_data.get("metrics", {}))
                
                self.logger.info(f"Loaded {len(self.registrations)} agent registrations")
            
        except Exception as e:
            self.logger.warning(f"Failed to load registrations: {e}")
    
    async def _update_metrics(self) -> None:
        """Update registry metrics"""
        while self._running:
            try:
                self.metrics["active_agents"] = len([
                    reg for reg in self.registrations.values()
                    if reg.state == AgentState.ACTIVE and
                    reg.is_healthy(self.heartbeat_timeout)
                ])
                
                await asyncio.sleep(30)  # Update every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Error updating metrics: {e}")
                await asyncio.sleep(10)
    
    def add_event_callback(self, event: str, callback: Callable) -> None:
        """Add event callback"""
        if event in self.event_callbacks:
            self.event_callbacks[event].append(callback)
    
    def remove_event_callback(self, event: str, callback: Callable) -> None:
        """Remove event callback"""
        if event in self.event_callbacks and callback in self.event_callbacks[event]:
            self.event_callbacks[event].remove(callback)
    
    async def _trigger_event(self, event: str, registration: AgentRegistration) -> None:
        """Trigger event callbacks"""
        try:
            for callback in self.event_callbacks.get(event, []):
                await callback(event, registration)
        except Exception as e:
            self.logger.error(f"Error triggering event {event}: {e}")
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get registry metrics"""
        return {
            **self.metrics,
            "total_agents": len(self.registrations),
            "agent_types": len(self.type_index),
            "capabilities": len(self.capability_index),
            "tags": len(self.tag_index)
        }