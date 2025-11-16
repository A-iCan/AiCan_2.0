#!/usr/bin/env python3
"""
Dynamic Agent Registry

Implements runtime agent discovery and capability-based routing following 2025 industry best practices:
- Service Mesh Pattern (Istio, Linkerd)
- Kubernetes Service Discovery
- AWS App Mesh / Cloud Map
- HashiCorp Consul Service Registry

Features:
- Runtime agent discovery
- Capability-based task routing
- Health checking and auto-deregistration
- Version management
- Load balancing (round-robin, least-loaded)
- Plug-and-play agent deployment

Architecture Pattern: Netflix Eureka / Consul Service Discovery
References:
- HashiCorp Consul: https://www.consul.io/docs/discovery
- AWS Cloud Map: https://aws.amazon.com/cloud-map/
- Kubernetes Service Discovery
- Netflix Eureka
"""

import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class LoadBalancingStrategy(str, Enum):
    """Load balancing strategies for agent selection"""
    ROUND_ROBIN = "round_robin"
    LEAST_LOADED = "least_loaded"
    RANDOM = "random"
    PRIORITY = "priority"


@dataclass
class AgentRegistration:
    """Agent registration record"""
    agent_id: str
    agent_name: str
    agent_version: str
    capabilities: List[str]  # e.g., ["deploy", "test", "monitor"]

    # Health tracking
    status: str = "active"  # active, degraded, draining, down
    last_heartbeat: datetime = field(default_factory=datetime.utcnow)
    health_check_url: Optional[str] = None

    # Load tracking
    current_load: int = 0  # Number of active tasks
    max_load: int = 10

    # Metadata
    tags: Dict[str, str] = field(default_factory=dict)
    priority: int = 5  # 1-10, higher = higher priority
    registered_at: datetime = field(default_factory=datetime.utcnow)


class AgentRegistry:
    """
    Dynamic Agent Registry

    Provides runtime agent discovery and capability-based routing.
    Follows Service Mesh / Consul patterns.
    """

    def __init__(
        self,
        heartbeat_timeout_seconds: int = 30,
        health_check_interval_seconds: int = 10
    ):
        self._agents: Dict[str, AgentRegistration] = {}
        self._capability_index: Dict[str, List[str]] = {}  # capability -> [agent_ids]
        self._round_robin_counters: Dict[str, int] = {}  # capability -> counter

        self.heartbeat_timeout_seconds = heartbeat_timeout_seconds
        self.health_check_interval_seconds = health_check_interval_seconds

        logger.info("[Agent Registry] Initialized")

    def register(
        self,
        agent_id: str,
        agent_name: str,
        agent_version: str,
        capabilities: List[str],
        health_check_url: Optional[str] = None,
        max_load: int = 10,
        tags: Optional[Dict[str, str]] = None,
        priority: int = 5
    ) -> None:
        """
        Register an agent with the registry

        Args:
            agent_id: Unique agent identifier
            agent_name: Human-readable name
            agent_version: Agent version (semver)
            capabilities: List of capabilities (e.g., ["deploy", "test"])
            health_check_url: Optional health check endpoint
            max_load: Maximum concurrent tasks
            tags: Optional metadata tags
            priority: Agent priority (1-10, higher = higher priority)
        """
        registration = AgentRegistration(
            agent_id=agent_id,
            agent_name=agent_name,
            agent_version=agent_version,
            capabilities=capabilities,
            health_check_url=health_check_url,
            max_load=max_load,
            tags=tags or {},
            priority=priority
        )

        self._agents[agent_id] = registration

        # Update capability index
        for capability in capabilities:
            if capability not in self._capability_index:
                self._capability_index[capability] = []
            if agent_id not in self._capability_index[capability]:
                self._capability_index[capability].append(agent_id)

        logger.info(
            f"[Agent Registry] Registered: {agent_id} "
            f"(v{agent_version}, capabilities: {capabilities})"
        )

    def deregister(self, agent_id: str) -> None:
        """Deregister an agent"""
        if agent_id not in self._agents:
            logger.warning(f"[Agent Registry] Unknown agent: {agent_id}")
            return

        agent = self._agents[agent_id]

        # Remove from capability index
        for capability in agent.capabilities:
            if capability in self._capability_index:
                self._capability_index[capability] = [
                    aid for aid in self._capability_index[capability]
                    if aid != agent_id
                ]

        del self._agents[agent_id]
        logger.info(f"[Agent Registry] Deregistered: {agent_id}")

    def heartbeat(self, agent_id: str) -> None:
        """Record agent heartbeat"""
        if agent_id not in self._agents:
            logger.warning(f"[Agent Registry] Heartbeat from unknown agent: {agent_id}")
            return

        self._agents[agent_id].last_heartbeat = datetime.utcnow()

        # Reactivate if was down
        if self._agents[agent_id].status == "down":
            self._agents[agent_id].status = "active"
            logger.info(f"[Agent Registry] Agent recovered: {agent_id}")

    def update_load(self, agent_id: str, load_delta: int) -> None:
        """Update agent's current load"""
        if agent_id not in self._agents:
            return

        agent = self._agents[agent_id]
        agent.current_load = max(0, agent.current_load + load_delta)

        # Mark as degraded if overloaded
        if agent.current_load >= agent.max_load:
            agent.status = "degraded"
        elif agent.status == "degraded" and agent.current_load < agent.max_load * 0.8:
            agent.status = "active"

    def find_agent_by_capability(
        self,
        capability: str,
        strategy: LoadBalancingStrategy = LoadBalancingStrategy.ROUND_ROBIN,
        tags: Optional[Dict[str, str]] = None
    ) -> Optional[str]:
        """
        Find an agent with specified capability

        Args:
            capability: Required capability
            strategy: Load balancing strategy
            tags: Optional tag filters

        Returns:
            agent_id or None if no suitable agent found
        """
        if capability not in self._capability_index:
            logger.warning(f"[Agent Registry] No agents with capability: {capability}")
            return None

        candidate_ids = self._capability_index[capability]

        # Filter out unhealthy agents
        candidates = [
            self._agents[aid] for aid in candidate_ids
            if aid in self._agents
            and self._agents[aid].status in ["active", "degraded"]
            and not self._is_expired(self._agents[aid])
        ]

        if not candidates:
            logger.warning(f"[Agent Registry] No healthy agents with capability: {capability}")
            return None

        # Apply tag filters
        if tags:
            candidates = [
                agent for agent in candidates
                if all(agent.tags.get(k) == v for k, v in tags.items())
            ]

        if not candidates:
            logger.warning(f"[Agent Registry] No agents matching tags: {tags}")
            return None

        # Apply load balancing strategy
        if strategy == LoadBalancingStrategy.ROUND_ROBIN:
            if capability not in self._round_robin_counters:
                self._round_robin_counters[capability] = 0
            idx = self._round_robin_counters[capability] % len(candidates)
            self._round_robin_counters[capability] += 1
            return candidates[idx].agent_id

        elif strategy == LoadBalancingStrategy.LEAST_LOADED:
            # Sort by current load (ascending)
            candidates_sorted = sorted(candidates, key=lambda a: a.current_load)
            return candidates_sorted[0].agent_id

        elif strategy == LoadBalancingStrategy.PRIORITY:
            # Sort by priority (descending), then by load (ascending)
            candidates_sorted = sorted(
                candidates,
                key=lambda a: (-a.priority, a.current_load)
            )
            return candidates_sorted[0].agent_id

        elif strategy == LoadBalancingStrategy.RANDOM:
            import random
            return random.choice(candidates).agent_id

        return candidates[0].agent_id

    def find_agents_by_capability(
        self,
        capability: str,
        tags: Optional[Dict[str, str]] = None
    ) -> List[str]:
        """Find all agents with specified capability"""
        if capability not in self._capability_index:
            return []

        candidate_ids = self._capability_index[capability]

        # Filter healthy agents
        agents = [
            self._agents[aid] for aid in candidate_ids
            if aid in self._agents
            and self._agents[aid].status in ["active", "degraded"]
            and not self._is_expired(self._agents[aid])
        ]

        # Apply tag filters
        if tags:
            agents = [
                agent for agent in agents
                if all(agent.tags.get(k) == v for k, v in tags.items())
            ]

        return [agent.agent_id for agent in agents]

    def get_agent(self, agent_id: str) -> Optional[AgentRegistration]:
        """Get agent registration by ID"""
        return self._agents.get(agent_id)

    def list_all_agents(self) -> List[AgentRegistration]:
        """List all registered agents"""
        return list(self._agents.values())

    def list_capabilities(self) -> List[str]:
        """List all available capabilities"""
        return list(self._capability_index.keys())

    def _is_expired(self, agent: AgentRegistration) -> bool:
        """Check if agent heartbeat has expired"""
        age = (datetime.utcnow() - agent.last_heartbeat).total_seconds()
        return age > self.heartbeat_timeout_seconds

    def cleanup_expired_agents(self) -> int:
        """
        Remove agents with expired heartbeats

        Returns:
            Number of agents removed
        """
        expired = [
            agent_id for agent_id, agent in self._agents.items()
            if self._is_expired(agent)
        ]

        for agent_id in expired:
            logger.warning(
                f"[Agent Registry] Removing expired agent: {agent_id} "
                f"(last heartbeat: {self._agents[agent_id].last_heartbeat})"
            )
            self.deregister(agent_id)

        return len(expired)

    def get_registry_stats(self) -> Dict[str, Any]:
        """Get registry statistics"""
        total = len(self._agents)
        active = sum(1 for a in self._agents.values() if a.status == "active")
        degraded = sum(1 for a in self._agents.values() if a.status == "degraded")
        down = sum(1 for a in self._agents.values() if a.status == "down")

        return {
            "total_agents": total,
            "active": active,
            "degraded": degraded,
            "down": down,
            "capabilities": len(self._capability_index),
            "capability_list": list(self._capability_index.keys()),
            "total_load": sum(a.current_load for a in self._agents.values()),
            "max_capacity": sum(a.max_load for a in self._agents.values())
        }


# Global registry instance (singleton pattern)
_agent_registry = None


def get_agent_registry() -> AgentRegistry:
    """Get global agent registry instance"""
    global _agent_registry
    if _agent_registry is None:
        _agent_registry = AgentRegistry()
    return _agent_registry
