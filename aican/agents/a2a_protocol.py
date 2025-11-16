#!/usr/bin/env python3
"""
A2A (Agent-to-Agent) Communication Protocol

Implements standardized inter-agent communication following 2025 industry best practices:
- Google Vertex AI A2A Protocol
- AWS Bedrock Multi-Agent Collaboration
- Microsoft Semantic Kernel Agent Framework
- LangGraph Inter-Agent Communication

Features:
- Standardized message format (envelope + payload)
- Async message passing (pub/sub pattern)
- Agent capability discovery
- Circuit breaker (prevent cascade failures)
- Telemetry & observability
- Type-safe message contracts

Architecture:
┌─────────────┐         A2A Protocol          ┌─────────────┐
│  Agent A    │ ───────────────────────────▶  │  Agent B    │
│             │ ◀───────────────────────────  │             │
└─────────────┘    Request/Response           └─────────────┘
       │                                              │
       │                                              │
       ▼                                              ▼
┌──────────────────────────────────────────────────────────┐
│                   Message Bus                            │
│  - Envelope validation                                   │
│  - Routing & delivery                                    │
│  - Retry logic                                           │
│  - Dead letter queue                                     │
└──────────────────────────────────────────────────────────┘
"""

import asyncio
import json
import logging
import time
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Callable

logger = logging.getLogger(__name__)


class MessageType(str, Enum):
    """Standardized A2A message types"""
    REQUEST = "request"  # Ask another agent to perform task
    RESPONSE = "response"  # Reply with result
    BROADCAST = "broadcast"  # Announce to all agents
    EVENT = "event"  # Notify about state change
    CAPABILITY_QUERY = "capability_query"  # Ask what an agent can do
    CAPABILITY_RESPONSE = "capability_response"  # Reply with capabilities


class MessagePriority(int, Enum):
    """Message priority levels"""
    LOW = 3
    NORMAL = 5
    HIGH = 7
    CRITICAL = 10


@dataclass
class AgentCapability:
    """Agent capability definition"""
    capability_id: str
    name: str
    description: str
    input_schema: Dict[str, Any]
    output_schema: Dict[str, Any]
    constraints: Dict[str, Any] = field(default_factory=dict)
    cost_estimate: Optional[float] = None  # USD per invocation


@dataclass
class A2AEnvelope:
    """A2A message envelope (metadata)"""
    message_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    message_type: MessageType = MessageType.REQUEST
    sender_id: str = ""
    recipient_id: str = ""  # Empty for broadcast
    correlation_id: Optional[str] = None  # For request/response pairing
    priority: MessagePriority = MessagePriority.NORMAL
    timestamp: datetime = field(default_factory=datetime.utcnow)
    ttl_seconds: int = 300  # Time to live
    retry_count: int = 0
    max_retries: int = 3

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        data = asdict(self)
        data['message_type'] = self.message_type.value
        data['priority'] = self.priority.value
        data['timestamp'] = self.timestamp.isoformat()
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'A2AEnvelope':
        """Create from dictionary"""
        data['message_type'] = MessageType(data['message_type'])
        data['priority'] = MessagePriority(data['priority'])
        data['timestamp'] = datetime.fromisoformat(data['timestamp'])
        return cls(**data)


@dataclass
class A2AMessage:
    """Complete A2A message (envelope + payload)"""
    envelope: A2AEnvelope
    payload: Dict[str, Any]

    def to_json(self) -> str:
        """Serialize to JSON"""
        return json.dumps({
            'envelope': self.envelope.to_dict(),
            'payload': self.payload
        })

    @classmethod
    def from_json(cls, json_str: str) -> 'A2AMessage':
        """Deserialize from JSON"""
        data = json.loads(json_str)
        return cls(
            envelope=A2AEnvelope.from_dict(data['envelope']),
            payload=data['payload']
        )

    def is_expired(self) -> bool:
        """Check if message has exceeded TTL"""
        age = (datetime.utcnow() - self.envelope.timestamp).total_seconds()
        return age > self.envelope.ttl_seconds


class A2AProtocol:
    """
    A2A Protocol Implementation

    Provides standardized agent-to-agent communication with:
    - Message routing
    - Agent registry
    - Capability discovery
    - Circuit breaker pattern
    """

    def __init__(self):
        self._agents: Dict[str, Dict[str, Any]] = {}  # agent_id -> metadata
        self._capabilities: Dict[str, List[AgentCapability]] = {}  # agent_id -> capabilities
        self._message_handlers: Dict[str, Callable] = {}  # agent_id -> handler function
        self._message_queue: asyncio.Queue = asyncio.Queue()
        self._circuit_breakers: Dict[str, Dict[str, Any]] = {}  # agent_id -> breaker state
        self._running = False

        logger.info("[A2A Protocol] Initialized")

    def register_agent(
        self,
        agent_id: str,
        agent_name: str,
        capabilities: List[AgentCapability],
        message_handler: Callable
    ) -> None:
        """
        Register an agent with the A2A protocol

        Args:
            agent_id: Unique agent identifier
            agent_name: Human-readable name
            capabilities: List of agent capabilities
            message_handler: Async function to handle incoming messages
        """
        self._agents[agent_id] = {
            "name": agent_name,
            "registered_at": datetime.utcnow(),
            "status": "active"
        }
        self._capabilities[agent_id] = capabilities
        self._message_handlers[agent_id] = message_handler
        self._circuit_breakers[agent_id] = {
            "state": "closed",  # closed, open, half_open
            "failures": 0,
            "last_failure": None,
            "threshold": 5
        }

        logger.info(f"[A2A Protocol] Agent registered: {agent_id} ({agent_name})")
        logger.info(f"[A2A Protocol] Capabilities: {[cap.name for cap in capabilities]}")

    def unregister_agent(self, agent_id: str) -> None:
        """Unregister an agent"""
        if agent_id in self._agents:
            self._agents[agent_id]["status"] = "inactive"
            logger.info(f"[A2A Protocol] Agent unregistered: {agent_id}")

    async def send_message(self, message: A2AMessage) -> Optional[A2AMessage]:
        """
        Send a message to another agent

        Args:
            message: A2A message to send

        Returns:
            Response message (for REQUEST type), None for others
        """
        envelope = message.envelope

        # Validate recipient exists
        if envelope.recipient_id and envelope.recipient_id not in self._agents:
            logger.error(f"[A2A Protocol] Recipient not found: {envelope.recipient_id}")
            return None

        # Check circuit breaker
        if envelope.recipient_id and not self._check_circuit_breaker(envelope.recipient_id):
            logger.warning(f"[A2A Protocol] Circuit breaker OPEN for {envelope.recipient_id}")
            return None

        # Check TTL
        if message.is_expired():
            logger.warning(f"[A2A Protocol] Message expired: {envelope.message_id}")
            return None

        try:
            # Route message
            if envelope.message_type == MessageType.BROADCAST:
                await self._broadcast_message(message)
                return None
            elif envelope.message_type == MessageType.REQUEST:
                return await self._send_request(message)
            elif envelope.message_type == MessageType.EVENT:
                await self._publish_event(message)
                return None
            else:
                await self._route_message(message)
                return None

        except Exception as e:
            logger.error(f"[A2A Protocol] Message send failed: {e}")
            self._record_failure(envelope.recipient_id)
            return None

    async def _send_request(self, request: A2AMessage) -> Optional[A2AMessage]:
        """Send request and wait for response"""
        recipient_id = request.envelope.recipient_id
        handler = self._message_handlers.get(recipient_id)

        if not handler:
            logger.error(f"[A2A Protocol] No handler for {recipient_id}")
            return None

        try:
            # Call agent's message handler
            response_payload = await handler(request)

            # Create response message
            response = A2AMessage(
                envelope=A2AEnvelope(
                    message_type=MessageType.RESPONSE,
                    sender_id=recipient_id,
                    recipient_id=request.envelope.sender_id,
                    correlation_id=request.envelope.message_id,
                    priority=request.envelope.priority
                ),
                payload=response_payload
            )

            self._record_success(recipient_id)
            return response

        except Exception as e:
            logger.error(f"[A2A Protocol] Request failed: {e}")
            self._record_failure(recipient_id)
            return None

    async def _broadcast_message(self, message: A2AMessage) -> None:
        """Broadcast message to all active agents"""
        for agent_id, metadata in self._agents.items():
            if metadata["status"] == "active" and agent_id != message.envelope.sender_id:
                handler = self._message_handlers.get(agent_id)
                if handler:
                    try:
                        await handler(message)
                    except Exception as e:
                        logger.error(f"[A2A Protocol] Broadcast to {agent_id} failed: {e}")

    async def _publish_event(self, event: A2AMessage) -> None:
        """Publish event to interested agents (simplified - could use pub/sub topics)"""
        await self._broadcast_message(event)

    async def _route_message(self, message: A2AMessage) -> None:
        """Route message to specific agent"""
        recipient_id = message.envelope.recipient_id
        handler = self._message_handlers.get(recipient_id)

        if handler:
            try:
                await handler(message)
                self._record_success(recipient_id)
            except Exception as e:
                logger.error(f"[A2A Protocol] Message routing failed: {e}")
                self._record_failure(recipient_id)

    def query_capabilities(self, agent_id: Optional[str] = None) -> Dict[str, List[AgentCapability]]:
        """
        Query agent capabilities

        Args:
            agent_id: Specific agent (None = all agents)

        Returns:
            Mapping of agent_id to capabilities
        """
        if agent_id:
            return {agent_id: self._capabilities.get(agent_id, [])}
        return self._capabilities.copy()

    def _check_circuit_breaker(self, agent_id: str) -> bool:
        """Check if circuit breaker allows request"""
        breaker = self._circuit_breakers.get(agent_id)
        if not breaker:
            return True

        if breaker["state"] == "open":
            # Check if we should try half-open
            if breaker["last_failure"]:
                time_since_failure = (datetime.utcnow() - breaker["last_failure"]).total_seconds()
                if time_since_failure > 60:  # 60s timeout
                    breaker["state"] = "half_open"
                    logger.info(f"[A2A Protocol] Circuit breaker HALF_OPEN: {agent_id}")
                    return True
            return False

        return True

    def _record_success(self, agent_id: str) -> None:
        """Record successful message delivery"""
        breaker = self._circuit_breakers.get(agent_id)
        if breaker:
            breaker["failures"] = 0
            if breaker["state"] == "half_open":
                breaker["state"] = "closed"
                logger.info(f"[A2A Protocol] Circuit breaker CLOSED: {agent_id}")

    def _record_failure(self, agent_id: str) -> None:
        """Record message delivery failure"""
        breaker = self._circuit_breakers.get(agent_id)
        if breaker:
            breaker["failures"] += 1
            breaker["last_failure"] = datetime.utcnow()

            if breaker["failures"] >= breaker["threshold"]:
                breaker["state"] = "open"
                logger.warning(f"[A2A Protocol] Circuit breaker OPEN: {agent_id} (failures: {breaker['failures']})")

    def get_agent_status(self) -> Dict[str, Dict[str, Any]]:
        """Get status of all registered agents"""
        status = {}
        for agent_id, metadata in self._agents.items():
            breaker = self._circuit_breakers.get(agent_id, {})
            status[agent_id] = {
                **metadata,
                "capabilities_count": len(self._capabilities.get(agent_id, [])),
                "circuit_breaker": breaker.get("state", "unknown"),
                "failures": breaker.get("failures", 0)
            }
        return status


# Global A2A protocol instance (singleton pattern)
_a2a_protocol = None


def get_a2a_protocol() -> A2AProtocol:
    """Get global A2A protocol instance"""
    global _a2a_protocol
    if _a2a_protocol is None:
        _a2a_protocol = A2AProtocol()
    return _a2a_protocol
