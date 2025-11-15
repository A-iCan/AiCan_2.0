"""
AiCan Agent-to-Agent (A2A) Protocol

Standardized communication protocol for multi-agent systems.

Inspired by:
- AWS Bedrock Agent-to-Agent Protocol (GA March 2025)
- Microsoft Azure AI Foundry A2A Protocol
- OpenAI Swarm (agent handoffs)

Features:
- Framework-agnostic communication
- Model-agnostic (GPT-4, Claude, Gemini, Llama, etc.)
- Parallel agent communication
- Request-response pattern
- Broadcast capabilities
- Capability-based routing
"""

import uuid
import asyncio
import structlog
from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional, Callable, Set
from datetime import datetime
from enum import Enum
import json

log = structlog.get_logger()


class MessageType(Enum):
    """A2A message types"""
    REQUEST = "request"
    RESPONSE = "response"
    BROADCAST = "broadcast"
    COLLABORATION_REQUEST = "collaboration_request"
    HANDOFF = "handoff"
    ERROR = "error"


class MessagePriority(Enum):
    """Message priority levels"""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


@dataclass
class AgentCapability:
    """Agent capability descriptor"""
    name: str
    description: str
    parameters: Dict[str, Any] = field(default_factory=dict)
    version: str = "1.0.0"


@dataclass
class AgentMetadata:
    """Agent metadata for A2A protocol"""
    agent_id: str
    agent_type: str  # "supervisor", "coordinator", "specialist", "tool"
    capabilities: List[AgentCapability] = field(default_factory=list)
    model: Optional[str] = None  # "gpt-4", "claude-3-5", "gemini-pro", etc.
    framework: Optional[str] = None  # "langchain", "autogen", "crewai", "aican"
    version: str = "1.0.0"
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class A2AMessage:
    """
    Agent-to-Agent message

    Standard format for all inter-agent communication
    """
    message_id: str
    message_type: MessageType
    from_agent: str
    to_agent: Optional[str] = None  # None for broadcast
    content: Any = None
    context: Dict[str, Any] = field(default_factory=dict)
    priority: MessagePriority = MessagePriority.NORMAL
    timestamp: datetime = field(default_factory=datetime.now)
    correlation_id: Optional[str] = None  # For request-response correlation
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            "message_id": self.message_id,
            "message_type": self.message_type.value,
            "from_agent": self.from_agent,
            "to_agent": self.to_agent,
            "content": self.content,
            "context": self.context,
            "priority": self.priority.value,
            "timestamp": self.timestamp.isoformat(),
            "correlation_id": self.correlation_id,
            "metadata": self.metadata
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "A2AMessage":
        """Create from dictionary"""
        return cls(
            message_id=data["message_id"],
            message_type=MessageType(data["message_type"]),
            from_agent=data["from_agent"],
            to_agent=data.get("to_agent"),
            content=data.get("content"),
            context=data.get("context", {}),
            priority=MessagePriority(data.get("priority", "normal")),
            timestamp=datetime.fromisoformat(data["timestamp"]),
            correlation_id=data.get("correlation_id"),
            metadata=data.get("metadata", {})
        )


@dataclass
class A2AResponse:
    """Agent response to A2A message"""
    message_id: str
    correlation_id: str  # Original request message_id
    from_agent: str
    success: bool
    result: Any = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)


class AgentRegistry:
    """
    Agent registry for A2A protocol

    Maintains registry of all agents and their capabilities
    """

    def __init__(self):
        self.agents: Dict[str, AgentMetadata] = {}
        self.capability_index: Dict[str, Set[str]] = {}  # capability_name -> set of agent_ids
        log.info("agent_registry_initialized")

    def register(self, agent_metadata: AgentMetadata):
        """
        Register agent with A2A protocol

        Args:
            agent_metadata: Agent metadata including capabilities
        """
        agent_id = agent_metadata.agent_id

        # Register agent
        self.agents[agent_id] = agent_metadata

        # Index capabilities
        for capability in agent_metadata.capabilities:
            if capability.name not in self.capability_index:
                self.capability_index[capability.name] = set()
            self.capability_index[capability.name].add(agent_id)

        log.info(
            "agent_registered",
            agent_id=agent_id,
            agent_type=agent_metadata.agent_type,
            capabilities=[c.name for c in agent_metadata.capabilities]
        )

    def unregister(self, agent_id: str):
        """Unregister agent from A2A protocol"""
        if agent_id not in self.agents:
            return

        # Remove from capability index
        agent_metadata = self.agents[agent_id]
        for capability in agent_metadata.capabilities:
            if capability.name in self.capability_index:
                self.capability_index[capability.name].discard(agent_id)
                if not self.capability_index[capability.name]:
                    del self.capability_index[capability.name]

        # Remove agent
        del self.agents[agent_id]

        log.info("agent_unregistered", agent_id=agent_id)

    def find_by_capability(self, capability_name: str) -> List[AgentMetadata]:
        """
        Find agents by capability

        Args:
            capability_name: Name of required capability

        Returns:
            List of agents with the capability
        """
        agent_ids = self.capability_index.get(capability_name, set())
        return [self.agents[agent_id] for agent_id in agent_ids]

    def find_by_type(self, agent_type: str) -> List[AgentMetadata]:
        """Find agents by type"""
        return [
            metadata for metadata in self.agents.values()
            if metadata.agent_type == agent_type
        ]

    def get_agent(self, agent_id: str) -> Optional[AgentMetadata]:
        """Get agent metadata by ID"""
        return self.agents.get(agent_id)


class A2AProtocol:
    """
    Agent-to-Agent Protocol

    Provides standardized communication between AI agents
    regardless of framework, model, or hosting infrastructure.

    Features:
    - Send/receive messages between agents
    - Broadcast to multiple agents
    - Request specific capabilities
    - Parallel communication
    - Request-response correlation
    """

    def __init__(self, registry: Optional[AgentRegistry] = None):
        self.registry = registry or AgentRegistry()
        self.message_handlers: Dict[str, List[Callable]] = {}  # agent_id -> list of handlers
        self.pending_responses: Dict[str, asyncio.Future] = {}  # correlation_id -> Future
        self.message_queue: asyncio.Queue = asyncio.Queue()

        log.info("a2a_protocol_initialized")

    def register_agent(
        self,
        agent_id: str,
        agent_type: str,
        capabilities: List[AgentCapability],
        message_handler: Callable,
        model: Optional[str] = None,
        framework: Optional[str] = None
    ):
        """
        Register agent with A2A protocol

        Args:
            agent_id: Unique agent identifier
            agent_type: Type of agent (supervisor, coordinator, specialist, tool)
            capabilities: List of agent capabilities
            message_handler: Async function to handle messages
            model: Model name (optional)
            framework: Framework name (optional)
        """
        # Register in registry
        metadata = AgentMetadata(
            agent_id=agent_id,
            agent_type=agent_type,
            capabilities=capabilities,
            model=model,
            framework=framework
        )
        self.registry.register(metadata)

        # Register message handler
        if agent_id not in self.message_handlers:
            self.message_handlers[agent_id] = []
        self.message_handlers[agent_id].append(message_handler)

    async def send_message(
        self,
        from_agent: str,
        to_agent: str,
        content: Any,
        message_type: MessageType = MessageType.REQUEST,
        priority: MessagePriority = MessagePriority.NORMAL,
        context: Optional[Dict[str, Any]] = None,
        wait_for_response: bool = False,
        timeout: float = 30.0
    ) -> Optional[A2AResponse]:
        """
        Send message from one agent to another

        Args:
            from_agent: Sending agent ID
            to_agent: Receiving agent ID
            content: Message content
            message_type: Type of message
            priority: Message priority
            context: Additional context
            wait_for_response: If True, wait for response
            timeout: Response timeout in seconds

        Returns:
            Response if wait_for_response=True, else None
        """
        message = A2AMessage(
            message_id=str(uuid.uuid4()),
            message_type=message_type,
            from_agent=from_agent,
            to_agent=to_agent,
            content=content,
            context=context or {},
            priority=priority,
            correlation_id=str(uuid.uuid4()) if wait_for_response else None
        )

        log.info(
            "a2a_message_sent",
            message_id=message.message_id,
            from_agent=from_agent,
            to_agent=to_agent,
            message_type=message_type.value
        )

        # If waiting for response, create future
        response_future = None
        if wait_for_response and message.correlation_id:
            response_future = asyncio.Future()
            self.pending_responses[message.correlation_id] = response_future

        # Deliver message
        await self._deliver_message(message)

        # Wait for response if requested
        if wait_for_response and response_future:
            try:
                response = await asyncio.wait_for(response_future, timeout=timeout)
                return response
            except asyncio.TimeoutError:
                log.error(
                    "a2a_response_timeout",
                    correlation_id=message.correlation_id,
                    timeout=timeout
                )
                return None
            finally:
                # Clean up
                if message.correlation_id in self.pending_responses:
                    del self.pending_responses[message.correlation_id]

        return None

    async def send_response(
        self,
        from_agent: str,
        correlation_id: str,
        success: bool,
        result: Any = None,
        error: Optional[str] = None
    ):
        """
        Send response to a previous request

        Args:
            from_agent: Responding agent ID
            correlation_id: Original request message ID
            success: Whether request succeeded
            result: Response result
            error: Error message if failed
        """
        response = A2AResponse(
            message_id=str(uuid.uuid4()),
            correlation_id=correlation_id,
            from_agent=from_agent,
            success=success,
            result=result,
            error=error
        )

        log.info(
            "a2a_response_sent",
            correlation_id=correlation_id,
            from_agent=from_agent,
            success=success
        )

        # Resolve pending future if exists
        if correlation_id in self.pending_responses:
            future = self.pending_responses[correlation_id]
            if not future.done():
                future.set_result(response)

    async def broadcast(
        self,
        from_agent: str,
        content: Any,
        filter_criteria: Optional[Dict[str, Any]] = None,
        context: Optional[Dict[str, Any]] = None
    ):
        """
        Broadcast message to multiple agents

        Args:
            from_agent: Broadcasting agent ID
            content: Message content
            filter_criteria: Filter agents (e.g., {"agent_type": "specialist"})
            context: Additional context
        """
        # Get agents matching filter
        if filter_criteria:
            if "agent_type" in filter_criteria:
                agents = self.registry.find_by_type(filter_criteria["agent_type"])
            elif "capability" in filter_criteria:
                agents = self.registry.find_by_capability(filter_criteria["capability"])
            else:
                agents = list(self.registry.agents.values())
        else:
            agents = list(self.registry.agents.values())

        # Exclude sender
        agents = [a for a in agents if a.agent_id != from_agent]

        log.info(
            "a2a_broadcast",
            from_agent=from_agent,
            recipient_count=len(agents)
        )

        # Send to all agents in parallel
        tasks = []
        for agent in agents:
            message = A2AMessage(
                message_id=str(uuid.uuid4()),
                message_type=MessageType.BROADCAST,
                from_agent=from_agent,
                to_agent=agent.agent_id,
                content=content,
                context=context or {}
            )
            tasks.append(self._deliver_message(message))

        await asyncio.gather(*tasks)

    async def request_collaboration(
        self,
        requester_id: str,
        required_capability: str,
        task: Any,
        context: Optional[Dict[str, Any]] = None,
        timeout: float = 30.0
    ) -> Optional[A2AResponse]:
        """
        Request collaboration from agents with specific capability

        Args:
            requester_id: Requesting agent ID
            required_capability: Required capability name
            task: Task to perform
            context: Additional context
            timeout: Response timeout

        Returns:
            Response from first agent to respond
        """
        # Find agents with capability
        agents = self.registry.find_by_capability(required_capability)

        if not agents:
            log.warning(
                "no_agents_with_capability",
                capability=required_capability
            )
            return None

        log.info(
            "collaboration_request",
            requester=requester_id,
            capability=required_capability,
            available_agents=len(agents)
        )

        # Send to first available agent (could be enhanced with load balancing)
        selected_agent = agents[0]

        return await self.send_message(
            from_agent=requester_id,
            to_agent=selected_agent.agent_id,
            content=task,
            message_type=MessageType.COLLABORATION_REQUEST,
            context=context,
            wait_for_response=True,
            timeout=timeout
        )

    async def handoff(
        self,
        from_agent: str,
        to_agent: str,
        task: Any,
        context: Dict[str, Any],
        timeout: float = 30.0
    ) -> Optional[A2AResponse]:
        """
        Hand off task to another agent

        Args:
            from_agent: Agent handing off task
            to_agent: Agent receiving task
            task: Task to hand off
            context: Task context
            timeout: Response timeout

        Returns:
            Response from receiving agent
        """
        log.info(
            "agent_handoff",
            from_agent=from_agent,
            to_agent=to_agent
        )

        return await self.send_message(
            from_agent=from_agent,
            to_agent=to_agent,
            content=task,
            message_type=MessageType.HANDOFF,
            context=context,
            wait_for_response=True,
            timeout=timeout
        )

    async def _deliver_message(self, message: A2AMessage):
        """
        Deliver message to target agent(s)

        Args:
            message: Message to deliver
        """
        if not message.to_agent:
            log.warning("message_no_recipient", message_id=message.message_id)
            return

        # Get handlers for target agent
        handlers = self.message_handlers.get(message.to_agent, [])

        if not handlers:
            log.warning(
                "no_message_handler",
                agent_id=message.to_agent,
                message_id=message.message_id
            )
            return

        # Deliver to all handlers
        for handler in handlers:
            try:
                await handler(message)
            except Exception as e:
                log.error(
                    "message_handler_error",
                    agent_id=message.to_agent,
                    message_id=message.message_id,
                    error=str(e)
                )


# ============================================================================
# EXAMPLE USAGE
# ============================================================================

async def example_usage():
    """Example: How to use the A2A Protocol"""

    print("=" * 60)
    print("Agent-to-Agent Protocol Example")
    print("=" * 60)

    # Initialize A2A protocol
    protocol = A2AProtocol()

    # Define agent capabilities
    deployment_capability = AgentCapability(
        name="deployment",
        description="Deploy applications to cloud",
        parameters={"platforms": ["AWS", "GCP", "Azure"]}
    )

    monitoring_capability = AgentCapability(
        name="monitoring",
        description="Monitor system health",
        parameters={"metrics": ["latency", "errors", "throughput"]}
    )

    # Define message handlers
    async def deployment_agent_handler(message: A2AMessage):
        print(f"\n[Deployment Agent] Received: {message.message_type.value}")
        print(f"  From: {message.from_agent}")
        print(f"  Content: {message.content}")

        # Send response if correlation_id exists
        if message.correlation_id:
            await protocol.send_response(
                from_agent="deployment_agent",
                correlation_id=message.correlation_id,
                success=True,
                result={"status": "deployed", "url": "https://app.example.com"}
            )

    async def monitoring_agent_handler(message: A2AMessage):
        print(f"\n[Monitoring Agent] Received: {message.message_type.value}")
        print(f"  From: {message.from_agent}")
        print(f"  Content: {message.content}")

        # Send response if correlation_id exists
        if message.correlation_id:
            await protocol.send_response(
                from_agent="monitoring_agent",
                correlation_id=message.correlation_id,
                success=True,
                result={"status": "healthy", "latency_p95": 250}
            )

    # Register agents
    protocol.register_agent(
        agent_id="deployment_agent",
        agent_type="specialist",
        capabilities=[deployment_capability],
        message_handler=deployment_agent_handler,
        model="gpt-4",
        framework="aican"
    )

    protocol.register_agent(
        agent_id="monitoring_agent",
        agent_type="specialist",
        capabilities=[monitoring_capability],
        message_handler=monitoring_agent_handler,
        model="claude-3-5",
        framework="aican"
    )

    protocol.register_agent(
        agent_id="supervisor_agent",
        agent_type="supervisor",
        capabilities=[],
        message_handler=lambda m: asyncio.sleep(0),  # No-op handler
        model="gpt-4",
        framework="aican"
    )

    print("\n✅ Registered 3 agents")
    print(f"   - deployment_agent (specialist, gpt-4)")
    print(f"   - monitoring_agent (specialist, claude-3-5)")
    print(f"   - supervisor_agent (supervisor, gpt-4)")

    # Example 1: Send message and wait for response
    print("\n1. Sending message with response:")
    response = await protocol.send_message(
        from_agent="supervisor_agent",
        to_agent="deployment_agent",
        content={"action": "deploy", "app": "my-app"},
        wait_for_response=True,
        timeout=5.0
    )
    if response:
        print(f"   Response: {response.result}")

    # Example 2: Broadcast to all specialists
    print("\n2. Broadcasting to all specialists:")
    await protocol.broadcast(
        from_agent="supervisor_agent",
        content={"command": "status_check"},
        filter_criteria={"agent_type": "specialist"}
    )

    # Example 3: Request collaboration by capability
    print("\n3. Requesting collaboration by capability:")
    response = await protocol.request_collaboration(
        requester_id="supervisor_agent",
        required_capability="monitoring",
        task={"action": "check_health"},
        timeout=5.0
    )
    if response:
        print(f"   Response: {response.result}")

    # Example 4: Agent handoff
    print("\n4. Agent handoff:")
    response = await protocol.handoff(
        from_agent="deployment_agent",
        to_agent="monitoring_agent",
        task={"action": "monitor_deployment", "app": "my-app"},
        context={"deployment_id": "d123", "timestamp": datetime.now().isoformat()},
        timeout=5.0
    )
    if response:
        print(f"   Response: {response.result}")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    asyncio.run(example_usage())
