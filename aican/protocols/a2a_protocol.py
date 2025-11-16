"""Agent-to-Agent (A2A) Protocol Implementation.

Based on industry standards from:
- Salesforce Agentforce
- Google Vertex AI
- AWS Bedrock
- Microsoft Copilot Studio

Reference: ENTERPRISE_AI_BEST_PRACTICES_2025.md § 1.2
"""

from typing import Protocol, Any, Callable, Optional
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import uuid


class AgentCapability(Enum):
    """Standard agent capabilities."""

    CODE_GENERATION = "code_generation"
    CODE_REVIEW = "code_review"
    DEPLOYMENT = "deployment"
    MONITORING = "monitoring"
    BUSINESS_LOGIC = "business_logic"
    DATA_ANALYSIS = "data_analysis"
    COMMUNICATION = "communication"
    ORCHESTRATION = "orchestration"


@dataclass
class AgentMetadata:
    """Agent registration metadata."""

    agent_id: str
    name: str
    capabilities: list[AgentCapability]
    endpoint: str
    version: str
    status: str = "available"  # available, busy, offline
    max_concurrent_tasks: int = 5
    average_latency_ms: float = 0.0
    success_rate: float = 1.0
    registered_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class A2AMessage:
    """Agent-to-Agent protocol standard message.

    Compliant with industry A2A standards.
    """

    message_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    sender_id: str = ""
    recipient_id: str = ""
    task_description: str = ""
    capabilities_required: list[AgentCapability] = field(default_factory=list)
    context: dict[str, Any] = field(default_factory=dict)
    priority: int = 5  # 0-10, 10 = highest
    correlation_id: str = ""
    timestamp: datetime = field(default_factory=datetime.utcnow)
    timeout_seconds: int = 300
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class A2AResponse:
    """Response from A2A message."""

    message_id: str
    original_message_id: str
    sender_id: str
    status: str  # success, error, partial, pending
    result: Any = None
    error: Optional[str] = None
    duration_ms: float = 0.0
    timestamp: datetime = field(default_factory=datetime.utcnow)
    metadata: dict[str, Any] = field(default_factory=dict)


class A2AProtocol(Protocol):
    """Agent-to-Agent protocol interface.

    Enables inter-agent communication following industry standards.
    """

    async def discover_agents(
        self,
        capability: AgentCapability,
        filters: Optional[dict] = None
    ) -> list[AgentMetadata]:
        """Discover agents with specific capability.

        Args:
            capability: Required agent capability
            filters: Additional filter criteria

        Returns:
            List of agents matching criteria
        """
        ...

    async def delegate_task(
        self,
        message: A2AMessage
    ) -> A2AResponse:
        """Delegate task to another agent via A2A.

        Args:
            message: A2A message with task details

        Returns:
            Response from target agent
        """
        ...

    async def subscribe_to_events(
        self,
        event_types: list[str],
        callback: Callable[[dict], None]
    ) -> str:
        """Subscribe to agent events.

        Args:
            event_types: List of event types to subscribe to
            callback: Callback function for events

        Returns:
            Subscription ID
        """
        ...

    async def publish_event(
        self,
        event_type: str,
        payload: dict
    ) -> None:
        """Publish event to subscribers.

        Args:
            event_type: Type of event
            payload: Event data
        """
        ...


class AgentRegistry:
    """Centralized agent discovery and registration.

    Implements service discovery pattern used by top platforms.
    """

    def __init__(self):
        self._agents: dict[str, AgentMetadata] = {}
        self._capability_index: dict[AgentCapability, set[str]] = {
            cap: set() for cap in AgentCapability
        }
        self._subscribers: dict[str, list[Callable]] = {}

    def register_agent(
        self,
        agent_id: str,
        capabilities: list[AgentCapability],
        endpoint: str,
        metadata: AgentMetadata
    ) -> None:
        """Register agent for A2A discovery.

        Args:
            agent_id: Unique agent identifier
            capabilities: List of agent capabilities
            endpoint: Agent endpoint URL
            metadata: Additional agent metadata
        """
        self._agents[agent_id] = metadata

        # Index by capabilities for fast lookup
        for capability in capabilities:
            self._capability_index[capability].add(agent_id)

    def deregister_agent(self, agent_id: str) -> None:
        """Remove agent from registry.

        Args:
            agent_id: Agent to deregister
        """
        if agent_id in self._agents:
            metadata = self._agents[agent_id]
            for capability in metadata.capabilities:
                self._capability_index[capability].discard(agent_id)
            del self._agents[agent_id]

    def find_agents(
        self,
        capability: AgentCapability,
        filters: Optional[dict] = None
    ) -> list[AgentMetadata]:
        """Find agents by capability with optional filters.

        Args:
            capability: Required capability
            filters: Additional filter criteria (status, min_success_rate, etc.)

        Returns:
            List of matching agents sorted by suitability
        """
        agent_ids = self._capability_index.get(capability, set())
        candidates = [self._agents[aid] for aid in agent_ids]

        if filters:
            if "status" in filters:
                candidates = [a for a in candidates if a.status == filters["status"]]
            if "min_success_rate" in filters:
                candidates = [
                    a for a in candidates
                    if a.success_rate >= filters["min_success_rate"]
                ]

        # Sort by success rate and latency
        candidates.sort(
            key=lambda a: (a.success_rate, -a.average_latency_ms),
            reverse=True
        )

        return candidates

    def get_agent(self, agent_id: str) -> Optional[AgentMetadata]:
        """Get agent metadata by ID.

        Args:
            agent_id: Agent identifier

        Returns:
            Agent metadata or None if not found
        """
        return self._agents.get(agent_id)

    def update_agent_metrics(
        self,
        agent_id: str,
        success_rate: Optional[float] = None,
        average_latency_ms: Optional[float] = None,
        status: Optional[str] = None
    ) -> None:
        """Update agent performance metrics.

        Args:
            agent_id: Agent to update
            success_rate: New success rate (0.0-1.0)
            average_latency_ms: New average latency
            status: New status
        """
        if agent_id not in self._agents:
            return

        agent = self._agents[agent_id]
        if success_rate is not None:
            agent.success_rate = success_rate
        if average_latency_ms is not None:
            agent.average_latency_ms = average_latency_ms
        if status is not None:
            agent.status = status
