"""
Unified Telemetry System
Implementation of OpenTelemetry standard (Microsoft Agent Framework pattern)
"""

import time
from typing import Any, Callable, Dict, Optional
from contextlib import contextmanager

from opentelemetry import trace, metrics
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
from opentelemetry.sdk.resources import Resource
import structlog

logger = structlog.get_logger()


class UnifiedTelemetry:
    """
    OpenTelemetry integration following industry best practices:
    - Microsoft Agent Framework: OpenTelemetry standard
    - Google Vertex AI: Observability integration
    - AWS Bedrock: Multi-agent tracing
    """

    def __init__(
        self,
        service_name: str = "aican",
        otlp_endpoint: Optional[str] = None,
        enable_metrics: bool = True,
        enable_traces: bool = True,
    ):
        self.service_name = service_name
        self.otlp_endpoint = otlp_endpoint or "http://localhost:4317"
        self._setup_resources()

        if enable_traces:
            self._setup_traces()

        if enable_metrics:
            self._setup_metrics()

    def _setup_resources(self):
        """Setup resource attributes for telemetry"""
        self.resource = Resource.create(
            {
                "service.name": self.service_name,
                "service.version": "2.0",
                "deployment.environment": "production",
            }
        )

    def _setup_traces(self):
        """Setup OpenTelemetry tracing (Microsoft + Google pattern)"""
        try:
            # Create tracer provider with resource
            tracer_provider = TracerProvider(resource=self.resource)

            # Setup OTLP exporter
            otlp_exporter = OTLPSpanExporter(endpoint=self.otlp_endpoint, insecure=True)

            # Add batch span processor for performance
            span_processor = BatchSpanProcessor(otlp_exporter)
            tracer_provider.add_span_processor(span_processor)

            # Set as global tracer provider
            trace.set_tracer_provider(tracer_provider)

            self.tracer = trace.get_tracer(__name__)
            logger.info("opentelemetry_traces_initialized", endpoint=self.otlp_endpoint)

        except Exception as e:
            logger.warning("failed_to_initialize_traces", error=str(e))
            # Fallback to no-op tracer
            self.tracer = trace.get_tracer(__name__)

    def _setup_metrics(self):
        """Setup OpenTelemetry metrics (Prometheus compatible)"""
        try:
            # Create OTLP metric exporter
            otlp_metric_exporter = OTLPMetricExporter(
                endpoint=self.otlp_endpoint, insecure=True
            )

            # Setup periodic metric reader (export every 60s)
            metric_reader = PeriodicExportingMetricReader(
                otlp_metric_exporter, export_interval_millis=60000
            )

            # Create meter provider
            meter_provider = MeterProvider(
                resource=self.resource, metric_readers=[metric_reader]
            )

            # Set as global meter provider
            metrics.set_meter_provider(meter_provider)

            self.meter = metrics.get_meter(__name__)

            # Create common metrics
            self._create_standard_metrics()

            logger.info("opentelemetry_metrics_initialized", endpoint=self.otlp_endpoint)

        except Exception as e:
            logger.warning("failed_to_initialize_metrics", error=str(e))
            # Fallback to no-op meter
            self.meter = metrics.get_meter(__name__)

    def _create_standard_metrics(self):
        """Create standard metrics for agent monitoring"""
        # Agent execution counter
        self.agent_execution_counter = self.meter.create_counter(
            name="agent.executions.total",
            description="Total number of agent executions",
            unit="1",
        )

        # Agent execution duration histogram
        self.agent_execution_duration = self.meter.create_histogram(
            name="agent.execution.duration",
            description="Agent execution duration",
            unit="ms",
        )

        # Agent error counter
        self.agent_error_counter = self.meter.create_counter(
            name="agent.errors.total",
            description="Total number of agent errors",
            unit="1",
        )

        # Task queue size gauge
        self.task_queue_size = self.meter.create_up_down_counter(
            name="agent.task.queue.size",
            description="Current task queue size",
            unit="1",
        )

    @contextmanager
    def trace_agent_execution(
        self, agent_name: str, task_type: str, attributes: Optional[Dict[str, Any]] = None
    ):
        """
        Context manager for tracing agent execution

        Example:
            with telemetry.trace_agent_execution("CodeAgent", "review"):
                result = agent.execute(task)
        """
        start_time = time.time()

        # Create span for this execution
        with self.tracer.start_as_current_span(
            f"agent.{agent_name}.execute", kind=trace.SpanKind.INTERNAL
        ) as span:
            # Set standard attributes
            span.set_attribute("agent.name", agent_name)
            span.set_attribute("task.type", task_type)

            # Set custom attributes
            if attributes:
                for key, value in attributes.items():
                    span.set_attribute(f"custom.{key}", str(value))

            try:
                # Increment execution counter
                self.agent_execution_counter.add(
                    1, {"agent.name": agent_name, "task.type": task_type}
                )

                yield span

                # Mark success
                span.set_attribute("execution.status", "success")

            except Exception as e:
                # Mark failure
                span.set_attribute("execution.status", "error")
                span.set_attribute("error.type", type(e).__name__)
                span.set_attribute("error.message", str(e))
                span.record_exception(e)

                # Increment error counter
                self.agent_error_counter.add(
                    1,
                    {
                        "agent.name": agent_name,
                        "task.type": task_type,
                        "error.type": type(e).__name__,
                    },
                )

                raise

            finally:
                # Record duration
                duration_ms = (time.time() - start_time) * 1000
                self.agent_execution_duration.record(
                    duration_ms, {"agent.name": agent_name, "task.type": task_type}
                )

                span.set_attribute("execution.duration_ms", duration_ms)

    def record_metric(
        self, metric_name: str, value: float, attributes: Optional[Dict[str, str]] = None
    ):
        """Record a custom metric"""
        try:
            counter = self.meter.create_counter(
                name=metric_name, description=f"Custom metric: {metric_name}", unit="1"
            )
            counter.add(value, attributes or {})
        except Exception as e:
            logger.warning("failed_to_record_metric", metric=metric_name, error=str(e))

    def trace_llm_call(
        self, model: str, prompt_tokens: int, completion_tokens: int, latency_ms: float
    ):
        """
        Trace LLM API call (specialized for multi-model scenarios)

        Aligns with Google Vertex AI + AWS Bedrock patterns
        """
        with self.tracer.start_as_current_span("llm.call") as span:
            span.set_attribute("llm.model", model)
            span.set_attribute("llm.prompt_tokens", prompt_tokens)
            span.set_attribute("llm.completion_tokens", completion_tokens)
            span.set_attribute("llm.total_tokens", prompt_tokens + completion_tokens)
            span.set_attribute("llm.latency_ms", latency_ms)

            # Calculate cost (example - adjust for your pricing)
            cost_usd = self._calculate_llm_cost(
                model, prompt_tokens, completion_tokens
            )
            span.set_attribute("llm.cost_usd", cost_usd)

    def _calculate_llm_cost(
        self, model: str, prompt_tokens: int, completion_tokens: int
    ) -> float:
        """Calculate LLM cost (simplified pricing)"""
        # Example pricing (update with actual costs)
        pricing = {
            "claude-3-opus": {"prompt": 15.00, "completion": 75.00},  # per 1M tokens
            "claude-3-sonnet": {"prompt": 3.00, "completion": 15.00},
            "gpt-4": {"prompt": 30.00, "completion": 60.00},
            "gpt-3.5-turbo": {"prompt": 0.50, "completion": 1.50},
        }

        model_pricing = pricing.get(model, {"prompt": 1.0, "completion": 1.0})

        cost = (
            (prompt_tokens / 1_000_000) * model_pricing["prompt"]
            + (completion_tokens / 1_000_000) * model_pricing["completion"]
        )

        return cost

    def shutdown(self):
        """Gracefully shutdown telemetry (flush pending data)"""
        try:
            # Shutdown tracer provider
            if hasattr(self, "tracer"):
                trace.get_tracer_provider().shutdown()

            # Shutdown meter provider
            if hasattr(self, "meter"):
                metrics.get_meter_provider().shutdown()

            logger.info("telemetry_shutdown_complete")

        except Exception as e:
            logger.warning("telemetry_shutdown_error", error=str(e))


# Global telemetry instance (singleton pattern)
_telemetry_instance: Optional[UnifiedTelemetry] = None


def get_telemetry() -> UnifiedTelemetry:
    """Get or create global telemetry instance"""
    global _telemetry_instance

    if _telemetry_instance is None:
        _telemetry_instance = UnifiedTelemetry()

    return _telemetry_instance


def init_telemetry(
    service_name: str = "aican",
    otlp_endpoint: Optional[str] = None,
) -> UnifiedTelemetry:
    """Initialize global telemetry instance"""
    global _telemetry_instance

    _telemetry_instance = UnifiedTelemetry(
        service_name=service_name,
        otlp_endpoint=otlp_endpoint,
    )

    return _telemetry_instance
