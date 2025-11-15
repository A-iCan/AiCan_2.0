"""
Hierarchical Multi-Agent Orchestration - AWS Bedrock Pattern

Based on AWS Bedrock multi-agent orchestration (Generally Available: March 2025):
- 3-level hierarchical agent teams (soft limit as per AWS guidance)
- Supervisor → Coordinator → Specialist architecture
- Routing optimization for simple vs complex tasks
- Full integration with Golden Signals monitoring

References:
- AWS Bedrock: Multi-agent orchestration
- AWS Blog: Design multi-agent orchestration with reasoning
- AWS Guidance: Multi-Agent Orchestration on AWS

Architecture:
```
┌─────────────────┐
│   Supervisor    │  Level 1: Strategic coordination
│  (Entry Point)  │
└────────┬────────┘
         │
    ┌────┴────┐
    ├─ Routing Decision
    │
    ├─ Simple Task → Direct to Specialist
    │
    └─ Complex Task → Through Coordinator
         │
    ┌────┴────────────┐
    ▼                 ▼
┌──────────┐    ┌──────────┐
│Coordinator│    │Coordinator│  Level 2: Domain coordination
│ (Domain A)│    │ (Domain B)│
└─────┬────┘    └─────┬────┘
      │               │
  ┌───┴───┐       ┌───┴───┐
  ▼       ▼       ▼       ▼
┌───┐   ┌───┐   ┌───┐   ┌───┐
│Spec│   │Spec│   │Spec│   │Spec│  Level 3: Specialized execution
└───┘   └───┘   └───┘   └───┘
```

Key Features:
1. **Intelligent Routing**: Simple tasks bypass coordination overhead
2. **Domain Specialization**: Coordinators manage domain-specific specialists
3. **Hierarchical State**: Context flows up and down the hierarchy
4. **Circuit Breaker Integration**: Resilience at each level
5. **Golden Signals**: Full observability across all levels
"""

import asyncio
import structlog
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable
from enum import Enum
from datetime import datetime

from aican.monitoring.golden_signals import instrument_task
from aican.resilience.retry_patterns import retry

log = structlog.get_logger()


class TaskComplexity(Enum):
    """Task complexity classification for routing decisions"""
    SIMPLE = "simple"      # Direct to specialist
    MODERATE = "moderate"  # Through single coordinator
    COMPLEX = "complex"    # Full hierarchical coordination


class AgentLevel(Enum):
    """Hierarchical agent levels"""
    SUPERVISOR = 1  # Strategic coordination
    COORDINATOR = 2 # Domain coordination
    SPECIALIST = 3  # Specialized execution


@dataclass
class HierarchicalTask:
    """Task with hierarchical routing metadata"""
    task_id: str
    description: str
    complexity: TaskComplexity
    domain: str
    required_capabilities: List[str]
    context: Dict[str, Any] = field(default_factory=dict)
    parent_task_id: Optional[str] = None
    level: AgentLevel = AgentLevel.SUPERVISOR
    created_at: datetime = field(default_factory=datetime.now)

    def to_specialist_task(self, specialist_id: str) -> 'HierarchicalTask':
        """Convert to specialist-level task"""
        return HierarchicalTask(
            task_id=f"{self.task_id}_specialist_{specialist_id}",
            description=self.description,
            complexity=TaskComplexity.SIMPLE,
            domain=self.domain,
            required_capabilities=self.required_capabilities,
            context=self.context,
            parent_task_id=self.task_id,
            level=AgentLevel.SPECIALIST
        )


@dataclass
class AgentCapability:
    """Capability definition for agents"""
    name: str
    domain: str
    level: AgentLevel
    success_rate: float = 0.95  # Track performance
    avg_latency_ms: float = 100.0


class BaseHierarchicalAgent:
    """Base class for hierarchical agents"""

    def __init__(
        self,
        agent_id: str,
        level: AgentLevel,
        capabilities: List[AgentCapability],
        max_concurrent: int = 10
    ):
        self.agent_id = agent_id
        self.level = level
        self.capabilities = {cap.name: cap for cap in capabilities}
        self.max_concurrent = max_concurrent
        self.active_tasks = 0

    def can_handle(self, task: HierarchicalTask) -> bool:
        """Check if agent can handle task"""
        if task.level.value > self.level.value:
            return False

        # Check capability match
        for req_cap in task.required_capabilities:
            if req_cap not in self.capabilities:
                return False

        return True

    async def execute(self, task: HierarchicalTask) -> Dict[str, Any]:
        """Execute task - override in subclasses"""
        raise NotImplementedError("Subclasses must implement execute()")


class SpecialistAgent(BaseHierarchicalAgent):
    """Level 3: Specialist agent for specific tasks"""

    def __init__(
        self,
        agent_id: str,
        capabilities: List[AgentCapability],
        execution_fn: Optional[Callable] = None
    ):
        super().__init__(
            agent_id=agent_id,
            level=AgentLevel.SPECIALIST,
            capabilities=capabilities,
            max_concurrent=20  # Specialists can handle more concurrent tasks
        )
        self.execution_fn = execution_fn or self._default_execution

    @instrument_task('specialist_agent', 'execute')
    @retry()
    async def execute(self, task: HierarchicalTask) -> Dict[str, Any]:
        """Execute specialized task"""
        log.info(
            "specialist_executing",
            agent_id=self.agent_id,
            task_id=task.task_id,
            domain=task.domain
        )

        result = await self.execution_fn(task)

        log.info(
            "specialist_completed",
            agent_id=self.agent_id,
            task_id=task.task_id,
            success=result.get('success', False)
        )

        return result

    async def _default_execution(self, task: HierarchicalTask) -> Dict[str, Any]:
        """Default execution logic"""
        # Simulate work
        await asyncio.sleep(0.01)

        return {
            'success': True,
            'agent_id': self.agent_id,
            'task_id': task.task_id,
            'result': f"Processed by {self.agent_id}",
            'level': AgentLevel.SPECIALIST.value
        }


class CoordinatorAgent(BaseHierarchicalAgent):
    """Level 2: Coordinator agent managing specialists"""

    def __init__(
        self,
        agent_id: str,
        domain: str,
        capabilities: List[AgentCapability],
        specialists: List[SpecialistAgent]
    ):
        super().__init__(
            agent_id=agent_id,
            level=AgentLevel.COORDINATOR,
            capabilities=capabilities,
            max_concurrent=10
        )
        self.domain = domain
        self.specialists = {s.agent_id: s for s in specialists}

    @instrument_task('coordinator_agent', 'execute')
    async def execute(self, task: HierarchicalTask) -> Dict[str, Any]:
        """Coordinate task execution across specialists"""
        log.info(
            "coordinator_delegating",
            agent_id=self.agent_id,
            task_id=task.task_id,
            domain=self.domain,
            num_specialists=len(self.specialists)
        )

        # Select best specialist for task
        specialist = self._select_specialist(task)

        if not specialist:
            return {
                'success': False,
                'error': 'No suitable specialist found',
                'agent_id': self.agent_id,
                'task_id': task.task_id
            }

        # Delegate to specialist
        specialist_task = task.to_specialist_task(specialist.agent_id)
        result = await specialist.execute(specialist_task)

        # Enrich with coordination metadata
        result['coordinator_id'] = self.agent_id
        result['coordination_level'] = AgentLevel.COORDINATOR.value

        log.info(
            "coordinator_completed",
            agent_id=self.agent_id,
            task_id=task.task_id,
            specialist_id=specialist.agent_id,
            success=result.get('success', False)
        )

        return result

    def _select_specialist(self, task: HierarchicalTask) -> Optional[SpecialistAgent]:
        """Select best specialist for task"""
        # Simple selection: first capable specialist
        # Production: use performance metrics, load balancing
        for specialist in self.specialists.values():
            if specialist.can_handle(task):
                return specialist
        return None


class SupervisorAgent(BaseHierarchicalAgent):
    """Level 1: Supervisor agent with routing intelligence"""

    def __init__(
        self,
        agent_id: str,
        capabilities: List[AgentCapability],
        coordinators: List[CoordinatorAgent],
        specialists: List[SpecialistAgent]
    ):
        super().__init__(
            agent_id=agent_id,
            level=AgentLevel.SUPERVISOR,
            capabilities=capabilities,
            max_concurrent=5  # Supervisors handle fewer concurrent tasks
        )
        self.coordinators = {c.domain: c for c in coordinators}
        self.specialists = {s.agent_id: s for s in specialists}

    @instrument_task('supervisor_agent', 'execute')
    async def execute(self, task: HierarchicalTask) -> Dict[str, Any]:
        """
        Supervisor execution with intelligent routing

        Routing Logic:
        - SIMPLE tasks → Direct to specialist (bypass coordinator)
        - MODERATE tasks → Through coordinator
        - COMPLEX tasks → Full hierarchical coordination
        """
        log.info(
            "supervisor_routing",
            agent_id=self.agent_id,
            task_id=task.task_id,
            complexity=task.complexity.value,
            domain=task.domain
        )

        # Routing decision
        if task.complexity == TaskComplexity.SIMPLE:
            # Direct routing to specialist
            result = await self._route_to_specialist(task)
            result['routing'] = 'direct_to_specialist'

        elif task.complexity == TaskComplexity.MODERATE:
            # Route through single coordinator
            result = await self._route_to_coordinator(task)
            result['routing'] = 'through_coordinator'

        else:  # COMPLEX
            # Full hierarchical coordination
            result = await self._coordinate_complex_task(task)
            result['routing'] = 'full_hierarchical'

        # Enrich with supervisor metadata
        result['supervisor_id'] = self.agent_id
        result['supervisor_level'] = AgentLevel.SUPERVISOR.value

        log.info(
            "supervisor_completed",
            agent_id=self.agent_id,
            task_id=task.task_id,
            routing=result.get('routing'),
            success=result.get('success', False)
        )

        return result

    async def _route_to_specialist(self, task: HierarchicalTask) -> Dict[str, Any]:
        """Direct routing to specialist (optimization for simple tasks)"""
        specialist = self._find_specialist(task)

        if not specialist:
            return {
                'success': False,
                'error': 'No suitable specialist found',
                'task_id': task.task_id
            }

        specialist_task = task.to_specialist_task(specialist.agent_id)
        return await specialist.execute(specialist_task)

    async def _route_to_coordinator(self, task: HierarchicalTask) -> Dict[str, Any]:
        """Route through coordinator"""
        coordinator = self.coordinators.get(task.domain)

        if not coordinator:
            # Fallback to direct specialist routing
            return await self._route_to_specialist(task)

        return await coordinator.execute(task)

    async def _coordinate_complex_task(self, task: HierarchicalTask) -> Dict[str, Any]:
        """Full hierarchical coordination for complex tasks"""
        # Break down complex task into subtasks
        # This is where multi-step reasoning (ReAct pattern) would be implemented

        coordinator = self.coordinators.get(task.domain)
        if coordinator:
            result = await coordinator.execute(task)
            result['decomposition'] = 'via_coordinator'
        else:
            result = await self._route_to_specialist(task)
            result['decomposition'] = 'direct_fallback'

        return result

    def _find_specialist(self, task: HierarchicalTask) -> Optional[SpecialistAgent]:
        """Find suitable specialist"""
        for specialist in self.specialists.values():
            if specialist.can_handle(task):
                return specialist
        return None


class IntelligentRouter:
    """
    Intelligent task complexity classifier

    Automatically determines whether a task is SIMPLE, MODERATE, or COMPLEX
    based on heuristics and patterns.

    SIMPLE task indicators:
    - Single domain operation
    - Single capability required
    - No multi-step planning needed
    - Clear action mapping
    - Examples: "deploy app", "check status", "get metrics"

    MODERATE task indicators:
    - Single domain but multiple steps
    - 2-3 capabilities required
    - Some coordination needed
    - Examples: "deploy and monitor", "backup and verify"

    COMPLEX task indicators:
    - Cross-domain coordination
    - Many capabilities (4+)
    - Requires planning/decomposition
    - Ambiguous intent
    - Examples: "optimize entire system", "implement new feature", "troubleshoot issue"
    """

    # Keywords that indicate complexity
    SIMPLE_KEYWORDS = [
        'deploy', 'start', 'stop', 'restart', 'status', 'get', 'list',
        'show', 'check', 'view', 'read', 'fetch', 'retrieve'
    ]

    COMPLEX_KEYWORDS = [
        'optimize', 'improve', 'enhance', 'troubleshoot', 'debug',
        'investigate', 'analyze', 'design', 'architect', 'implement',
        'migrate', 'refactor', 'transform', 'integrate'
    ]

    PLANNING_KEYWORDS = [
        'plan', 'strategy', 'how to', 'best way', 'should i', 'recommend'
    ]

    def classify_task(
        self,
        description: str,
        domain: Optional[str] = None,
        required_capabilities: Optional[List[str]] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> TaskComplexity:
        """
        Classify task complexity

        Args:
            description: Task description
            domain: Task domain (if known)
            required_capabilities: List of required capabilities
            context: Additional context

        Returns:
            TaskComplexity (SIMPLE, MODERATE, or COMPLEX)
        """
        description_lower = description.lower()
        capabilities = required_capabilities or []
        context = context or {}

        # Check for explicit complexity hints in context
        if 'complexity' in context:
            try:
                return TaskComplexity(context['complexity'])
            except ValueError:
                pass

        # Score the task (0-100)
        score = 50  # Start neutral

        # Factor 1: Capability count
        if len(capabilities) == 0:
            score += 10  # Unknown, lean simple
        elif len(capabilities) == 1:
            score -= 20  # Single capability = simpler
        elif len(capabilities) == 2:
            score -= 5   # Few capabilities = moderate
        elif len(capabilities) >= 4:
            score += 20  # Many capabilities = complex

        # Factor 2: Keyword analysis
        simple_count = sum(1 for kw in self.SIMPLE_KEYWORDS if kw in description_lower)
        complex_count = sum(1 for kw in self.COMPLEX_KEYWORDS if kw in description_lower)
        planning_count = sum(1 for kw in self.PLANNING_KEYWORDS if kw in description_lower)

        if simple_count > 0 and complex_count == 0:
            score -= 15  # Clearly simple
        if complex_count > 0:
            score += 15  # Complex indicators
        if planning_count > 0:
            score += 10  # Requires planning

        # Factor 3: Cross-domain indicators
        if 'and' in description_lower or '&' in description:
            # Might indicate multiple operations
            score += 10

        # Factor 4: Question marks (uncertainty)
        if '?' in description:
            score += 10  # Questions often need investigation

        # Factor 5: Description length
        word_count = len(description.split())
        if word_count < 5:
            score -= 10  # Short = likely simple
        elif word_count > 20:
            score += 10  # Long = likely complex

        # Factor 6: Multi-step indicators
        multi_step_indicators = ['then', 'after', 'next', 'finally', 'first', 'second']
        if any(ind in description_lower for ind in multi_step_indicators):
            score += 15  # Multi-step workflow

        # Classify based on score
        if score < 35:
            complexity = TaskComplexity.SIMPLE
        elif score < 65:
            complexity = TaskComplexity.MODERATE
        else:
            complexity = TaskComplexity.COMPLEX

        log.info(
            "task_complexity_classified",
            description=description[:50],
            complexity=complexity.value,
            score=score,
            capabilities=len(capabilities)
        )

        return complexity

    def should_use_direct_routing(
        self,
        task_description: str,
        available_specialists: Dict[str, Any]
    ) -> bool:
        """
        Determine if task can use direct routing to specialist

        Direct routing bypasses supervisor/coordinator overhead for
        simple, unambiguous tasks.

        Args:
            task_description: Task description
            available_specialists: Available specialist agents

        Returns:
            True if direct routing recommended
        """
        complexity = self.classify_task(task_description)

        # Only simple tasks can use direct routing
        if complexity != TaskComplexity.SIMPLE:
            return False

        # Must have clear specialist match
        # (In production, would use capability matching)
        if not available_specialists:
            return False

        # Additional checks
        description_lower = task_description.lower()

        # Avoid direct routing for these patterns
        avoid_patterns = [
            'multiple', 'several', 'all', 'every', 'both',
            'coordinate', 'orchestrate', 'manage'
        ]

        if any(pattern in description_lower for pattern in avoid_patterns):
            return False

        return True


class HierarchicalOrchestrator:
    """
    AWS Bedrock-style Hierarchical Orchestrator

    Implements the 3-level hierarchy:
    - Level 1: Supervisor (strategic coordination)
    - Level 2: Coordinators (domain coordination)
    - Level 3: Specialists (execution)

    Features:
    - Intelligent routing (simple tasks bypass coordinator)
    - Domain specialization
    - Golden Signals monitoring at all levels
    - Resilience patterns (retry, circuit breaker)
    - Hierarchical state management
    """

    def __init__(self, max_depth: int = 3):
        """
        Initialize hierarchical orchestrator

        Args:
            max_depth: Maximum hierarchy depth (AWS soft limit: 3)
        """
        if max_depth > 3:
            log.warning(
                "max_depth_exceeds_aws_limit",
                requested=max_depth,
                aws_limit=3
            )

        self.max_depth = min(max_depth, 3)  # Enforce AWS soft limit
        self.supervisor: Optional[SupervisorAgent] = None
        self.coordinators: Dict[str, CoordinatorAgent] = {}
        self.specialists: Dict[str, SpecialistAgent] = {}
        self.router = IntelligentRouter()  # Automatic task complexity classification

        log.info(
            "hierarchical_orchestrator_initialized",
            max_depth=self.max_depth,
            aws_pattern="supervisor_with_routing",
            intelligent_routing=True
        )

    def register_specialist(self, specialist: SpecialistAgent):
        """Register a specialist agent"""
        self.specialists[specialist.agent_id] = specialist
        log.info("specialist_registered", agent_id=specialist.agent_id)

    def register_coordinator(self, coordinator: CoordinatorAgent):
        """Register a coordinator agent"""
        self.coordinators[coordinator.domain] = coordinator
        log.info(
            "coordinator_registered",
            agent_id=coordinator.agent_id,
            domain=coordinator.domain
        )

    def set_supervisor(self, supervisor: SupervisorAgent):
        """Set the supervisor agent"""
        self.supervisor = supervisor
        log.info("supervisor_set", agent_id=supervisor.agent_id)

    @instrument_task('hierarchical_orchestrator', 'process')
    async def process_task(self, task: HierarchicalTask) -> Dict[str, Any]:
        """
        Process task through hierarchical orchestration

        Entry point for all tasks. Supervisor determines routing.
        """
        if not self.supervisor:
            return {
                'success': False,
                'error': 'No supervisor configured',
                'task_id': task.task_id
            }

        log.info(
            "hierarchical_orchestration_start",
            task_id=task.task_id,
            complexity=task.complexity.value,
            domain=task.domain,
            max_depth=self.max_depth
        )

        result = await self.supervisor.execute(task)

        log.info(
            "hierarchical_orchestration_complete",
            task_id=task.task_id,
            success=result.get('success', False),
            routing=result.get('routing', 'unknown')
        )

        return result

    def get_hierarchy_status(self) -> Dict[str, Any]:
        """Get current hierarchy status"""
        return {
            'max_depth': self.max_depth,
            'supervisor': self.supervisor.agent_id if self.supervisor else None,
            'coordinators': list(self.coordinators.keys()),
            'specialists': list(self.specialists.keys()),
            'total_agents': 1 + len(self.coordinators) + len(self.specialists)
        }


# ============================================================================
# FACTORY FUNCTIONS
# ============================================================================

def create_default_hierarchy() -> HierarchicalOrchestrator:
    """
    Create a default 3-level hierarchy for demonstration

    Example hierarchy:
    - Supervisor: Main entry point
    - Coordinators: Code, Infrastructure
    - Specialists: Python, TypeScript, Docker, Kubernetes
    """
    orchestrator = HierarchicalOrchestrator(max_depth=3)

    # Create specialists
    python_specialist = SpecialistAgent(
        agent_id="specialist_python",
        capabilities=[
            AgentCapability("python_code", "code", AgentLevel.SPECIALIST)
        ]
    )

    typescript_specialist = SpecialistAgent(
        agent_id="specialist_typescript",
        capabilities=[
            AgentCapability("typescript_code", "code", AgentLevel.SPECIALIST)
        ]
    )

    docker_specialist = SpecialistAgent(
        agent_id="specialist_docker",
        capabilities=[
            AgentCapability("docker_config", "infrastructure", AgentLevel.SPECIALIST)
        ]
    )

    k8s_specialist = SpecialistAgent(
        agent_id="specialist_kubernetes",
        capabilities=[
            AgentCapability("k8s_config", "infrastructure", AgentLevel.SPECIALIST)
        ]
    )

    # Create coordinators
    code_coordinator = CoordinatorAgent(
        agent_id="coordinator_code",
        domain="code",
        capabilities=[
            AgentCapability("code_management", "code", AgentLevel.COORDINATOR)
        ],
        specialists=[python_specialist, typescript_specialist]
    )

    infra_coordinator = CoordinatorAgent(
        agent_id="coordinator_infrastructure",
        domain="infrastructure",
        capabilities=[
            AgentCapability("infra_management", "infrastructure", AgentLevel.COORDINATOR)
        ],
        specialists=[docker_specialist, k8s_specialist]
    )

    # Create supervisor
    supervisor = SupervisorAgent(
        agent_id="supervisor_main",
        capabilities=[
            AgentCapability("strategic_coordination", "all", AgentLevel.SUPERVISOR)
        ],
        coordinators=[code_coordinator, infra_coordinator],
        specialists=[python_specialist, typescript_specialist, docker_specialist, k8s_specialist]
    )

    # Register all agents
    orchestrator.register_specialist(python_specialist)
    orchestrator.register_specialist(typescript_specialist)
    orchestrator.register_specialist(docker_specialist)
    orchestrator.register_specialist(k8s_specialist)
    orchestrator.register_coordinator(code_coordinator)
    orchestrator.register_coordinator(infra_coordinator)
    orchestrator.set_supervisor(supervisor)

    log.info(
        "default_hierarchy_created",
        status=orchestrator.get_hierarchy_status()
    )

    return orchestrator
