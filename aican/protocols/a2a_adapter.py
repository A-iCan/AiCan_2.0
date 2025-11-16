"""
Agent-to-Agent (A2A) Protocol Adapter
Implementation of emerging industry standard for agent interoperability

References:
- Microsoft Agent Framework: A2A protocol support
- AWS Bedrock AgentCore Runtime: A2A integration
"""

import asyncio
import json
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Union, List
from dataclasses import dataclass, field, asdict
from enum import Enum
import structlog

logger = structlog.get_logger()


class A2AMessageType(Enum):
    """A2A message types"""
    REQUEST = "request"
    RESPONSE = "response"
    EVENT = "event"
    ERROR = "error"


class A2AProtocolVersion(Enum):
    """Supported A2A protocol versions"""
    V1_0 = "1.0"
    V2_0 = "2.0"  # Future


@dataclass
class A2AContext:
    """
    Context information for A2A message

    Carries metadata about the agent interaction chain
    """
    trace_id: str  # Unique ID for request chain
    parent_span_id: Optional[str] = None  # Parent span for distributed tracing
    correlation_id: Optional[str] = None  # User session correlation
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class A2ACapability:
    """Agent capability description"""
    name: str
    description: str
    input_schema: Dict[str, Any]
    output_schema: Dict[str, Any]
    version: str = "1.0"


@dataclass
class A2AAgentInfo:
    """Agent identification and capabilities"""
    agent_id: str
    agent_type: str
    version: str
    capabilities: List[A2ACapability] = field(default_factory=list)
    endpoint: Optional[str] = None  # For remote agents


@dataclass
class A2AMessage:
    """
    Standard A2A protocol message

    Compatible with Microsoft Agent Framework and AWS Bedrock patterns
    """
    protocol_version: str
    message_type: A2AMessageType
    message_id: str
    timestamp: str  # ISO 8601 format
    sender: A2AAgentInfo
    recipient: str  # Agent ID or broadcast "*"

    # Payload
    payload: Dict[str, Any]

    # Context for tracing
    context: A2AContext

    # Optional error info
    error: Optional[Dict[str, str]] = None

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary"""
        return {
            "protocol_version": self.protocol_version,
            "message_type": self.message_type.value,
            "message_id": self.message_id,
            "timestamp": self.timestamp,
            "sender": {
                "agent_id": self.sender.agent_id,
                "agent_type": self.sender.agent_type,
                "version": self.sender.version,
                "capabilities": [asdict(cap) for cap in self.sender.capabilities],
                "endpoint": self.sender.endpoint,
            },
            "recipient": self.recipient,
            "payload": self.payload,
            "context": {
                "trace_id": self.context.trace_id,
                "parent_span_id": self.context.parent_span_id,
                "correlation_id": self.context.correlation_id,
                "metadata": self.context.metadata,
            },
            "error": self.error,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "A2AMessage":
        """Deserialize from dictionary"""
        # Parse sender
        sender_data = data["sender"]
        capabilities = [
            A2ACapability(**cap) for cap in sender_data.get("capabilities", [])
        ]
        sender = A2AAgentInfo(
            agent_id=sender_data["agent_id"],
            agent_type=sender_data["agent_type"],
            version=sender_data["version"],
            capabilities=capabilities,
            endpoint=sender_data.get("endpoint"),
        )

        # Parse context
        context_data = data["context"]
        context = A2AContext(
            trace_id=context_data["trace_id"],
            parent_span_id=context_data.get("parent_span_id"),
            correlation_id=context_data.get("correlation_id"),
            metadata=context_data.get("metadata", {}),
        )

        return cls(
            protocol_version=data["protocol_version"],
            message_type=A2AMessageType(data["message_type"]),
            message_id=data["message_id"],
            timestamp=data["timestamp"],
            sender=sender,
            recipient=data["recipient"],
            payload=data["payload"],
            context=context,
            error=data.get("error"),
        )


class A2AProtocolAdapter:
    """
    Agent-to-Agent protocol adapter

    Provides standard interface for agent communication:
    - Message creation and parsing
    - Protocol validation
    - Transport abstraction (uses existing message bus)
    """

    def __init__(
        self,
        agent_info: A2AAgentInfo,
        message_bus: Any,  # Existing AiCan message bus
        protocol_version: A2AProtocolVersion = A2AProtocolVersion.V1_0,
    ):
        self.agent_info = agent_info
        self.message_bus = message_bus
        self.protocol_version = protocol_version

        # Message handlers
        self._request_handlers: Dict[str, callable] = {}
        self._event_handlers: Dict[str, List[callable]] = {}

        logger.info(
            "a2a_adapter_initialized",
            agent_id=agent_info.agent_id,
            agent_type=agent_info.agent_type,
            protocol_version=protocol_version.value,
        )

    async def send_request(
        self,
        target_agent_id: str,
        action: str,
        params: Dict[str, Any],
        context: Optional[A2AContext] = None,
    ) -> A2AMessage:
        """
        Send A2A request to another agent

        Args:
            target_agent_id: Target agent ID
            action: Action to perform
            params: Action parameters
            context: Optional context (will create if not provided)

        Returns:
            A2AMessage response
        """
        # Generate message ID
        message_id = self._generate_message_id()

        # Create context if not provided
        if context is None:
            context = A2AContext(
                trace_id=self._generate_trace_id(),
                correlation_id=message_id,
            )

        # Create A2A message
        message = A2AMessage(
            protocol_version=self.protocol_version.value,
            message_type=A2AMessageType.REQUEST,
            message_id=message_id,
            timestamp=self._get_timestamp(),
            sender=self.agent_info,
            recipient=target_agent_id,
            payload={"action": action, "params": params},
            context=context,
        )

        # Log request
        logger.info(
            "a2a_request_sent",
            message_id=message_id,
            target=target_agent_id,
            action=action,
            trace_id=context.trace_id,
        )

        # Send via message bus
        response_data = await self.message_bus.send_and_wait(
            topic=f"agent.{target_agent_id}",
            message=message.to_dict(),
            timeout=30.0,
        )

        # Parse response
        response = A2AMessage.from_dict(response_data)

        # Check for errors
        if response.error:
            logger.error(
                "a2a_request_failed",
                message_id=message_id,
                error=response.error,
            )

        return response

    async def send_response(
        self,
        request_message: A2AMessage,
        result: Dict[str, Any],
        error: Optional[Dict[str, str]] = None,
    ) -> A2AMessage:
        """
        Send A2A response to a request

        Args:
            request_message: Original request message
            result: Result data
            error: Optional error info

        Returns:
            A2AMessage response
        """
        response = A2AMessage(
            protocol_version=self.protocol_version.value,
            message_type=A2AMessageType.RESPONSE,
            message_id=self._generate_message_id(),
            timestamp=self._get_timestamp(),
            sender=self.agent_info,
            recipient=request_message.sender.agent_id,
            payload={"result": result, "request_id": request_message.message_id},
            context=request_message.context,  # Propagate context
            error=error,
        )

        # Send response
        await self.message_bus.publish(
            topic=f"agent.{request_message.sender.agent_id}",
            message=response.to_dict(),
        )

        logger.info(
            "a2a_response_sent",
            message_id=response.message_id,
            request_id=request_message.message_id,
            recipient=request_message.sender.agent_id,
        )

        return response

    async def broadcast_event(
        self,
        event_type: str,
        event_data: Dict[str, Any],
        context: Optional[A2AContext] = None,
    ):
        """
        Broadcast event to all listening agents

        Args:
            event_type: Event type identifier
            event_data: Event payload
            context: Optional context
        """
        if context is None:
            context = A2AContext(trace_id=self._generate_trace_id())

        event_message = A2AMessage(
            protocol_version=self.protocol_version.value,
            message_type=A2AMessageType.EVENT,
            message_id=self._generate_message_id(),
            timestamp=self._get_timestamp(),
            sender=self.agent_info,
            recipient="*",  # Broadcast
            payload={"event_type": event_type, "data": event_data},
            context=context,
        )

        # Broadcast via message bus
        await self.message_bus.publish(
            topic="agent.broadcast",
            message=event_message.to_dict(),
        )

        logger.info(
            "a2a_event_broadcast",
            event_type=event_type,
            message_id=event_message.message_id,
        )

    def register_request_handler(self, action: str, handler: callable):
        """
        Register handler for incoming requests

        Args:
            action: Action name
            handler: Async function(params, context) -> result
        """
        self._request_handlers[action] = handler
        logger.info("a2a_handler_registered", action=action)

    def register_event_handler(self, event_type: str, handler: callable):
        """
        Register handler for incoming events

        Args:
            event_type: Event type to listen for
            handler: Async function(event_data, context)
        """
        if event_type not in self._event_handlers:
            self._event_handlers[event_type] = []

        self._event_handlers[event_type].append(handler)
        logger.info("a2a_event_handler_registered", event_type=event_type)

    async def handle_incoming_message(self, message_data: Dict[str, Any]):
        """
        Handle incoming A2A message

        Should be called by message bus when message arrives
        """
        try:
            message = A2AMessage.from_dict(message_data)

            logger.info(
                "a2a_message_received",
                message_id=message.message_id,
                message_type=message.message_type.value,
                sender=message.sender.agent_id,
            )

            if message.message_type == A2AMessageType.REQUEST:
                await self._handle_request(message)

            elif message.message_type == A2AMessageType.EVENT:
                await self._handle_event(message)

            elif message.message_type == A2AMessageType.RESPONSE:
                # Response handling done by send_and_wait
                pass

        except Exception as e:
            logger.error("a2a_message_handling_failed", error=str(e))

    async def _handle_request(self, message: A2AMessage):
        """Handle incoming request"""
        action = message.payload.get("action")
        params = message.payload.get("params", {})

        if action not in self._request_handlers:
            # Send error response
            await self.send_response(
                message,
                result={},
                error={"code": "UNKNOWN_ACTION", "message": f"No handler for action: {action}"},
            )
            return

        try:
            # Execute handler
            handler = self._request_handlers[action]
            result = await handler(params, message.context)

            # Send success response
            await self.send_response(message, result=result)

        except Exception as e:
            # Send error response
            logger.error("a2a_request_handler_failed", action=action, error=str(e))
            await self.send_response(
                message,
                result={},
                error={"code": "HANDLER_ERROR", "message": str(e)},
            )

    async def _handle_event(self, message: A2AMessage):
        """Handle incoming event"""
        event_type = message.payload.get("event_type")
        event_data = message.payload.get("data", {})

        if event_type not in self._event_handlers:
            return  # No handlers, ignore

        # Execute all handlers concurrently
        handlers = self._event_handlers[event_type]
        await asyncio.gather(*[
            handler(event_data, message.context) for handler in handlers
        ], return_exceptions=True)

    def _generate_message_id(self) -> str:
        """Generate unique message ID"""
        import uuid
        return f"msg_{uuid.uuid4().hex[:16]}"

    def _generate_trace_id(self) -> str:
        """Generate unique trace ID"""
        import uuid
        return f"trace_{uuid.uuid4().hex[:16]}"

    def _get_timestamp(self) -> str:
        """Get current timestamp in ISO 8601 format"""
        return datetime.now(timezone.utc).isoformat()


# Factory function
def create_a2a_adapter(
    agent_id: str,
    agent_type: str,
    message_bus: Any,
    capabilities: Optional[List[A2ACapability]] = None,
) -> A2AProtocolAdapter:
    """
    Create A2A protocol adapter for an agent

    Args:
        agent_id: Unique agent identifier
        agent_type: Agent type/class
        message_bus: Message bus instance
        capabilities: Agent capabilities

    Returns:
        Configured A2AProtocolAdapter
    """
    agent_info = A2AAgentInfo(
        agent_id=agent_id,
        agent_type=agent_type,
        version="1.0",
        capabilities=capabilities or [],
    )

    return A2AProtocolAdapter(
        agent_info=agent_info,
        message_bus=message_bus,
    )
