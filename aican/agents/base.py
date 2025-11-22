from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional, Protocol, runtime_checkable
import logging

from pydantic import BaseModel, Field

# Industry best practice: OpenTelemetry for observability (Google, Microsoft, AWS)
try:
    from opentelemetry import trace
    from opentelemetry.trace import Status, StatusCode
    TRACING_ENABLED = True
except ImportError:
    TRACING_ENABLED = False
    logging.warning("OpenTelemetry not available - tracing disabled")

# Salesforce Agentforce pattern: Trust Layer integration
try:
    from aican.security.trust_layer import TrustLayer, TrustValidationResult
    TRUST_LAYER_AVAILABLE = True
except ImportError:
    TRUST_LAYER_AVAILABLE = False
    logging.warning("Trust Layer not available - security validation disabled")

logger = logging.getLogger(__name__)


class Message(BaseModel):
    """Standard message format for agent communication."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    content: str
    role: str = "user"  # user, assistant, system
    metadata: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ToolInvocation(BaseModel):
    """Standard tool invocation format."""

    tool_name: str
    parameters: Dict[str, Any] = Field(default_factory=dict)
    invocation_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ToolResult(BaseModel):
    """Standard tool result format."""

    invocation_id: str
    success: bool
    result: Any = None
    error: Optional[str] = None
    execution_time_ms: Optional[float] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class AgentContext(BaseModel):
    """Context passed to agents during execution."""

    agent_id: str
    session_id: Optional[str] = None
    user_id: Optional[str] = None
    workflow_id: Optional[str] = None
    step_id: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    available_tools: List[str] = Field(default_factory=list)


class AgentResponse(BaseModel):
    """Standard agent response format."""

    message: Optional[Message] = None
    tool_invocations: List[ToolInvocation] = Field(default_factory=list)
    next_agent: Optional[str] = None
    completed: bool = False
    metadata: Dict[str, Any] = Field(default_factory=dict)


@runtime_checkable
class AgentCapability(Protocol):
    """Protocol for agent capabilities."""

    def can_handle(self, task_type: str, context: AgentContext) -> bool:
        """Check if agent can handle the task."""
        ...

    def estimate_cost(self, context: AgentContext) -> float:
        """Estimate cost for handling the task."""
        ...


class BaseAgent(ABC):
    """
    Production-grade base agent with observability and error handling.

    Implements industry best practices from:
    - Google/AWS/Microsoft: OpenTelemetry tracing
    - Salesforce Agentforce: Trust Layer integration
    - Anthropic: Clear boundaries and validation
    """

    def __init__(
        self,
        agent_id: str,
        name: str,
        description: str = "",
        capabilities: List[str] = None,
        max_retries: int = 3,
        timeout_seconds: int = 120,
        enable_trust_layer: bool = True,
        enable_tracing: bool = True,
        minimum_trust_score: float = 0.70,
    ):
        self.agent_id = agent_id
        self.name = name
        self.description = description
        self.capabilities = capabilities or []
        self.max_retries = max_retries
        self.timeout_seconds = timeout_seconds
        self._is_running = False
        self.minimum_trust_score = minimum_trust_score

        # Initialize trust layer (Salesforce pattern)
        self.trust_layer = None
        if enable_trust_layer and TRUST_LAYER_AVAILABLE:
            try:
                self.trust_layer = TrustLayer()
                logger.info(f"Trust Layer enabled for agent {self.agent_id}")
            except Exception as e:
                logger.error(f"Failed to initialize Trust Layer: {e}")
                raise RuntimeError(f"Trust Layer initialization failed: {e}")

        # Initialize OpenTelemetry tracer (Google/AWS/Microsoft pattern)
        self.tracer = None
        if enable_tracing and TRACING_ENABLED:
            self.tracer = trace.get_tracer(f"aican.agent.{self.name}")
            logger.info(f"OpenTelemetry tracing enabled for agent {self.agent_id}")

    @abstractmethod
    async def execute(
        self,
        messages: List[Message],
        context: AgentContext,
    ) -> AgentResponse:
        """Execute the agent with given messages and context."""
        pass

    @abstractmethod
    def validate_input(
        self,
        messages: List[Message],
        context: AgentContext,
    ) -> bool:
        """Validate input before execution."""
        pass

    async def can_handle(self, task_type: str, context: AgentContext) -> bool:
        """Check if agent can handle the task type."""
        return task_type in self.capabilities

    async def estimate_cost(self, context: AgentContext) -> float:
        """Estimate cost for handling the task."""
        return 0.0

    def get_schema(self) -> Dict[str, Any]:
        """Get agent schema for introspection."""
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "description": self.description,
            "capabilities": self.capabilities,
            "input_schema": self._get_input_schema(),
            "output_schema": self._get_output_schema(),
        }

    def _get_input_schema(self) -> Dict[str, Any]:
        """Get input schema."""
        return {
            "type": "object",
            "properties": {
                "messages": {"type": "array", "items": Message.model_json_schema()},
                "context": AgentContext.model_json_schema(),
            },
            "required": ["messages", "context"],
        }

    def _get_output_schema(self) -> Dict[str, Any]:
        """Get output schema."""
        return AgentResponse.model_json_schema()

    @property
    def is_running(self) -> bool:
        """Check if agent is currently running."""
        return self._is_running

    async def start(self) -> None:
        """Start the agent."""
        self._is_running = True

    async def stop(self) -> None:
        """Stop the agent."""
        self._is_running = False

    def _validate_with_trust_layer(self, content: str, validation_type: str = "input") -> TrustValidationResult:
        """
        Validate content using Trust Layer (Salesforce Agentforce pattern).

        Args:
            content: Content to validate
            validation_type: "input" or "output"

        Returns:
            TrustValidationResult with approval status
        """
        if not self.trust_layer:
            # If trust layer not available, create a permissive result
            return type('TrustValidationResult', (), {
                'approved': True,
                'confidence': 1.0,
                'violations': [],
                'toxicity_level': None,
                'metadata': {'trust_layer_enabled': False}
            })()

        # Validate content
        result = self.trust_layer.validate_content(
            content=content,
            content_type=validation_type,
            minimum_confidence=self.minimum_trust_score
        )

        # Log violations
        if not result.approved:
            logger.warning(
                f"Trust validation failed for agent {self.agent_id}: "
                f"violations={result.violations}, confidence={result.confidence}"
            )

        return result

    def _create_trace_span(self, operation: str):
        """
        Create OpenTelemetry trace span (Google/AWS/Microsoft pattern).

        Args:
            operation: Operation name for the span

        Returns:
            Trace span or null context manager
        """
        if self.tracer:
            return self.tracer.start_as_current_span(
                f"{self.name}.{operation}",
                attributes={
                    "agent.id": self.agent_id,
                    "agent.name": self.name,
                    "agent.operation": operation,
                }
            )
        else:
            # Return a no-op context manager
            from contextlib import nullcontext
            return nullcontext()

    async def execute_with_observability(
        self,
        messages: List[Message],
        context: AgentContext,
    ) -> AgentResponse:
        """
        Execute agent with full observability and security (Industry Best Practice).

        This method wraps the abstract execute() with:
        - OpenTelemetry tracing (Google/AWS/Microsoft)
        - Trust Layer validation (Salesforce)
        - Error handling and metrics

        Subclasses should implement execute(), not this method.
        """
        with self._create_trace_span("execute") as span:
            start_time = datetime.utcnow()

            try:
                # Validate inputs with Trust Layer
                if messages:
                    combined_input = " ".join(m.content for m in messages)
                    trust_result = self._validate_with_trust_layer(combined_input, "input")

                    if not trust_result.approved:
                        error_msg = f"Input failed trust validation: {trust_result.violations}"
                        logger.error(error_msg)
                        if span and TRACING_ENABLED:
                            span.set_status(Status(StatusCode.ERROR, error_msg))
                            span.set_attribute("trust.approved", False)
                            span.set_attribute("trust.confidence", trust_result.confidence)
                        raise ValueError(error_msg)

                    if span and TRACING_ENABLED:
                        span.set_attribute("trust.input_approved", True)
                        span.set_attribute("trust.input_confidence", trust_result.confidence)

                # Execute the agent
                response = await self.execute(messages, context)

                # Validate outputs with Trust Layer
                if response.message:
                    output_trust_result = self._validate_with_trust_layer(
                        response.message.content, "output"
                    )

                    if not output_trust_result.approved:
                        error_msg = f"Output failed trust validation: {output_trust_result.violations}"
                        logger.error(error_msg)
                        if span and TRACING_ENABLED:
                            span.set_status(Status(StatusCode.ERROR, error_msg))
                        raise ValueError(error_msg)

                    if span and TRACING_ENABLED:
                        span.set_attribute("trust.output_approved", True)
                        span.set_attribute("trust.output_confidence", output_trust_result.confidence)

                # Record metrics
                execution_time_ms = (datetime.utcnow() - start_time).total_seconds() * 1000

                if span and TRACING_ENABLED:
                    span.set_status(Status(StatusCode.OK))
                    span.set_attribute("execution.time_ms", execution_time_ms)
                    span.set_attribute("execution.success", True)
                    span.set_attribute("response.completed", response.completed)

                return response

            except Exception as e:
                logger.error(f"Agent {self.agent_id} execution failed: {e}", exc_info=True)
                if span and TRACING_ENABLED:
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                    span.set_attribute("execution.success", False)
                    span.set_attribute("error.type", type(e).__name__)
                    span.set_attribute("error.message", str(e))
                raise

    async def health_check(self) -> Dict[str, Any]:
        """Perform health check."""
        return {
            "agent_id": self.agent_id,
            "status": "healthy" if self._is_running else "stopped",
            "capabilities": self.capabilities,
            "trust_layer_enabled": self.trust_layer is not None,
            "tracing_enabled": self.tracer is not None,
            "minimum_trust_score": self.minimum_trust_score,
            "timestamp": datetime.utcnow().isoformat(),
        }
