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
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable, Union, Tuple, Set
from dataclasses import dataclass, asdict, field
from enum import Enum
import weakref
from collections import defaultdict, deque
from abc import ABC, abstractmethod
import importlib
import inspect

# Agent and system imports
try:
    import psutil
    import numpy as np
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


class AgentType(Enum):
    """Types of agents in the system"""

    SUPERVISOR = "supervisor"
    WORKFLOW = "workflow"
    SPECIALIZED = "specialized"
    MONITORING = "monitoring"
    COMMUNICATION = "communication"
    ANALYSIS = "analysis"
    EXECUTION = "execution"
    COORDINATION = "coordination"
    SECURITY = "security"


class AgentState(Enum):
    """Agent operational states"""

    IDLE = "idle"
    BUSY = "busy"
    OVERLOADED = "overloaded"
    ERROR = "error"
    MAINTENANCE = "maintenance"
    TERMINATED = "terminated"
    INITIALIZING = "initializing"


class TaskComplexity(Enum):
    """Task complexity levels"""

    SIMPLE = 1
    MODERATE = 2
    COMPLEX = 3
    ADVANCED = 4
    EXPERT = 5


class ResourceType(Enum):
    """System resource types"""

    CPU = "cpu"
    MEMORY = "memory"
    NETWORK = "network"
    STORAGE = "storage"
    GPU = "gpu"


@dataclass
class AgentCapability:
    """Agent capability definition"""

    name: str
    proficiency: float  # 0.0 to 1.0
    resource_requirements: Dict[ResourceType, float]
    dependencies: List[str]
    max_concurrent_tasks: int
    learning_rate: float
    success_rate: float
    avg_execution_time: float


@dataclass
class TaskRequirement:
    """Task requirement specification"""

    task_id: str
    task_type: str
    complexity: TaskComplexity
    required_capabilities: List[str]
    resource_limits: Dict[ResourceType, float]
    priority: int
    deadline: Optional[datetime]
    estimated_duration: float
    dependencies: List[str]
    security_level: str


@dataclass
class AgentProfile:
    """Comprehensive agent profile"""

    agent_id: str
    agent_type: AgentType
    state: AgentState
    capabilities: Dict[str, AgentCapability]
    current_load: float  # 0.0 to 1.0
    max_load: float
    resource_usage: Dict[ResourceType, float]
    resource_limits: Dict[ResourceType, float]
    performance_history: List[Dict[str, Any]]
    creation_time: datetime
    last_activity: datetime
    total_tasks_completed: int
    average_success_rate: float
    specialization_score: float
    learning_history: List[Dict[str, Any]]
    metadata: Dict[str, Any]


@dataclass
class SelectionCriteria:
    """Agent selection criteria"""

    required_capabilities: List[str]
    preferred_agent_types: List[AgentType]
    resource_constraints: Dict[ResourceType, float]
    load_threshold: float
    performance_threshold: float
    availability_required: bool
    security_clearance: str
    geographic_preference: Optional[str]


@dataclass
class AgentScore:
    """Agent selection scoring"""

    agent_id: str
    total_score: float
    capability_score: float
    availability_score: float
    performance_score: float
    resource_score: float
    experience_score: float
    load_score: float
    breakdown: Dict[str, float]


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
                "base_capabilities": [
                    "task_execution",
                    "workflow_processing",
                    "coordination",
                ],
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
                "base_capabilities": [
                    "data_analysis",
                    "pattern_recognition",
                    "reporting",
                ],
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
                resource_usage={rt: 0.0 for rt in ResourceType},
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
                    self.logger.warning(
                        f"Resource requirement exceeds limit: {resource_type}"
                    )
                    return False

            return True

        except Exception as e:
            self.logger.error(f"Agent validation error: {e}")
            return False

    def _calculate_initial_proficiency(
        self, agent_type: AgentType, capability: str
    ) -> float:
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


class DynamicAgentSelectionSystem:
    """
    Dynamic agent selection and creation system implementing DyLAN-inspired
    algorithms for optimal agent-task matching and resource allocation.

    Features:
    - Multi-criteria agent scoring and selection
    - Dynamic agent creation based on demand
    - Resource-aware load balancing
    - Performance-based learning and adaptation
    - Tu Agent oversight integration
    - Real-time monitoring and analytics
    """

    def __init__(self, agent_factory: AgentFactory = None):
        self.logger = logging.getLogger(__name__)

        # Core components
        self.agent_factory = agent_factory or StandardAgentFactory()
        self.active_agents: Dict[str, AgentProfile] = {}
        self.task_queue: Dict[str, TaskRequirement] = {}
        self.assignment_history: List[Dict[str, Any]] = []

        # Selection algorithms
        self.selection_strategies = {
            "capability_based": self._capability_based_selection,
            "load_balanced": self._load_balanced_selection,
            "performance_based": self._performance_based_selection,
            "hybrid": self._hybrid_selection,
            "specialized": self._specialized_selection,
        }

        # System configuration
        self.config = {
            "auto_scaling_enabled": True,
            "max_agents_per_type": 10,
            "min_agents_per_type": 1,
            "load_threshold_scale_up": 0.8,
            "load_threshold_scale_down": 0.3,
            "performance_learning_enabled": True,
            "tu_agent_approval_required": True,
            "resource_monitoring_enabled": True,
            "dynamic_capability_learning": True,
            "selection_strategy": "hybrid",
        }

        # Performance tracking
        self.performance_metrics = {
            "total_selections": 0,
            "successful_assignments": 0,
            "failed_assignments": 0,
            "average_selection_time": 0.0,
            "agents_created": 0,
            "agents_destroyed": 0,
            "load_balance_score": 0.0,
            "resource_utilization": defaultdict(float),
            "tu_agent_approvals": 0,
            "tu_agent_rejections": 0,
        }

        # Learning and adaptation
        self.capability_learning = defaultdict(list)
        self.performance_patterns = defaultdict(list)
        self.agent_affinity_matrix: Dict[Tuple[str, str], float] = {}

        # Background services
        self._selection_tasks = []
        self._start_background_services()

    def _start_background_services(self):
        """Start background monitoring and optimization services"""
        # Agent monitoring service
        task = asyncio.create_task(self._agent_monitoring_service())
        self._selection_tasks.append(task)

        # Load balancing service
        task = asyncio.create_task(self._load_balancing_service())
        self._selection_tasks.append(task)

        # Performance learning service
        if self.config["performance_learning_enabled"]:
            task = asyncio.create_task(self._performance_learning_service())
            self._selection_tasks.append(task)

        # Auto-scaling service
        if self.config["auto_scaling_enabled"]:
            task = asyncio.create_task(self._auto_scaling_service())
            self._selection_tasks.append(task)

        self.logger.info(f"Started {len(self._selection_tasks)} background services")

    async def initialize(self) -> None:
        """Initialize the dynamic agent selection system"""
        try:
            # Initialize agent factory
            if hasattr(self.agent_factory, "initialize"):
                await self.agent_factory.initialize()

            # Verify background services are running
            active_tasks = sum(1 for task in self._selection_tasks if not task.done())
            self.logger.info(
                f"Dynamic agent selection system initialized with {active_tasks} active services"
            )

            # Initialize performance tracking
            self.performance_metrics["system_start_time"] = datetime.now().isoformat()

            # Load any existing agent profiles
            self.logger.info(
                f"Agent selection system initialized with {len(self.active_agents)} registered agents"
            )

        except Exception as e:
            self.logger.error(
                f"Failed to initialize dynamic agent selection system: {e}"
            )
            raise

    async def register_agent(self, agent_profile: AgentProfile) -> bool:
        """Register existing agent with the selection system"""
        try:
            self.active_agents[agent_profile.agent_id] = agent_profile
            self.logger.info(f"Registered agent {agent_profile.agent_id}")
            return True

        except Exception as e:
            self.logger.error(f"Agent registration failed: {e}")
            return False

    async def select_agent(
        self, task_requirement: TaskRequirement, selection_strategy: str = None
    ) -> Optional[AgentProfile]:
        """Select optimal agent for task using specified strategy"""
        start_time = time.time()

        try:
            strategy = selection_strategy or self.config["selection_strategy"]
            self.task_queue[task_requirement.task_id] = task_requirement

            # Get selection function
            selection_func = self.selection_strategies.get(
                strategy, self._hybrid_selection
            )

            # Perform selection
            selected_agent = await selection_func(task_requirement)

            if selected_agent:
                # Update agent load and state
                await self._assign_task_to_agent(selected_agent, task_requirement)

                # Record assignment
                self._record_assignment(selected_agent, task_requirement, True)

                self.performance_metrics["successful_assignments"] += 1
                self.logger.info(
                    f"Selected agent {selected_agent.agent_id} for task {task_requirement.task_id}"
                )
            else:
                # Try to create new agent if selection failed
                if self.config["auto_scaling_enabled"]:
                    selected_agent = await self._create_agent_for_task(task_requirement)
                    if selected_agent:
                        await self._assign_task_to_agent(
                            selected_agent, task_requirement
                        )
                        self._record_assignment(selected_agent, task_requirement, True)
                        self.performance_metrics["successful_assignments"] += 1
                    else:
                        self.performance_metrics["failed_assignments"] += 1
                        self.logger.warning(
                            f"No suitable agent found for task {task_requirement.task_id}"
                        )
                else:
                    self.performance_metrics["failed_assignments"] += 1
                    self.logger.warning(
                        f"No suitable agent available for task {task_requirement.task_id}"
                    )

            # Update performance metrics
            selection_time = time.time() - start_time
            self._update_selection_metrics(selection_time)

            return selected_agent

        except Exception as e:
            self.logger.error(f"Agent selection error: {e}")
            self.performance_metrics["failed_assignments"] += 1
            return None

    async def _capability_based_selection(
        self, task_req: TaskRequirement
    ) -> Optional[AgentProfile]:
        """Select agent based on capability matching"""
        best_agent = None
        best_score = 0.0

        for agent in self.active_agents.values():
            if not self._is_agent_available(agent):
                continue

            # Calculate capability score
            capability_score = 0.0
            matched_capabilities = 0

            for required_cap in task_req.required_capabilities:
                if required_cap in agent.capabilities:
                    capability = agent.capabilities[required_cap]
                    capability_score += capability.proficiency
                    matched_capabilities += 1

            # Normalize score
            if matched_capabilities == len(task_req.required_capabilities):
                normalized_score = capability_score / len(
                    task_req.required_capabilities
                )

                if normalized_score > best_score:
                    best_score = normalized_score
                    best_agent = agent

        return best_agent

    async def _load_balanced_selection(
        self, task_req: TaskRequirement
    ) -> Optional[AgentProfile]:
        """Select agent based on load balancing"""
        # Filter capable agents
        capable_agents = []
        for agent in self.active_agents.values():
            if self._is_agent_available(agent) and self._has_required_capabilities(
                agent, task_req.required_capabilities
            ):
                capable_agents.append(agent)

        if not capable_agents:
            return None

        # Select agent with lowest load
        return min(capable_agents, key=lambda a: a.current_load)

    async def _performance_based_selection(
        self, task_req: TaskRequirement
    ) -> Optional[AgentProfile]:
        """Select agent based on historical performance"""
        best_agent = None
        best_performance = 0.0

        for agent in self.active_agents.values():
            if not self._is_agent_available(agent):
                continue

            if not self._has_required_capabilities(
                agent, task_req.required_capabilities
            ):
                continue

            # Calculate performance score based on history
            performance_score = self._calculate_performance_score(agent, task_req)

            if performance_score > best_performance:
                best_performance = performance_score
                best_agent = agent

        return best_agent

    async def _hybrid_selection(
        self, task_req: TaskRequirement
    ) -> Optional[AgentProfile]:
        """Select agent using hybrid multi-criteria scoring"""
        agent_scores = []

        for agent in self.active_agents.values():
            if not self._is_agent_available(agent):
                continue

            # Calculate comprehensive score
            score = await self._calculate_agent_score(agent, task_req)
            if score.total_score > 0:
                agent_scores.append(score)

        if not agent_scores:
            return None

        # Select highest scoring agent
        best_score = max(agent_scores, key=lambda s: s.total_score)
        return self.active_agents[best_score.agent_id]

    async def _specialized_selection(
        self, task_req: TaskRequirement
    ) -> Optional[AgentProfile]:
        """Select agent based on specialization matching"""
        # Find agents with highest specialization in required areas
        specialized_agents = []

        for agent in self.active_agents.values():
            if not self._is_agent_available(agent):
                continue

            # Calculate specialization match
            specialization_score = self._calculate_specialization_match(agent, task_req)
            if specialization_score > 0.5:  # Minimum specialization threshold
                specialized_agents.append((agent, specialization_score))

        if not specialized_agents:
            return None

        # Select most specialized agent
        return max(specialized_agents, key=lambda x: x[1])[0]

    async def _calculate_agent_score(
        self, agent: AgentProfile, task_req: TaskRequirement
    ) -> AgentScore:
        """Calculate comprehensive agent score for task"""
        try:
            # Capability scoring
            capability_score = self._score_capabilities(agent, task_req)

            # Availability scoring
            availability_score = self._score_availability(agent)

            # Performance scoring
            performance_score = self._score_performance(agent, task_req)

            # Resource scoring
            resource_score = self._score_resources(agent, task_req)

            # Experience scoring
            experience_score = self._score_experience(agent, task_req)

            # Load scoring
            load_score = self._score_load(agent)

            # Weighted total score
            weights = {
                "capability": 0.25,
                "availability": 0.15,
                "performance": 0.20,
                "resource": 0.15,
                "experience": 0.15,
                "load": 0.10,
            }

            total_score = (
                weights["capability"] * capability_score
                + weights["availability"] * availability_score
                + weights["performance"] * performance_score
                + weights["resource"] * resource_score
                + weights["experience"] * experience_score
                + weights["load"] * load_score
            )

            return AgentScore(
                agent_id=agent.agent_id,
                total_score=total_score,
                capability_score=capability_score,
                availability_score=availability_score,
                performance_score=performance_score,
                resource_score=resource_score,
                experience_score=experience_score,
                load_score=load_score,
                breakdown={
                    "capability": capability_score,
                    "availability": availability_score,
                    "performance": performance_score,
                    "resource": resource_score,
                    "experience": experience_score,
                    "load": load_score,
                },
            )

        except Exception as e:
            self.logger.error(f"Score calculation error: {e}")
            return AgentScore(
                agent_id=agent.agent_id,
                total_score=0.0,
                capability_score=0.0,
                availability_score=0.0,
                performance_score=0.0,
                resource_score=0.0,
                experience_score=0.0,
                load_score=0.0,
                breakdown={},
            )

    def _score_capabilities(
        self, agent: AgentProfile, task_req: TaskRequirement
    ) -> float:
        """Score agent capabilities against task requirements"""
        if not task_req.required_capabilities:
            return 1.0

        total_score = 0.0
        matched_count = 0

        for required_cap in task_req.required_capabilities:
            if required_cap in agent.capabilities:
                capability = agent.capabilities[required_cap]
                # Factor in complexity requirements
                complexity_factor = min(
                    1.0, capability.proficiency * (task_req.complexity.value / 3.0)
                )
                total_score += complexity_factor
                matched_count += 1

        # Penalty for missing capabilities
        if matched_count < len(task_req.required_capabilities):
            missing_penalty = (
                len(task_req.required_capabilities) - matched_count
            ) * 0.2
            total_score -= missing_penalty

        # Normalize to 0-1 range
        max_possible = len(task_req.required_capabilities)
        return (
            max(0.0, min(1.0, total_score / max_possible)) if max_possible > 0 else 0.0
        )

    def _score_availability(self, agent: AgentProfile) -> float:
        """Score agent availability"""
        if agent.state != AgentState.IDLE and agent.state != AgentState.BUSY:
            return 0.0

        # Higher score for lower current load
        load_score = 1.0 - agent.current_load

        # Factor in maximum load capacity
        capacity_score = (
            1.0 - (agent.current_load / agent.max_load) if agent.max_load > 0 else 0.0
        )

        return (load_score + capacity_score) / 2.0

    def _score_performance(
        self, agent: AgentProfile, task_req: TaskRequirement
    ) -> float:
        """Score agent performance history"""
        base_score = agent.average_success_rate

        # Boost for relevant experience
        if agent.performance_history:
            relevant_tasks = [
                task
                for task in agent.performance_history
                if any(
                    cap in task.get("capabilities_used", [])
                    for cap in task_req.required_capabilities
                )
            ]

            if relevant_tasks:
                relevant_success = sum(
                    task.get("success", 0) for task in relevant_tasks
                ) / len(relevant_tasks)
                base_score = (base_score + relevant_success) / 2.0

        return min(1.0, base_score)

    def _score_resources(self, agent: AgentProfile, task_req: TaskRequirement) -> float:
        """Score agent resource capacity for task"""
        if not task_req.resource_limits:
            return 1.0

        resource_scores = []

        for resource_type, required_amount in task_req.resource_limits.items():
            available = agent.resource_limits.get(
                resource_type, 0.0
            ) - agent.resource_usage.get(resource_type, 0.0)

            if available >= required_amount:
                # Score based on how much headroom is available
                headroom = (
                    (available - required_amount) / required_amount
                    if required_amount > 0
                    else 1.0
                )
                resource_scores.append(min(1.0, 0.5 + 0.5 * headroom))
            else:
                resource_scores.append(0.0)

        return sum(resource_scores) / len(resource_scores) if resource_scores else 1.0

    def _score_experience(
        self, agent: AgentProfile, task_req: TaskRequirement
    ) -> float:
        """Score agent experience with similar tasks"""
        experience_score = min(
            1.0, agent.total_tasks_completed / 100.0
        )  # Normalize to 100 tasks

        # Bonus for specialization relevance
        specialization_bonus = (
            self._calculate_specialization_match(agent, task_req) * 0.5
        )

        return min(1.0, experience_score + specialization_bonus)

    def _score_load(self, agent: AgentProfile) -> float:
        """Score agent current load (higher score for lower load)"""
        return 1.0 - agent.current_load

    def _calculate_specialization_match(
        self, agent: AgentProfile, task_req: TaskRequirement
    ) -> float:
        """Calculate how well agent specialization matches task"""
        # This is a simplified implementation
        agent_specializations = agent.metadata.get("specializations", [])

        if not agent_specializations:
            return 0.5  # Neutral score

        # Check for overlap with task type or capabilities
        task_areas = [task_req.task_type] + task_req.required_capabilities

        overlap_count = len(set(agent_specializations) & set(task_areas))
        max_possible = len(task_areas)

        return overlap_count / max_possible if max_possible > 0 else 0.5

    def _calculate_performance_score(
        self, agent: AgentProfile, task_req: TaskRequirement
    ) -> float:
        """Calculate performance score based on history"""
        base_score = agent.average_success_rate * 0.5

        # Add recency bonus for recent good performance
        recent_tasks = [
            task
            for task in agent.performance_history[-10:]  # Last 10 tasks
            if task.get("success", False)
        ]

        recency_score = len(recent_tasks) / 10.0 * 0.3

        # Add specialization bonus
        specialization_score = agent.specialization_score * 0.2

        return min(1.0, base_score + recency_score + specialization_score)

    def _is_agent_available(self, agent: AgentProfile) -> bool:
        """Check if agent is available for new tasks"""
        return (
            agent.state in [AgentState.IDLE, AgentState.BUSY]
            and agent.current_load < agent.max_load
        )

    def _has_required_capabilities(
        self, agent: AgentProfile, required_caps: List[str]
    ) -> bool:
        """Check if agent has all required capabilities"""
        return all(cap in agent.capabilities for cap in required_caps)

    async def _assign_task_to_agent(
        self, agent: AgentProfile, task_req: TaskRequirement
    ):
        """Assign task to agent and update load"""
        # Estimate task load impact
        estimated_load = self._estimate_task_load(task_req)

        # Update agent state
        agent.current_load = min(agent.max_load, agent.current_load + estimated_load)
        agent.last_activity = datetime.now()

        if agent.current_load >= agent.max_load * 0.9:
            agent.state = AgentState.OVERLOADED
        elif agent.current_load > 0:
            agent.state = AgentState.BUSY

        # Update resource usage
        for resource_type, amount in task_req.resource_limits.items():
            current_usage = agent.resource_usage.get(resource_type, 0.0)
            agent.resource_usage[resource_type] = current_usage + amount

    def _estimate_task_load(self, task_req: TaskRequirement) -> float:
        """Estimate load impact of task on agent"""
        base_load = 0.1  # Minimum load per task

        # Factor in complexity
        complexity_factor = task_req.complexity.value / 5.0

        # Factor in estimated duration
        duration_factor = min(
            1.0, task_req.estimated_duration / 10.0
        )  # Normalize to 10 minutes

        return min(1.0, base_load + (complexity_factor * 0.3) + (duration_factor * 0.2))

    async def _create_agent_for_task(
        self, task_req: TaskRequirement
    ) -> Optional[AgentProfile]:
        """Create new agent specifically for task requirements"""
        try:
            # Determine optimal agent type for task
            agent_type = self._determine_optimal_agent_type(task_req)

            # Check if creation is allowed
            current_count = len(
                [a for a in self.active_agents.values() if a.agent_type == agent_type]
            )
            if current_count >= self.config["max_agents_per_type"]:
                self.logger.warning(
                    f"Maximum agents of type {agent_type.value} reached"
                )
                return None

            # Request Tu Agent approval if required
            if self.config["tu_agent_approval_required"]:
                approved = await self._request_tu_agent_approval_for_creation(
                    task_req, agent_type
                )
                if not approved:
                    self.performance_metrics["tu_agent_rejections"] += 1
                    return None
                else:
                    self.performance_metrics["tu_agent_approvals"] += 1

            # Calculate resource requirements
            resource_limits = self._calculate_agent_resources(task_req)

            # Create agent
            agent_profile = await self.agent_factory.create_agent(
                agent_type=agent_type,
                capabilities=task_req.required_capabilities,
                resource_limits=resource_limits,
            )

            if agent_profile:
                # Register with system
                await self.register_agent(agent_profile)
                self.performance_metrics["agents_created"] += 1
                self.logger.info(
                    f"Created new agent {agent_profile.agent_id} for task {task_req.task_id}"
                )
                return agent_profile

        except Exception as e:
            self.logger.error(f"Agent creation failed: {e}")

        return None

    def _determine_optimal_agent_type(self, task_req: TaskRequirement) -> AgentType:
        """Determine optimal agent type for task"""
        # Mapping based on capabilities and task characteristics
        capability_mapping = {
            "coordination": AgentType.SUPERVISOR,
            "workflow_processing": AgentType.WORKFLOW,
            "data_analysis": AgentType.ANALYSIS,
            "monitoring": AgentType.MONITORING,
            "domain_expertise": AgentType.SPECIALIZED,
            "task_execution": AgentType.EXECUTION,
        }

        # Find most common capability type
        capability_votes = defaultdict(int)
        for cap in task_req.required_capabilities:
            for keyword, agent_type in capability_mapping.items():
                if keyword in cap:
                    capability_votes[agent_type] += 1

        if capability_votes:
            return max(capability_votes.items(), key=lambda x: x[1])[0]

        # Default based on complexity
        if task_req.complexity.value >= 4:
            return AgentType.SPECIALIZED
        elif task_req.complexity.value >= 3:
            return AgentType.WORKFLOW
        else:
            return AgentType.EXECUTION

    def _calculate_agent_resources(
        self, task_req: TaskRequirement
    ) -> Dict[ResourceType, float]:
        """Calculate resource limits for new agent"""
        # Base resources
        base_resources = {
            ResourceType.CPU: 0.5,
            ResourceType.MEMORY: 0.6,
            ResourceType.NETWORK: 0.3,
            ResourceType.STORAGE: 0.2,
            ResourceType.GPU: 0.1,
        }

        # Scale based on task requirements
        scaling_factor = 1.0 + (task_req.complexity.value / 5.0)

        result = {}
        for resource_type, base_amount in base_resources.items():
            task_requirement = task_req.resource_limits.get(resource_type, 0.0)
            # Ensure agent has enough resources plus headroom
            required = max(base_amount * scaling_factor, task_requirement * 1.5)
            result[resource_type] = min(1.0, required)

        return result

    async def _request_tu_agent_approval_for_creation(
        self, task_req: TaskRequirement, agent_type: AgentType
    ) -> bool:
        """Request Tu Agent approval for agent creation"""
        # Simulate approval process
        await asyncio.sleep(0.03)

        # For simulation, reject if too many agents or high resource requirements
        current_agents = len(self.active_agents)
        if current_agents > 20:  # System capacity limit
            return False

        # Check resource constraints
        total_cpu_req = sum(
            task_req.resource_limits.get(rt, 0.0) for rt in [ResourceType.CPU]
        )
        if total_cpu_req > 0.8:  # High resource requirement
            return False

        return True  # Approved

    def _record_assignment(
        self, agent: AgentProfile, task_req: TaskRequirement, success: bool
    ):
        """Record assignment for learning and analytics"""
        assignment_record = {
            "timestamp": datetime.now(),
            "agent_id": agent.agent_id,
            "agent_type": agent.agent_type.value,
            "task_id": task_req.task_id,
            "task_type": task_req.task_type,
            "required_capabilities": task_req.required_capabilities,
            "complexity": task_req.complexity.value,
            "success": success,
            "agent_load_before": agent.current_load,
            "selection_strategy": self.config["selection_strategy"],
        }

        self.assignment_history.append(assignment_record)

        # Update agent performance history
        agent.performance_history.append(
            {
                "task_id": task_req.task_id,
                "task_type": task_req.task_type,
                "capabilities_used": task_req.required_capabilities,
                "success": success,
                "timestamp": datetime.now(),
            }
        )

    def _update_selection_metrics(self, selection_time: float):
        """Update selection performance metrics"""
        self.performance_metrics["total_selections"] += 1

        # Update rolling average
        current_avg = self.performance_metrics["average_selection_time"]
        current_count = self.performance_metrics["total_selections"]

        new_avg = ((current_avg * (current_count - 1)) + selection_time) / current_count
        self.performance_metrics["average_selection_time"] = new_avg

    async def _agent_monitoring_service(self):
        """Background service for monitoring agent health and performance"""
        while True:
            try:
                current_time = datetime.now()

                for agent_id, agent in list(self.active_agents.items()):
                    # Check agent health
                    time_since_activity = current_time - agent.last_activity

                    # Mark inactive agents
                    if time_since_activity.total_seconds() > 300:  # 5 minutes
                        if agent.state != AgentState.MAINTENANCE:
                            agent.state = AgentState.ERROR
                            self.logger.warning(f"Agent {agent_id} appears inactive")

                    # Update load based on completed tasks (simplified)
                    if agent.current_load > 0:
                        # Simulate gradual load decrease as tasks complete
                        agent.current_load = max(0.0, agent.current_load - 0.1)

                        # Update state based on load
                        if agent.current_load < 0.1:
                            agent.state = AgentState.IDLE
                        elif agent.current_load < agent.max_load * 0.9:
                            agent.state = AgentState.BUSY

                await asyncio.sleep(30)  # 30-second intervals

            except Exception as e:
                self.logger.error(f"Agent monitoring error: {e}")
                await asyncio.sleep(60)

    async def _load_balancing_service(self):
        """Background service for load balancing optimization"""
        while True:
            try:
                # Calculate overall system load
                total_load = sum(
                    agent.current_load for agent in self.active_agents.values()
                )
                agent_count = len(self.active_agents)
                avg_load = total_load / agent_count if agent_count > 0 else 0.0

                self.performance_metrics["load_balance_score"] = (
                    1.0 - abs(avg_load - 0.5) * 2
                )

                # Identify overloaded and underloaded agents
                overloaded_agents = [
                    agent
                    for agent in self.active_agents.values()
                    if agent.current_load > self.config["load_threshold_scale_up"]
                ]

                underloaded_agents = [
                    agent
                    for agent in self.active_agents.values()
                    if agent.current_load < self.config["load_threshold_scale_down"]
                ]

                # Log load balancing insights
                if overloaded_agents:
                    self.logger.info(
                        f"Found {len(overloaded_agents)} overloaded agents"
                    )

                if len(underloaded_agents) > 2:
                    self.logger.info(
                        f"Found {len(underloaded_agents)} underloaded agents"
                    )

                await asyncio.sleep(60)  # 1-minute intervals

            except Exception as e:
                self.logger.error(f"Load balancing service error: {e}")
                await asyncio.sleep(120)

    async def _performance_learning_service(self):
        """Background service for performance learning and optimization"""
        while True:
            try:
                # Analyze assignment patterns
                if len(self.assignment_history) >= 10:
                    await self._analyze_assignment_patterns()

                # Update capability learning
                await self._update_capability_learning()

                # Optimize selection strategies
                await self._optimize_selection_strategies()

                await asyncio.sleep(300)  # 5-minute intervals

            except Exception as e:
                self.logger.error(f"Performance learning error: {e}")
                await asyncio.sleep(600)

    async def _auto_scaling_service(self):
        """Background service for automatic agent scaling"""
        while True:
            try:
                # Check scaling conditions
                await self._evaluate_scaling_needs()

                # Clean up terminated agents
                await self._cleanup_terminated_agents()

                await asyncio.sleep(120)  # 2-minute intervals

            except Exception as e:
                self.logger.error(f"Auto-scaling service error: {e}")
                await asyncio.sleep(300)

    async def _analyze_assignment_patterns(self):
        """Analyze assignment patterns for optimization"""
        recent_assignments = self.assignment_history[-50:]  # Last 50 assignments

        # Success rate by agent type
        type_success = defaultdict(list)
        for assignment in recent_assignments:
            agent_type = assignment["agent_type"]
            success = assignment["success"]
            type_success[agent_type].append(success)

        # Update agent type preferences
        for agent_type, successes in type_success.items():
            success_rate = sum(successes) / len(successes)
            self.logger.debug(
                f"Agent type {agent_type} success rate: {success_rate:.2%}"
            )

    async def _update_capability_learning(self):
        """Update capability learning based on performance"""
        for agent in self.active_agents.values():
            if agent.performance_history:
                # Update capability proficiency based on success rate
                recent_tasks = agent.performance_history[-5:]  # Last 5 tasks

                for capability_name, capability in agent.capabilities.items():
                    relevant_tasks = [
                        task
                        for task in recent_tasks
                        if capability_name in task.get("capabilities_used", [])
                    ]

                    if relevant_tasks:
                        success_rate = sum(
                            task["success"] for task in relevant_tasks
                        ) / len(relevant_tasks)

                        # Adjust proficiency with learning rate
                        learning_adjustment = (
                            success_rate - 0.8
                        ) * capability.learning_rate
                        new_proficiency = capability.proficiency + learning_adjustment
                        capability.proficiency = max(0.0, min(1.0, new_proficiency))

                        # Update capability success rate
                        capability.success_rate = (
                            capability.success_rate + success_rate
                        ) / 2.0

    async def _optimize_selection_strategies(self):
        """Optimize selection strategies based on performance"""
        if len(self.assignment_history) < 20:
            return

        # Analyze performance by strategy
        strategy_performance = defaultdict(list)

        for assignment in self.assignment_history[-50:]:
            strategy = assignment.get("selection_strategy", "unknown")
            success = assignment["success"]
            strategy_performance[strategy].append(success)

        # Find best performing strategy
        best_strategy = None
        best_performance = 0.0

        for strategy, successes in strategy_performance.items():
            if len(successes) >= 5:  # Minimum sample size
                performance = sum(successes) / len(successes)
                if performance > best_performance:
                    best_performance = performance
                    best_strategy = strategy

        # Update strategy if significantly better
        if (
            best_strategy
            and best_strategy != self.config["selection_strategy"]
            and best_performance > 0.85
        ):  # High performance threshold

            self.logger.info(
                f"Switching to better strategy: {best_strategy} ({best_performance:.2%})"
            )
            self.config["selection_strategy"] = best_strategy

    async def _evaluate_scaling_needs(self):
        """Evaluate if system needs scaling up or down"""
        current_time = datetime.now()

        # Check for scaling up needs
        overloaded_count = len(
            [
                agent
                for agent in self.active_agents.values()
                if agent.current_load > self.config["load_threshold_scale_up"]
            ]
        )

        if overloaded_count > len(self.active_agents) * 0.5:  # More than 50% overloaded
            self.logger.info("System overloaded - consider scaling up")

        # Check for scaling down opportunities
        underloaded_count = len(
            [
                agent
                for agent in self.active_agents.values()
                if (
                    agent.current_load < self.config["load_threshold_scale_down"]
                    and current_time - agent.last_activity > timedelta(minutes=10)
                )
            ]
        )

        if underloaded_count > 3:  # Multiple idle agents
            # Consider removing idle agents (simplified)
            idle_agents = [
                agent
                for agent in self.active_agents.values()
                if (
                    agent.current_load == 0.0
                    and current_time - agent.last_activity > timedelta(minutes=15)
                    and agent.agent_type != AgentType.SUPERVISOR
                )  # Keep supervisors
            ]

            if len(idle_agents) > 1:  # Keep at least one spare
                agent_to_remove = idle_agents[0]
                await self._remove_agent(agent_to_remove.agent_id)

    async def _cleanup_terminated_agents(self):
        """Clean up terminated agents"""
        terminated_agents = [
            agent_id
            for agent_id, agent in self.active_agents.items()
            if agent.state == AgentState.TERMINATED
        ]

        for agent_id in terminated_agents:
            del self.active_agents[agent_id]
            self.logger.info(f"Cleaned up terminated agent {agent_id}")

    async def _remove_agent(self, agent_id: str) -> bool:
        """Remove agent from system"""
        try:
            if agent_id in self.active_agents:
                agent = self.active_agents[agent_id]

                # Only remove if truly idle
                if agent.current_load == 0.0 and agent.state == AgentState.IDLE:
                    # Destroy agent
                    await self.agent_factory.destroy_agent(agent_id)
                    del self.active_agents[agent_id]

                    self.performance_metrics["agents_destroyed"] += 1
                    self.logger.info(f"Removed idle agent {agent_id}")
                    return True

            return False

        except Exception as e:
            self.logger.error(f"Agent removal failed: {e}")
            return False

    def get_system_stats(self) -> Dict[str, Any]:
        """Get comprehensive system statistics"""
        current_time = datetime.now()

        # Agent statistics
        agent_stats = defaultdict(int)
        state_stats = defaultdict(int)
        load_distribution = []

        for agent in self.active_agents.values():
            agent_stats[agent.agent_type.value] += 1
            state_stats[agent.state.value] += 1
            load_distribution.append(agent.current_load)

        # Performance statistics
        recent_assignments = self.assignment_history[-100:]  # Last 100
        if recent_assignments:
            success_rate = sum(a["success"] for a in recent_assignments) / len(
                recent_assignments
            )
        else:
            success_rate = 0.0

        return {
            "timestamp": current_time.isoformat(),
            "agents": {
                "total": len(self.active_agents),
                "by_type": dict(agent_stats),
                "by_state": dict(state_stats),
            },
            "performance": {
                "success_rate": success_rate,
                "average_selection_time": self.performance_metrics[
                    "average_selection_time"
                ],
                "load_balance_score": self.performance_metrics["load_balance_score"],
                "total_selections": self.performance_metrics["total_selections"],
                "agents_created": self.performance_metrics["agents_created"],
                "agents_destroyed": self.performance_metrics["agents_destroyed"],
            },
            "load_distribution": {
                "average": (
                    sum(load_distribution) / len(load_distribution)
                    if load_distribution
                    else 0.0
                ),
                "maximum": max(load_distribution) if load_distribution else 0.0,
                "minimum": min(load_distribution) if load_distribution else 0.0,
            },
            "configuration": {
                "selection_strategy": self.config["selection_strategy"],
                "auto_scaling_enabled": self.config["auto_scaling_enabled"],
                "max_agents_per_type": self.config["max_agents_per_type"],
                "tu_agent_oversight": self.config["tu_agent_approval_required"],
            },
            "tu_agent_oversight": {
                "approvals": self.performance_metrics["tu_agent_approvals"],
                "rejections": self.performance_metrics["tu_agent_rejections"],
            },
        }

    async def shutdown(self):
        """Shutdown dynamic agent selection system"""
        self.logger.info("Shutting down dynamic agent selection system")

        # Cancel background tasks
        for task in self._selection_tasks:
            task.cancel()

        # Wait for tasks to complete
        if self._selection_tasks:
            await asyncio.gather(*self._selection_tasks, return_exceptions=True)

        # Cleanup agents
        for agent_id in list(self.active_agents.keys()):
            await self.agent_factory.destroy_agent(agent_id)

        self.active_agents.clear()

        self.logger.info("Dynamic agent selection system shutdown complete")


# Factory function for creating production agent selection system
def create_production_agent_selection_system() -> DynamicAgentSelectionSystem:
    """Create production agent selection system with optimal configuration"""
    factory = StandardAgentFactory()
    system = DynamicAgentSelectionSystem(factory)

    # Configure for production
    system.config.update(
        {
            "auto_scaling_enabled": True,
            "max_agents_per_type": 15,
            "min_agents_per_type": 2,
            "load_threshold_scale_up": 0.75,
            "load_threshold_scale_down": 0.25,
            "performance_learning_enabled": True,
            "tu_agent_approval_required": True,
            "selection_strategy": "hybrid",
        }
    )

    return system


# Example usage and integration
async def example_usage():
    """Example usage of the dynamic agent selection system"""
    selection_system = create_production_agent_selection_system()

    # Create some initial agents
    supervisor_profile = await selection_system.agent_factory.create_agent(
        agent_type=AgentType.SUPERVISOR,
        capabilities=["coordination", "monitoring", "decision_making"],
        resource_limits={
            ResourceType.CPU: 0.5,
            ResourceType.MEMORY: 0.6,
            ResourceType.NETWORK: 0.3,
        },
    )

    if supervisor_profile:
        await selection_system.register_agent(supervisor_profile)

    # Create task requirements
    task_req1 = TaskRequirement(
        task_id="task_001",
        task_type="workflow_coordination",
        complexity=TaskComplexity.MODERATE,
        required_capabilities=["coordination", "monitoring"],
        resource_limits={ResourceType.CPU: 0.2, ResourceType.MEMORY: 0.3},
        priority=3,
        deadline=datetime.now() + timedelta(hours=1),
        estimated_duration=30.0,
        dependencies=[],
        security_level="standard",
    )

    task_req2 = TaskRequirement(
        task_id="task_002",
        task_type="data_analysis",
        complexity=TaskComplexity.COMPLEX,
        required_capabilities=["data_analysis", "pattern_recognition"],
        resource_limits={ResourceType.CPU: 0.6, ResourceType.MEMORY: 0.8},
        priority=4,
        deadline=datetime.now() + timedelta(hours=2),
        estimated_duration=60.0,
        dependencies=[],
        security_level="high",
    )

    # Select agents for tasks
    selected_agent1 = await selection_system.select_agent(task_req1, "hybrid")
    print(
        f"Selected agent for task 1: {selected_agent1.agent_id if selected_agent1 else 'None'}"
    )

    selected_agent2 = await selection_system.select_agent(task_req2, "capability_based")
    print(
        f"Selected agent for task 2: {selected_agent2.agent_id if selected_agent2 else 'None'}"
    )

    # Get system statistics
    stats = selection_system.get_system_stats()
    print("System Statistics:")
    print(json.dumps(stats, indent=2, default=str))

    # Wait for background processing
    await asyncio.sleep(5)

    # Shutdown
    await selection_system.shutdown()


if __name__ == "__main__":
    asyncio.run(example_usage())
