"""
Auto-Instrumentation for AiCan Agents

Provides zero-overhead decorators for automatic metrics collection, tracing,
and observability. Follows industry patterns:

- Google Cloud Trace: Automatic distributed tracing
- AWS X-Ray: Request/response instrumentation
- Meta FBDetect: 0.005% regression detection sensitivity
- Salesforce Agentforce: Golden signals (coherence, completeness, conciseness, speed)

Design Principles (F²S²):
- Fast: <1ms overhead per call
- Safe: Never throws exceptions (failsafe instrumentation)
- Simple: Single decorator application
- Scalable: Thread-safe, async-compatible

Usage:
    from aican.monitoring.auto_instrument import instrument_agent

    @instrument_agent("product_agent_h59")
    async def execute(self, messages, context):
        # Your agent logic here
        return result

    # Automatically collects:
    # - execution_duration_ms (Golden Signal: Latency)
    # - success_rate (Golden Signal: Errors)
    # - invocation_count (Golden Signal: Traffic)
    # - token_usage (if available in result)
    # - cost_usd (if available in result)
"""

import functools
import time
import traceback
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Optional, TypeVar, cast

try:
    from aican.monitoring.metrics_collector import MetricsCollector
except ImportError:
    MetricsCollector = None

try:
    from aican.monitoring.otel_agent import get_tracer
except ImportError:
    get_tracer = None


# Type variable for decorated functions
F = TypeVar('F', bound=Callable[..., Any])


class InstrumentationCollector:
    """Thread-safe metrics collector with failsafe behavior"""

    def __init__(self):
        """Initialize collector"""
        self._collector: Optional[MetricsCollector] = None
        self._enabled = True

        # Try to initialize metrics collector
        if MetricsCollector is not None:
            try:
                self._collector = MetricsCollector()
            except Exception:
                # Failsafe: Continue without metrics if collector fails
                self._enabled = False

    def record_metric(
        self,
        agent_id: str,
        metric_name: str,
        value: float,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Record a metric value.

        Args:
            agent_id: Agent identifier
            metric_name: Metric name
            value: Metric value
            metadata: Optional metadata

        Note:
            Failsafe: Never throws exceptions. If recording fails, logs
            warning and continues.
        """
        if not self._enabled or self._collector is None:
            return

        try:
            self._collector.record_metric(
                agent_id=agent_id,
                metric_name=metric_name,
                value=value,
                timestamp=datetime.now(timezone.utc),
                metadata=metadata or {}
            )
        except Exception:
            # Failsafe: Don't crash agent if metrics fail
            pass

    def record_execution(
        self,
        agent_id: str,
        duration_ms: float,
        success: bool,
        error: Optional[Exception] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Record agent execution metrics.

        Collects Golden Signals:
        - Latency (duration_ms)
        - Errors (success_rate)
        - Traffic (invocation_count)

        Args:
            agent_id: Agent identifier
            duration_ms: Execution duration in milliseconds
            success: Whether execution succeeded
            error: Exception if failed
            metadata: Optional metadata (tokens, cost, etc.)
        """
        # Record duration (Latency)
        self.record_metric(
            agent_id=agent_id,
            metric_name="execution_duration_ms",
            value=duration_ms,
            metadata=metadata
        )

        # Record success/failure (Errors)
        self.record_metric(
            agent_id=agent_id,
            metric_name="execution_success",
            value=1.0 if success else 0.0,
            metadata={
                **(metadata or {}),
                "error_type": type(error).__name__ if error else None,
                "error_message": str(error) if error else None,
            }
        )

        # Record invocation (Traffic)
        self.record_metric(
            agent_id=agent_id,
            metric_name="invocation_count",
            value=1.0,
            metadata=metadata
        )

        # Record tokens if available
        if metadata and "tokens_input" in metadata:
            self.record_metric(
                agent_id=agent_id,
                metric_name="tokens_input",
                value=float(metadata["tokens_input"]),
                metadata=metadata
            )

        if metadata and "tokens_output" in metadata:
            self.record_metric(
                agent_id=agent_id,
                metric_name="tokens_output",
                value=float(metadata["tokens_output"]),
                metadata=metadata
            )

        # Record cost if available
        if metadata and "cost_usd" in metadata:
            self.record_metric(
                agent_id=agent_id,
                metric_name="cost_usd",
                value=float(metadata["cost_usd"]),
                metadata=metadata
            )


# Global collector instance
_collector = InstrumentationCollector()


def instrument_agent(agent_id: str, collect_traces: bool = True) -> Callable[[F], F]:
    """
    Decorator to auto-instrument agent methods with metrics and tracing.

    Automatically collects Golden Signals:
    - Latency: execution_duration_ms
    - Errors: execution_success (1.0 or 0.0)
    - Traffic: invocation_count
    - Saturation: (tokens, cost if available)

    Args:
        agent_id: Unique agent identifier (e.g., "product_agent_h59")
        collect_traces: Whether to collect distributed traces (default: True)

    Returns:
        Decorated function with automatic instrumentation

    Example:
        @instrument_agent("product_agent_h59")
        async def execute(self, messages, context):
            # Metrics automatically collected
            result = await self._generate_offer(messages)
            return result

        # Metrics collected:
        # - execution_duration_ms: 1234.5
        # - execution_success: 1.0
        # - invocation_count: 1.0
        # - tokens_input: 500 (if in result.metadata)
        # - tokens_output: 800 (if in result.metadata)
        # - cost_usd: 0.08 (if in result.metadata)
    """

    def decorator(func: F) -> F:
        """Inner decorator"""

        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            """Async wrapper with instrumentation"""
            start_time = time.perf_counter()
            error: Optional[Exception] = None
            result = None

            # OpenTelemetry tracing (if available)
            tracer = get_tracer() if (collect_traces and get_tracer) else None
            span = None

            try:
                if tracer:
                    span = tracer.start_span(f"{agent_id}.execute")
                    span.set_attribute("agent_id", agent_id)

                # Execute function
                result = await func(*args, **kwargs)

                if span:
                    span.set_attribute("success", True)

                return result

            except Exception as e:
                error = e
                if span:
                    span.set_attribute("success", False)
                    span.set_attribute("error.type", type(e).__name__)
                    span.set_attribute("error.message", str(e))
                raise

            finally:
                # Calculate duration
                duration_ms = (time.perf_counter() - start_time) * 1000

                # Extract metadata from result if available
                metadata: Dict[str, Any] = {}
                if result and hasattr(result, "metadata"):
                    metadata = result.metadata or {}
                elif result and hasattr(result, "metrics"):
                    # Handle metrics from agents like ProductAgentH59
                    metrics = result.metrics
                    if hasattr(metrics, "tokens_input"):
                        metadata["tokens_input"] = metrics.tokens_input
                    if hasattr(metrics, "tokens_output"):
                        metadata["tokens_output"] = metrics.tokens_output
                    if hasattr(metrics, "token_cost_usd"):
                        metadata["cost_usd"] = metrics.token_cost_usd

                # Record execution metrics
                _collector.record_execution(
                    agent_id=agent_id,
                    duration_ms=duration_ms,
                    success=(error is None),
                    error=error,
                    metadata=metadata
                )

                # Close span
                if span:
                    span.set_attribute("duration_ms", duration_ms)
                    span.end()

        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            """Sync wrapper with instrumentation"""
            start_time = time.perf_counter()
            error: Optional[Exception] = None
            result = None

            try:
                result = func(*args, **kwargs)
                return result

            except Exception as e:
                error = e
                raise

            finally:
                duration_ms = (time.perf_counter() - start_time) * 1000

                metadata: Dict[str, Any] = {}
                if result and hasattr(result, "metadata"):
                    metadata = result.metadata or {}

                _collector.record_execution(
                    agent_id=agent_id,
                    duration_ms=duration_ms,
                    success=(error is None),
                    error=error,
                    metadata=metadata
                )

        # Return appropriate wrapper based on whether function is async
        import inspect
        if inspect.iscoroutinefunction(func):
            return cast(F, async_wrapper)
        else:
            return cast(F, sync_wrapper)

    return decorator


@contextmanager
def trace_operation(operation_name: str, agent_id: str, metadata: Optional[Dict[str, Any]] = None):
    """
    Context manager for tracing individual operations within an agent.

    Args:
        operation_name: Name of operation (e.g., "generate_offer", "classify_email")
        agent_id: Agent identifier
        metadata: Optional metadata

    Example:
        with trace_operation("generate_offer", "product_agent_h59"):
            offer = await gemini.generate_content(prompt)
            # Operation automatically timed and traced
    """
    start_time = time.perf_counter()
    error: Optional[Exception] = None

    try:
        yield
    except Exception as e:
        error = e
        raise
    finally:
        duration_ms = (time.perf_counter() - start_time) * 1000

        _collector.record_metric(
            agent_id=agent_id,
            metric_name=f"operation_{operation_name}_duration_ms",
            value=duration_ms,
            metadata={
                **(metadata or {}),
                "success": error is None,
                "error_type": type(error).__name__ if error else None,
            }
        )


def record_agent_metric(
    agent_id: str,
    metric_name: str,
    value: float,
    metadata: Optional[Dict[str, Any]] = None
) -> None:
    """
    Manually record a custom agent metric.

    Args:
        agent_id: Agent identifier
        metric_name: Metric name
        value: Metric value
        metadata: Optional metadata

    Example:
        record_agent_metric(
            agent_id="product_agent_h59",
            metric_name="offer_acceptance_rate",
            value=0.68,
            metadata={"tier": "pro"}
        )
    """
    _collector.record_metric(
        agent_id=agent_id,
        metric_name=metric_name,
        value=value,
        metadata=metadata
    )


# Convenience exports
__all__ = [
    "instrument_agent",
    "trace_operation",
    "record_agent_metric",
    "InstrumentationCollector",
]
