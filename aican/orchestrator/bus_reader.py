"""
Bus Reader with OpenTelemetry Instrumentation

Implements the ACK→EXEC→STATUS workflow with structured logging and OTel tracing.

Key Features:
- Structured JSON logs with correlation_id and idempotency_key
- OpenTelemetry spans for read→ack→execute→status workflow
- Metrics: ack_latency_ms, exec_latency_ms, errors_total
- Configurable via OTEL_SERVICE_NAME environment variable

Usage:
    from aican.orchestrator.bus_reader import BusReader

    reader = BusReader()
    await reader.process_message_workflow(message)
"""

import asyncio
import json
import logging
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Optional

import structlog
from opentelemetry import metrics, trace
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from aican.orchestrator.bus_client import BusClient

# Configure structured logging
structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.JSONRenderer(),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
    context_class=dict,
    logger_factory=structlog.PrintLoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()


class BusReader:
    """
    Bus Reader with OpenTelemetry instrumentation for ACK→EXEC→STATUS workflow.

    Provides structured logging and distributed tracing for message processing.
    """

    def __init__(
        self,
        bus_path: Optional[str] = None,
        agent_id: str = "aican-l2-bus-reader",
        otel_endpoint: Optional[str] = None,
    ):
        """
        Initialize BusReader with OpenTelemetry configuration.

        Args:
            bus_path: Path to message bus JSONL file
            agent_id: Agent identifier for logging and tracing
            otel_endpoint: OpenTelemetry collector endpoint (default: localhost:4317)
        """
        self.agent_id = agent_id

        # Initialize bus client
        self.bus_client = BusClient(bus_path=bus_path, agent_id=agent_id)

        # Configure OpenTelemetry
        self._setup_otel(otel_endpoint)

        # Get tracer and meter
        self.tracer = trace.get_tracer(__name__)
        self.meter = metrics.get_meter(__name__)

        # Initialize metrics
        self._setup_metrics()

        logger.info(
            "bus_reader_initialized",
            agent_id=agent_id,
            service_name=os.getenv("OTEL_SERVICE_NAME", agent_id),
        )

    def _setup_otel(self, endpoint: Optional[str] = None) -> None:
        """
        Configure OpenTelemetry tracing and metrics.

        Args:
            endpoint: OTLP collector endpoint (default: localhost:4317)
        """
        # Get service name from environment or use agent_id
        service_name = os.getenv("OTEL_SERVICE_NAME", self.agent_id)

        # Create resource
        resource = Resource.create(
            {
                "service.name": service_name,
                "service.version": "1.0.0",
                "deployment.environment": os.getenv("ENVIRONMENT", "development"),
            }
        )

        # Set up tracing
        if endpoint is None:
            endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317")

        # Configure trace provider
        trace_provider = TracerProvider(resource=resource)

        # Only configure OTLP exporter if endpoint is accessible
        # For local development, we'll just use the console
        if os.getenv("OTEL_EXPORTER_OTLP_TRACES_ENABLED", "false").lower() == "true":
            span_exporter = OTLPSpanExporter(endpoint=endpoint, insecure=True)
            trace_provider.add_span_processor(BatchSpanProcessor(span_exporter))

        trace.set_tracer_provider(trace_provider)

        # Configure metrics provider
        metric_reader = None
        if os.getenv("OTEL_EXPORTER_OTLP_METRICS_ENABLED", "false").lower() == "true":
            metric_exporter = OTLPMetricExporter(endpoint=endpoint, insecure=True)
            metric_reader = PeriodicExportingMetricReader(metric_exporter, export_interval_millis=5000)

        meter_provider = MeterProvider(
            resource=resource,
            metric_readers=[metric_reader] if metric_reader else [],
        )
        metrics.set_meter_provider(meter_provider)

    def _setup_metrics(self) -> None:
        """Initialize OpenTelemetry metrics."""
        # Latency histograms
        self.ack_latency = self.meter.create_histogram(
            name="ack_latency_ms",
            description="Time taken to acknowledge a message in milliseconds",
            unit="ms",
        )

        self.exec_latency = self.meter.create_histogram(
            name="exec_latency_ms",
            description="Time taken to execute a message in milliseconds",
            unit="ms",
        )

        self.status_latency = self.meter.create_histogram(
            name="status_latency_ms",
            description="Time taken to post status in milliseconds",
            unit="ms",
        )

        # Error counter
        self.errors_total = self.meter.create_counter(
            name="errors_total",
            description="Total number of errors encountered",
            unit="1",
        )

        # Message counters
        self.messages_processed = self.meter.create_counter(
            name="messages_processed_total",
            description="Total number of messages processed",
            unit="1",
        )

        self.messages_acked = self.meter.create_counter(
            name="messages_acked_total",
            description="Total number of messages acknowledged",
            unit="1",
        )

    async def read_message(
        self,
        correlation_id: Optional[str] = None,
        timeout: float = 30.0,
    ) -> Optional[Dict[str, Any]]:
        """
        Read a message from the bus with tracing.

        Args:
            correlation_id: Optional correlation ID to filter messages
            timeout: Timeout in seconds

        Returns:
            Message dictionary or None if timeout
        """
        with self.tracer.start_as_current_span("bus_read") as span:
            span.set_attribute("correlation_id", correlation_id or "none")
            span.set_attribute("timeout", timeout)

            start_time = time.time()

            try:
                message = await self.bus_client.wait_for_response(
                    correlation_id=correlation_id,
                    timeout=timeout,
                )

                read_latency_ms = (time.time() - start_time) * 1000

                if message:
                    span.set_attribute("message_type", message.get("type", "unknown"))
                    span.set_attribute("from_agent", message.get("from", "unknown"))

                    logger.info(
                        "bus_message_read",
                        correlation_id=message.get("correlation_id"),
                        idempotency_key=message.get("event_id"),
                        message_type=message.get("type"),
                        from_agent=message.get("from"),
                        latency_ms=read_latency_ms,
                    )
                else:
                    logger.warning(
                        "bus_read_timeout",
                        correlation_id=correlation_id,
                        timeout=timeout,
                        latency_ms=read_latency_ms,
                    )

                return message

            except Exception as e:
                span.record_exception(e)
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))

                self.errors_total.add(1, {"phase": "read", "error_type": type(e).__name__})

                logger.error(
                    "bus_read_error",
                    correlation_id=correlation_id,
                    error=str(e),
                    error_type=type(e).__name__,
                )
                raise

    async def acknowledge_message(
        self,
        message: Dict[str, Any],
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Acknowledge a message (ACK phase) with tracing and metrics.

        Args:
            message: Original message to acknowledge
            idempotency_key: Optional idempotency key for deduplication

        Returns:
            ACK message posted to bus
        """
        if idempotency_key is None:
            idempotency_key = f"ack-{message.get('event_id', str(uuid.uuid4()))}"

        correlation_id = message.get("correlation_id", str(uuid.uuid4()))

        with self.tracer.start_as_current_span("bus_ack") as span:
            span.set_attribute("correlation_id", correlation_id)
            span.set_attribute("idempotency_key", idempotency_key)
            span.set_attribute("original_message_type", message.get("type", "unknown"))

            start_time = time.time()

            try:
                ack_message = await self.bus_client.post_message(
                    from_agent=self.agent_id,
                    to=message.get("from", "ALL"),
                    priority=message.get("priority", "P2"),
                    msg_type="ACK",
                    correlation_id=correlation_id,
                    event_id=idempotency_key,
                    payload={
                        "original_event_id": message.get("event_id"),
                        "ack_timestamp": datetime.now(timezone.utc).isoformat(),
                        "status": "acknowledged",
                    },
                )

                ack_latency_ms = (time.time() - start_time) * 1000
                self.ack_latency.record(ack_latency_ms, {"message_type": message.get("type", "unknown")})
                self.messages_acked.add(1, {"message_type": message.get("type", "unknown")})

                logger.info(
                    "bus_message_acked",
                    correlation_id=correlation_id,
                    idempotency_key=idempotency_key,
                    original_event_id=message.get("event_id"),
                    latency_ms=ack_latency_ms,
                )

                return ack_message

            except Exception as e:
                span.record_exception(e)
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))

                self.errors_total.add(1, {"phase": "ack", "error_type": type(e).__name__})

                logger.error(
                    "bus_ack_error",
                    correlation_id=correlation_id,
                    idempotency_key=idempotency_key,
                    error=str(e),
                    error_type=type(e).__name__,
                )
                raise

    async def execute_message(
        self,
        message: Dict[str, Any],
        executor: Callable[[Dict[str, Any]], Any],
        idempotency_key: Optional[str] = None,
    ) -> Any:
        """
        Execute message processing logic (EXEC phase) with tracing and metrics.

        Args:
            message: Message to execute
            executor: Async callable that processes the message
            idempotency_key: Optional idempotency key

        Returns:
            Execution result
        """
        if idempotency_key is None:
            idempotency_key = f"exec-{message.get('event_id', str(uuid.uuid4()))}"

        correlation_id = message.get("correlation_id", str(uuid.uuid4()))

        with self.tracer.start_as_current_span("bus_execute") as span:
            span.set_attribute("correlation_id", correlation_id)
            span.set_attribute("idempotency_key", idempotency_key)
            span.set_attribute("message_type", message.get("type", "unknown"))

            start_time = time.time()

            try:
                logger.info(
                    "bus_execution_started",
                    correlation_id=correlation_id,
                    idempotency_key=idempotency_key,
                    message_type=message.get("type"),
                )

                result = await executor(message)

                exec_latency_ms = (time.time() - start_time) * 1000
                self.exec_latency.record(exec_latency_ms, {"message_type": message.get("type", "unknown")})

                span.set_attribute("execution_success", True)
                span.set_attribute("execution_latency_ms", exec_latency_ms)

                logger.info(
                    "bus_execution_completed",
                    correlation_id=correlation_id,
                    idempotency_key=idempotency_key,
                    latency_ms=exec_latency_ms,
                    success=True,
                )

                return result

            except Exception as e:
                exec_latency_ms = (time.time() - start_time) * 1000

                span.record_exception(e)
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                span.set_attribute("execution_success", False)

                self.errors_total.add(1, {"phase": "execute", "error_type": type(e).__name__})

                logger.error(
                    "bus_execution_failed",
                    correlation_id=correlation_id,
                    idempotency_key=idempotency_key,
                    error=str(e),
                    error_type=type(e).__name__,
                    latency_ms=exec_latency_ms,
                )
                raise

    async def post_status(
        self,
        message: Dict[str, Any],
        status: str,
        result: Optional[Any] = None,
        error: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Post execution status (STATUS phase) with tracing and metrics.

        Args:
            message: Original message
            status: Status string (SUCCESS, FAILED, IN_PROGRESS)
            result: Optional execution result
            error: Optional error message
            idempotency_key: Optional idempotency key

        Returns:
            STATUS message posted to bus
        """
        if idempotency_key is None:
            idempotency_key = f"status-{message.get('event_id', str(uuid.uuid4()))}"

        correlation_id = message.get("correlation_id", str(uuid.uuid4()))

        with self.tracer.start_as_current_span("bus_status") as span:
            span.set_attribute("correlation_id", correlation_id)
            span.set_attribute("idempotency_key", idempotency_key)
            span.set_attribute("status", status)

            start_time = time.time()

            try:
                status_message = await self.bus_client.post_message(
                    from_agent=self.agent_id,
                    to=message.get("from", "ALL"),
                    priority=message.get("priority", "P2"),
                    msg_type="STATUS",
                    correlation_id=correlation_id,
                    event_id=idempotency_key,
                    payload={
                        "original_event_id": message.get("event_id"),
                        "status": status,
                        "result": result,
                        "error": error,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    },
                )

                status_latency_ms = (time.time() - start_time) * 1000
                self.status_latency.record(status_latency_ms, {"status": status})

                logger.info(
                    "bus_status_posted",
                    correlation_id=correlation_id,
                    idempotency_key=idempotency_key,
                    status=status,
                    has_error=error is not None,
                    latency_ms=status_latency_ms,
                )

                return status_message

            except Exception as e:
                span.record_exception(e)
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))

                self.errors_total.add(1, {"phase": "status", "error_type": type(e).__name__})

                logger.error(
                    "bus_status_error",
                    correlation_id=correlation_id,
                    idempotency_key=idempotency_key,
                    error=str(e),
                    error_type=type(e).__name__,
                )
                raise

    async def process_message_workflow(
        self,
        message: Dict[str, Any],
        executor: Callable[[Dict[str, Any]], Any],
    ) -> Dict[str, Any]:
        """
        Process a message through the complete ACK→EXEC→STATUS workflow.

        This is the main entry point for message processing with full
        OpenTelemetry instrumentation.

        Args:
            message: Message to process
            executor: Async callable that processes the message

        Returns:
            Final STATUS message
        """
        correlation_id = message.get("correlation_id", str(uuid.uuid4()))

        with self.tracer.start_as_current_span("bus_message_workflow") as span:
            span.set_attribute("correlation_id", correlation_id)
            span.set_attribute("message_type", message.get("type", "unknown"))
            span.set_attribute("from_agent", message.get("from", "unknown"))

            workflow_start = time.time()

            try:
                logger.info(
                    "bus_workflow_started",
                    correlation_id=correlation_id,
                    message_type=message.get("type"),
                    from_agent=message.get("from"),
                )

                # Phase 1: ACK
                await self.acknowledge_message(message)

                # Phase 2: EXEC
                result = await self.execute_message(message, executor)

                # Phase 3: STATUS (SUCCESS)
                status_msg = await self.post_status(
                    message,
                    status="SUCCESS",
                    result=result,
                )

                workflow_latency_ms = (time.time() - workflow_start) * 1000
                self.messages_processed.add(1, {"status": "success"})

                span.set_attribute("workflow_success", True)
                span.set_attribute("workflow_latency_ms", workflow_latency_ms)

                logger.info(
                    "bus_workflow_completed",
                    correlation_id=correlation_id,
                    status="SUCCESS",
                    latency_ms=workflow_latency_ms,
                )

                return status_msg

            except Exception as e:
                workflow_latency_ms = (time.time() - workflow_start) * 1000

                span.record_exception(e)
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                span.set_attribute("workflow_success", False)

                self.messages_processed.add(1, {"status": "failed"})

                # Phase 3: STATUS (FAILED)
                status_msg = await self.post_status(
                    message,
                    status="FAILED",
                    error=str(e),
                )

                logger.error(
                    "bus_workflow_failed",
                    correlation_id=correlation_id,
                    error=str(e),
                    error_type=type(e).__name__,
                    latency_ms=workflow_latency_ms,
                )

                return status_msg


# Module-level singleton
_bus_reader: Optional[BusReader] = None


def get_bus_reader(
    bus_path: Optional[str] = None,
    agent_id: str = "aican-l2-bus-reader",
) -> BusReader:
    """
    Get or create shared BusReader instance.

    Args:
        bus_path: Optional bus file path
        agent_id: Agent identifier

    Returns:
        BusReader instance
    """
    global _bus_reader

    if _bus_reader is None:
        _bus_reader = BusReader(bus_path=bus_path, agent_id=agent_id)

    return _bus_reader
