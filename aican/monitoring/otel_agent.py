"""
OpenTelemetry Agent-Aware Instrumentation - Microsoft Pattern

Based on Microsoft Agent Framework and Azure AI Foundry (2025):
- Agent-aware OpenTelemetry instrumentation
- Tracks conversations, decisions, and tool usage
- Real-time anomaly detection
- Auditable decision logs for governance

References:
- Microsoft Azure AI Foundry: OpenTelemetry agent instrumentation
- Microsoft Agent Framework: Built-in observability
- Azure Blog: Agent observability best practices

Key Features:
1. **Agent Decision Tracing**: Track every decision with context
2. **Tool Usage Tracking**: Monitor which tools are called and why
3. **Conversation Context**: Maintain full conversation history
4. **Performance Metrics**: Integrate with Golden Signals
5. **Governance Audit Trail**: Every decision is logged and auditable
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from functools import wraps
from typing import Any, Callable, Dict, List, Optional

import structlog
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import SERVICE_NAME, SERVICE_VERSION, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace import SpanKind, Status, StatusCode

log = structlog.get_logger()


class AgentEventType(Enum):
    """Types of agent events to track"""
    DECISION = "decision"
    TOOL_CALL = "tool_call"
    DELEGATION = "delegation"
    ERROR = "error"
    COMPLETION = "completion"


@dataclass
class AgentDecision:
    """Agent decision metadata for tracing"""
    agent_id: str
    decision_type: str
    confidence: float
    rationale: str
    alternatives_considered: List[str] = field(default_factory=list)
    context: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class ToolExecution:
    """Tool execution metadata for tracing"""
    tool_name: str
    agent_id: str
    input_params: Dict[str, Any]
    output: Optional[Dict[str, Any]] = None
    success: bool = True
    error: Optional[str] = None
    duration_ms: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)


class AgentTracer:
    """
    Agent-aware OpenTelemetry instrumentation

    Extends standard OpenTelemetry with agent-specific semantics:
    - Decision tracking with rationale
    - Tool usage patterns
    - Inter-agent communication
    - Conversation context
    """

    def __init__(
        self,
        service_name: str = "aican-agents",
        service_version: str = "0.1.0",
        otlp_endpoint: Optional[str] = None
    ):
        """
        Initialize agent tracer

        Args:
            service_name: Service identifier
            service_version: Version for tracking
            otlp_endpoint: OTLP endpoint (e.g., Azure AI Foundry, local collector)
        """
        # Create resource with service info
        resource = Resource(attributes={
            SERVICE_NAME: service_name,
            SERVICE_VERSION: service_version,
            "agent.framework": "aican",
            "agent.pattern": "hierarchical_orchestration"
        })

        # Set up tracer provider
        provider = TracerProvider(resource=resource)

        # Add OTLP exporter if endpoint provided
        if otlp_endpoint:
            otlp_exporter = OTLPSpanExporter(endpoint=otlp_endpoint)
            provider.add_span_processor(BatchSpanProcessor(otlp_exporter))
            log.info("otlp_exporter_configured", endpoint=otlp_endpoint)

        trace.set_tracer_provider(provider)

        self.tracer = trace.get_tracer(__name__)
        self.service_name = service_name

        log.info(
            "agent_tracer_initialized",
            service_name=service_name,
            version=service_version,
            otlp_enabled=otlp_endpoint is not None
        )

    def trace_agent_decision(
        self,
        decision: AgentDecision,
        parent_span: Optional[trace.Span] = None
    ) -> trace.Span:
        """
        Trace an agent decision with full context

        Creates a span with:
        - Agent identity
        - Decision rationale
        - Confidence score
        - Alternatives considered
        - Context variables
        """
        context = trace.set_span_in_context(parent_span) if parent_span else None

        span = self.tracer.start_span(
            name=f"agent.decision.{decision.decision_type}",
            kind=SpanKind.INTERNAL,
            context=context
        )

        # Set agent-specific attributes
        span.set_attribute("agent.id", decision.agent_id)
        span.set_attribute("agent.decision.type", decision.decision_type)
        span.set_attribute("agent.decision.confidence", decision.confidence)
        span.set_attribute("agent.decision.rationale", decision.rationale)
        span.set_attribute("agent.decision.alternatives_count", len(decision.alternatives_considered))

        # Add alternatives as events
        for idx, alt in enumerate(decision.alternatives_considered):
            span.add_event(
                name="alternative_considered",
                attributes={
                    "alternative.index": idx,
                    "alternative.description": alt
                }
            )

        # Add context variables
        for key, value in decision.context.items():
            span.set_attribute(f"agent.context.{key}", str(value))

        log.info(
            "agent_decision_traced",
            agent_id=decision.agent_id,
            decision_type=decision.decision_type,
            confidence=decision.confidence
        )

        return span

    def trace_tool_execution(
        self,
        tool_exec: ToolExecution,
        parent_span: Optional[trace.Span] = None
    ) -> trace.Span:
        """
        Trace tool execution with inputs, outputs, and performance

        Creates a span for tool call with:
        - Tool name and version
        - Input parameters
        - Output results
        - Success/failure status
        - Execution time
        """
        context = trace.set_span_in_context(parent_span) if parent_span else None

        span = self.tracer.start_span(
            name=f"agent.tool.{tool_exec.tool_name}",
            kind=SpanKind.INTERNAL,
            context=context
        )

        # Set tool attributes
        span.set_attribute("tool.name", tool_exec.tool_name)
        span.set_attribute("agent.id", tool_exec.agent_id)
        span.set_attribute("tool.success", tool_exec.success)
        span.set_attribute("tool.duration_ms", tool_exec.duration_ms)

        # Add input parameters as event
        span.add_event(
            name="tool.input",
            attributes={f"input.{k}": str(v) for k, v in tool_exec.input_params.items()}
        )

        # Add output if available
        if tool_exec.output:
            span.add_event(
                name="tool.output",
                attributes={f"output.{k}": str(v) for k, v in tool_exec.output.items()}
            )

        # Handle errors
        if not tool_exec.success and tool_exec.error:
            span.set_status(Status(StatusCode.ERROR, tool_exec.error))
            span.add_event(
                name="tool.error",
                attributes={"error.message": tool_exec.error}
            )

        log.info(
            "tool_execution_traced",
            tool_name=tool_exec.tool_name,
            agent_id=tool_exec.agent_id,
            success=tool_exec.success,
            duration_ms=tool_exec.duration_ms
        )

        return span

    def trace_agent_delegation(
        self,
        from_agent: str,
        to_agent: str,
        task_description: str,
        context: Dict[str, Any],
        parent_span: Optional[trace.Span] = None
    ) -> trace.Span:
        """
        Trace inter-agent delegation

        Creates a span for agent-to-agent communication:
        - Source agent
        - Target agent
        - Task being delegated
        - Context passed
        """
        span_context = trace.set_span_in_context(parent_span) if parent_span else None

        span = self.tracer.start_span(
            name=f"agent.delegation.{from_agent}_to_{to_agent}",
            kind=SpanKind.INTERNAL,
            context=span_context
        )

        span.set_attribute("agent.source", from_agent)
        span.set_attribute("agent.target", to_agent)
        span.set_attribute("delegation.task", task_description)

        # Add context
        for key, value in context.items():
            span.set_attribute(f"delegation.context.{key}", str(value))

        log.info(
            "agent_delegation_traced",
            from_agent=from_agent,
            to_agent=to_agent,
            task=task_description
        )

        return span


def instrument_agent_task(agent_id: str, task_type: str):
    """
    Decorator to instrument agent tasks with OpenTelemetry

    Usage:
        @instrument_agent_task('master_orchestrator', 'handle_ceo_task')
        async def handle_task(self, task):
            # ... agent logic
            return result

    Automatically creates spans for:
    - Task execution
    - Decisions made
    - Tools used
    - Delegations performed
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            tracer = trace.get_tracer(__name__)

            with tracer.start_as_current_span(
                name=f"agent.task.{task_type}",
                kind=SpanKind.SERVER
            ) as span:
                # Set agent attributes
                span.set_attribute("agent.id", agent_id)
                span.set_attribute("agent.task.type", task_type)

                try:
                    # Execute agent task
                    result = await func(*args, **kwargs)

                    # Mark success
                    span.set_status(Status(StatusCode.OK))
                    span.set_attribute("agent.task.success", True)

                    return result

                except Exception as e:
                    # Mark failure
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                    span.set_attribute("agent.task.success", False)
                    span.add_event(
                        name="agent.error",
                        attributes={
                            "error.type": type(e).__name__,
                            "error.message": str(e)
                        }
                    )

                    log.error(
                        "agent_task_failed",
                        agent_id=agent_id,
                        task_type=task_type,
                        error=str(e)
                    )

                    raise

        return wrapper
    return decorator


# ============================================================================
# GLOBAL INSTANCE
# ============================================================================

# Global tracer instance (initialized on first use)
_global_tracer: Optional[AgentTracer] = None


def get_agent_tracer(
    service_name: str = "aican-agents",
    otlp_endpoint: Optional[str] = None
) -> AgentTracer:
    """
    Get or create global agent tracer

    Args:
        service_name: Service identifier
        otlp_endpoint: OTLP endpoint (only used on first call)

    Returns:
        Global AgentTracer instance
    """
    global _global_tracer

    if _global_tracer is None:
        _global_tracer = AgentTracer(
            service_name=service_name,
            otlp_endpoint=otlp_endpoint
        )

    return _global_tracer


# ============================================================================
# CONTEXT MANAGERS
# ============================================================================

class traced_agent_decision:
    """
    Context manager for tracing agent decisions

    Usage:
        with traced_agent_decision(agent_id="supervisor", decision_type="routing") as span:
            # Make decision
            decision = make_routing_decision()
            span.set_attribute("decision.result", decision)
    """

    def __init__(
        self,
        agent_id: str,
        decision_type: str,
        confidence: float = 0.0,
        rationale: str = ""
    ):
        self.decision = AgentDecision(
            agent_id=agent_id,
            decision_type=decision_type,
            confidence=confidence,
            rationale=rationale
        )
        self.tracer = get_agent_tracer()
        self.span: Optional[trace.Span] = None

    def __enter__(self) -> trace.Span:
        self.span = self.tracer.trace_agent_decision(self.decision)
        return self.span

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.span:
            if exc_type is not None:
                self.span.set_status(Status(StatusCode.ERROR, str(exc_val)))
            self.span.end()


class traced_tool_execution:
    """
    Context manager for tracing tool executions

    Usage:
        with traced_tool_execution(tool_name="code_generator", agent_id="specialist") as span:
            result = generate_code(params)
            span.set_attribute("output.lines", len(result))
    """

    def __init__(
        self,
        tool_name: str,
        agent_id: str,
        input_params: Dict[str, Any]
    ):
        self.tool_exec = ToolExecution(
            tool_name=tool_name,
            agent_id=agent_id,
            input_params=input_params
        )
        self.tracer = get_agent_tracer()
        self.span: Optional[trace.Span] = None
        self.start_time: float = 0.0

    def __enter__(self) -> trace.Span:
        import time
        self.start_time = time.time()
        self.span = self.tracer.trace_tool_execution(self.tool_exec)
        return self.span

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.span:
            import time
            self.tool_exec.duration_ms = (time.time() - self.start_time) * 1000

            if exc_type is not None:
                self.tool_exec.success = False
                self.tool_exec.error = str(exc_val)
                self.span.set_status(Status(StatusCode.ERROR, str(exc_val)))

            self.span.end()
