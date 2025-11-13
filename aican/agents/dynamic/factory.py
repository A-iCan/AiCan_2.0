"""
Dynamic Agent Selection and Creation System for AiCan 2.0

Implements intelligent agent selection and dynamic creation capabilities
as specified in the workflow manual, using DyLAN-inspired algorithms
for optimal agent-task matching and resource allocation.

Features:
- Dynamic agent creation based on task requirements
- Intelligent agent selection using multi-criteria scoring
- Resource-aware load balancing
- Agent capability learning and adaptation
- Tu Agent oversight for critical operations

Chain of Command: All agent creation and selection subject to Tu Agent
approval for resource allocation and security compliance.
"""

import asyncio
import json
import logging
import time
import uuid
from abc import ABC, abstractmethod
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

# Agent and system imports
try:
    import numpy as np
    import psutil
    from sklearn.cluster import KMeans
    from sklearn.preprocessing import StandardScaler

    ADVANCED_FEATURES = True
except ImportError:
    # Fallback for development
    ADVANCED_FEATURES = False

    class MockScaler:
        def fit_transform(self, data):
            return data

        def transform(self, data):
            return data

    StandardScaler = MockScaler


class AgentFactory(ABC):
    """Abstract factory for agent creation"""

    @abstractmethod
    async def create_agent(
        self,
        agent_type: AgentType,
        capabilities: List[str],
        resource_limits: Dict[ResourceType, float],
    ) -> Optional[AgentProfile]:
        """Create new agent instance"""
        pass

    @abstractmethod
    async def destroy_agent(self, agent_id: str) -> bool:
        """Destroy agent instance"""
        pass

    @abstractmethod
    async def validate_agent(self, agent_profile: AgentProfile) -> bool:
        """Validate agent configuration"""
        pass


class StandardAgentFactory(AgentFactory):
    """Standard implementation of agent factory"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.agent_templates = self._load_agent_templates()
        self.created_agents: Dict[str, AgentProfile] = {}

    def _load_agent_templates(self) -> Dict[AgentType, Dict[str, Any]]:
        """Load agent templates for different types"""
        return {
            AgentType.SUPERVISOR: {
                "base_capabilities": ["coordination", "monitoring", "decision_making"],
                "resource_profile": {
                    ResourceType.CPU: 0.3,
                    ResourceType.MEMORY: 0.5,
                    ResourceType.NETWORK: 0.2,
                },
                "max_load": 0.8,
                "specialization_areas": ["workflow_management", "agent_coordination"],
            },
            AgentType.WORKFLOW: {
                "base_capabilities": ["task_execution", "workflow_processing", "coordination"],
                "resource_profile": {
                    ResourceType.CPU: 0.4,
                    ResourceType.MEMORY: 0.6,
                    ResourceType.NETWORK: 0.3,
                },
                "max_load": 0.9,
                "specialization_areas": ["workflow_execution", "task_management"],
            },
            AgentType.SPECIALIZED: {
                "base_capabilities": ["domain_expertise", "analysis", "processing"],
                "resource_profile": {
                    ResourceType.CPU: 0.6,
                    ResourceType.MEMORY: 0.8,
                    ResourceType.NETWORK: 0.1,
                },
                "max_load": 0.7,
                "specialization_areas": ["domain_specific_tasks"],
            },
            AgentType.MONITORING: {
                "base_capabilities": ["monitoring", "alerting", "reporting"],
                "resource_profile": {
                    ResourceType.CPU: 0.2,
                    ResourceType.MEMORY: 0.3,
                    ResourceType.NETWORK: 0.4,
                },
                "max_load": 0.6,
                "specialization_areas": ["system_monitoring", "performance_tracking"],
            },
            AgentType.ANALYSIS: {
                "base_capabilities": ["data_analysis", "pattern_recognition", "reporting"],
                "resource_profile": {
                    ResourceType.CPU: 0.7,
                    ResourceType.MEMORY: 0.9,
                    ResourceType.NETWORK: 0.2,
                },
                "max_load": 0.8,
                "specialization_areas": ["data_analysis", "machine_learning"],
            },
        }

    async def create_agent(
        self,
        agent_type: AgentType,
        capabilities: List[str],
        resource_limits: Dict[ResourceType, float],
    ) -> Optional[AgentProfile]:
        """Create new agent based on specifications"""
        try:
            agent_id = f"{agent_type.value}_{uuid.uuid4().hex[:8]}"

            # Get template
            template = self.agent_templates.get(agent_type, {})

            # Build capabilities
            agent_capabilities = {}
            base_capabilities = template.get("base_capabilities", [])
            all_capabilities = list(set(base_capabilities + capabilities))

            for cap_name in all_capabilities:
                # Calculate proficiency based on agent type and capability
                proficiency = self._calculate_initial_proficiency(agent_type, cap_name)

                # Estimate resource requirements
                cap_resources = self._estimate_capability_resources(cap_name, template)

                capability = AgentCapability(
                    name=cap_name,
                    proficiency=proficiency,
                    resource_requirements=cap_resources,
                    dependencies=[],
                    max_concurrent_tasks=self._calculate_max_concurrent(cap_name),
                    learning_rate=0.1,
                    success_rate=0.8,  # Initial estimate
                    avg_execution_time=1.0,  # Initial estimate
                )

                agent_capabilities[cap_name] = capability

            # Create agent profile
            agent_profile = AgentProfile(
                agent_id=agent_id,
                agent_type=agent_type,
                state=AgentState.INITIALIZING,
                capabilities=agent_capabilities,
                current_load=0.0,
                max_load=template.get("max_load", 0.8),
                resource_usage=dict.fromkeys(ResourceType, 0.0),
                resource_limits=resource_limits,
                performance_history=[],
                creation_time=datetime.now(),
                last_activity=datetime.now(),
                total_tasks_completed=0,
                average_success_rate=0.8,
                specialization_score=0.5,
                learning_history=[],
                metadata={"template": template, "creation_context": "dynamic_creation"},
            )

            # Validate agent
            if await self.validate_agent(agent_profile):
                self.created_agents[agent_id] = agent_profile
                agent_profile.state = AgentState.IDLE
                self.logger.info(f"Created agent {agent_id} of type {agent_type.value}")
                return agent_profile
            else:
                self.logger.error(f"Agent validation failed for {agent_id}")
                return None

        except Exception as e:
            self.logger.error(f"Agent creation failed: {e}")
            return None

    async def destroy_agent(self, agent_id: str) -> bool:
        """Destroy agent instance"""
        try:
            if agent_id in self.created_agents:
                agent = self.created_agents[agent_id]
                agent.state = AgentState.TERMINATED
                del self.created_agents[agent_id]
                self.logger.info(f"Destroyed agent {agent_id}")
                return True
            return False

        except Exception as e:
            self.logger.error(f"Agent destruction failed: {e}")
            return False

    async def validate_agent(self, agent_profile: AgentProfile) -> bool:
        """Validate agent configuration"""
        try:
            # Check required fields
            if not agent_profile.agent_id or not agent_profile.capabilities:
                return False

            # Check resource consistency
            total_resource_req = defaultdict(float)
            for capability in agent_profile.capabilities.values():
                for resource_type, amount in capability.resource_requirements.items():
                    total_resource_req[resource_type] += amount

            # Validate against limits
            for resource_type, required in total_resource_req.items():
                limit = agent_profile.resource_limits.get(resource_type, 1.0)
                if required > limit:
                    self.logger.warning(f"Resource requirement exceeds limit: {resource_type}")
                    return False

            return True

        except Exception as e:
            self.logger.error(f"Agent validation error: {e}")
            return False

    def _calculate_initial_proficiency(self, agent_type: AgentType, capability: str) -> float:
        """Calculate initial proficiency for capability"""
        base_proficiency = 0.6

        # Type-specific bonuses
        type_bonuses = {
            AgentType.SUPERVISOR: ["coordination", "monitoring", "decision_making"],
            AgentType.WORKFLOW: ["task_execution", "workflow_processing"],
            AgentType.SPECIALIZED: ["domain_expertise", "analysis"],
            AgentType.MONITORING: ["monitoring", "alerting", "reporting"],
            AgentType.ANALYSIS: ["data_analysis", "pattern_recognition"],
        }

        if capability in type_bonuses.get(agent_type, []):
            base_proficiency += 0.2

        return min(1.0, base_proficiency)

    def _estimate_capability_resources(
        self, capability: str, template: Dict[str, Any]
    ) -> Dict[ResourceType, float]:
        """Estimate resource requirements for capability"""
        base_profile = template.get("resource_profile", {})

        # Capability-specific multipliers
        multipliers = {
            "data_analysis": {ResourceType.CPU: 1.5, ResourceType.MEMORY: 2.0},
            "machine_learning": {ResourceType.CPU: 2.0, ResourceType.MEMORY: 2.5},
            "monitoring": {ResourceType.NETWORK: 1.5},
            "coordination": {ResourceType.NETWORK: 1.2, ResourceType.CPU: 1.1},
            "workflow_processing": {ResourceType.CPU: 1.3, ResourceType.MEMORY: 1.4},
        }

        cap_multipliers = multipliers.get(capability, {})

        result = {}
        for resource_type in ResourceType:
            base_value = base_profile.get(resource_type, 0.1)
            multiplier = cap_multipliers.get(resource_type, 1.0)
            result[resource_type] = base_value * multiplier

        return result

    def _calculate_max_concurrent(self, capability: str) -> int:
        """Calculate max concurrent tasks for capability"""
        concurrent_map = {
            "monitoring": 10,
            "coordination": 5,
            "data_analysis": 3,
            "machine_learning": 2,
            "workflow_processing": 4,
            "task_execution": 3,
        }

        return concurrent_map.get(capability, 2)



from .models import AgentType, AgentCapability, AgentProfile, TaskRequirement
