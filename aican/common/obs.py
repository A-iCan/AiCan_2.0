"""
OpenTelemetry Observability Module
Provides tracing and metrics for AiCan agents
Implements Golden Signals: Latency, Traffic, Errors, Saturation
"""
from typing import Optional
from opentelemetry import trace, metrics
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor, ConsoleSpanExporter
from opentelemetry.sdk.metrics.export import (
    PeriodicExportingMetricReader,
    ConsoleMetricExporter,
)

try:
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.exporter.otlp.proto.http.metric_exporter import (
        OTLPMetricExporter,
    )

    OTLP_AVAILABLE = True
except ImportError:
    OTLPSpanExporter = None  # type: ignore
    OTLPMetricExporter = None  # type: ignore
    OTLP_AVAILABLE = False


def init_observability(
    service_name: str = "aican-l2",
    otel_endpoint: Optional[str] = None,
) -> tuple[trace.Tracer, metrics.Meter]:
    """
    Initialize OpenTelemetry tracing and metrics

    Args:
        service_name: Service identifier for telemetry
        otel_endpoint: Optional OTLP endpoint (e.g., http://localhost:4318)

    Returns:
        Tuple of (tracer, meter) for instrumentation
    """
    resource = Resource.create({"service.name": service_name})

    # Setup tracing
    tracer_provider = TracerProvider(resource=resource)

    if otel_endpoint and OTLP_AVAILABLE:
        # Use OTLP exporter if endpoint provided
        span_exporter = OTLPSpanExporter(endpoint=f"{otel_endpoint}/v1/traces")
        tracer_provider.add_span_processor(SimpleSpanProcessor(span_exporter))
    else:
        # Fallback to console exporter
        tracer_provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))

    trace.set_tracer_provider(tracer_provider)

    # Setup metrics
    if otel_endpoint and OTLP_AVAILABLE:
        metric_exporter = OTLPMetricExporter(endpoint=f"{otel_endpoint}/v1/metrics")
        metric_reader = PeriodicExportingMetricReader(metric_exporter)
    else:
        metric_reader = PeriodicExportingMetricReader(ConsoleMetricExporter())

    meter_provider = MeterProvider(resource=resource, metric_readers=[metric_reader])
    metrics.set_meter_provider(meter_provider)

    # Return tracer and meter instances
    tracer = trace.get_tracer(service_name)
    meter = metrics.get_meter(service_name)

    return tracer, meter
