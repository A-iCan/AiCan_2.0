#!/usr/bin/env bash
set -euo pipefail

echo "==> CC-3: Adding directive executor + atomic O_APPEND + OTel"

# Create observability module
cat > aican/common/obs.py <<'PY'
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
PY

# Create atomic bus writer
cat > aican/common/bus_writer.py <<'PY'
"""
Atomic Bus Writer
Provides true atomic append operations using O_APPEND + fsync
Thread-safe and crash-safe
"""
import os
import json
from pathlib import Path
from typing import Any
from aican.common.schema_v3 import BusMessageV3


class AtomicBusWriter:
    """
    Thread-safe, crash-safe bus writer using atomic O_APPEND operations

    Key guarantees:
    - Line-atomic writes (entire line or nothing)
    - Thread-safe concurrent writes
    - Crash-safe with fsync
    """

    def __init__(self, bus_file: Path):
        self.bus_file = Path(bus_file)
        self.bus_file.parent.mkdir(parents=True, exist_ok=True)

    def write_message(self, message: BusMessageV3) -> None:
        """
        Write a message to the bus atomically

        Args:
            message: Bus message conforming to v3 schema

        Raises:
            OSError: If write fails
        """
        # Serialize to compact JSON
        json_line = message.model_dump_json(by_alias=True) + "\n"
        json_bytes = json_line.encode("utf-8")

        # Atomic append using O_APPEND + O_WRONLY
        # O_APPEND ensures line-atomic writes at kernel level
        fd = os.open(
            self.bus_file,
            os.O_APPEND | os.O_WRONLY | os.O_CREAT,
            0o644,
        )
        try:
            os.write(fd, json_bytes)
            os.fsync(fd)  # Ensure durability
        finally:
            os.close(fd)

    def write_dict(self, message_dict: dict[str, Any]) -> None:
        """
        Write a raw dict to the bus (for backward compatibility)

        Args:
            message_dict: Dictionary representing a message
        """
        json_line = json.dumps(message_dict, separators=(",", ":")) + "\n"
        json_bytes = json_line.encode("utf-8")

        fd = os.open(
            self.bus_file,
            os.O_APPEND | os.O_WRONLY | os.O_CREAT,
            0o644,
        )
        try:
            os.write(fd, json_bytes)
            os.fsync(fd)
        finally:
            os.close(fd)
PY

# Create directive executor
cat > aican/common/directive_executor.py <<'PY'
"""
Directive Executor
Executes DIRECTIVE messages with allow-listing and idempotency
"""
import subprocess
import hashlib
import json
from pathlib import Path
from typing import Any
from datetime import datetime
from aican.common.schema_v3 import DirectiveMessage, StatusMessage
from aican.common.settings import settings


class DirectiveExecutor:
    """
    Executes DIRECTIVE messages with security and idempotency

    Features:
    - Allow-listed execution modes (local-shell, gh)
    - Idempotency cache to prevent duplicate execution
    - Result tracking and status reporting
    """

    def __init__(self, cache_dir: Path = Path("./.cache/directives")):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.allowed_modes = set(settings.allowed_execution_modes)

    def _is_executed(self, idempotency_key: str) -> bool:
        """Check if directive was already executed"""
        cache_file = self.cache_dir / f"{idempotency_key}.done"
        return cache_file.exists()

    def _mark_executed(self, idempotency_key: str, result: dict[str, Any]) -> None:
        """Mark directive as executed"""
        cache_file = self.cache_dir / f"{idempotency_key}.done"
        cache_file.write_text(json.dumps(result, indent=2))

    def execute(self, directive: DirectiveMessage) -> StatusMessage:
        """
        Execute a DIRECTIVE message

        Args:
            directive: DIRECTIVE message to execute

        Returns:
            STATUS message with execution result
        """
        from aican.common.schema_v3 import create_status

        # Check idempotency
        if self._is_executed(directive.idempotency_key):
            return create_status(
                correlation_id=directive.correlation_id,
                from_agent="CC",
                summary=f"DIRECTIVE {directive.idempotency_key} already executed (cached)",
                pointers=[],
                priority=directive.priority,
            )

        # Validate execution mode
        execution_hint = directive.details.get("execution_hint", "")
        if execution_hint not in self.allowed_modes:
            return create_status(
                correlation_id=directive.correlation_id,
                from_agent="CC",
                summary=f"REJECTED: execution_hint '{execution_hint}' not in allowed modes {self.allowed_modes}",
                pointers=[],
                priority=directive.priority,
            )

        # Execute based on mode
        try:
            if execution_hint == "local-shell":
                result = self._execute_shell(directive)
            elif execution_hint == "gh":
                result = self._execute_gh(directive)
            else:
                result = {"status": "error", "message": f"Unknown mode: {execution_hint}"}

            # Mark as executed
            self._mark_executed(directive.idempotency_key, result)

            # Create status message
            status_summary = f"DIRECTIVE executed: {directive.summary} (status: {result.get('status', 'unknown')})"
            return create_status(
                correlation_id=directive.correlation_id,
                from_agent="CC",
                summary=status_summary,
                pointers=result.get("pointers", []),
                priority=directive.priority,
            )

        except Exception as e:
            error_summary = f"DIRECTIVE failed: {directive.summary} (error: {str(e)})"
            return create_status(
                correlation_id=directive.correlation_id,
                from_agent="CC",
                summary=error_summary,
                pointers=[],
                priority=directive.priority,
            )

    def _execute_shell(self, directive: DirectiveMessage) -> dict[str, Any]:
        """Execute local shell command"""
        cmd = directive.details.get("cmd", "")
        if not cmd:
            return {"status": "error", "message": "No cmd provided"}

        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            timeout=300,  # 5 minute timeout
        )

        return {
            "status": "success" if result.returncode == 0 else "error",
            "returncode": result.returncode,
            "stdout": result.stdout[:1000],  # Limit output
            "stderr": result.stderr[:1000],
            "pointers": [],
        }

    def _execute_gh(self, directive: DirectiveMessage) -> dict[str, Any]:
        """Execute gh CLI command"""
        cmd = directive.details.get("cmd", "")
        if not cmd or not cmd.startswith("gh "):
            return {"status": "error", "message": "Invalid gh command"}

        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            timeout=300,
        )

        return {
            "status": "success" if result.returncode == 0 else "error",
            "returncode": result.returncode,
            "stdout": result.stdout[:1000],
            "stderr": result.stderr[:1000],
            "pointers": [],
        }
PY

# Update common __init__.py to include new modules
cat > aican/common/__init__.py <<'PY'
"""
AiCan Common Utilities
Shared settings, schemas, observability, and execution
"""
from aican.common.settings import settings, AiCanSettings
from aican.common.schema_v3 import (
    BusMessageV3,
    DirectiveMessage,
    AckMessage,
    StatusMessage,
    CoordinationMessage,
    create_ack,
    create_status,
)
from aican.common.obs import init_observability
from aican.common.bus_writer import AtomicBusWriter
from aican.common.directive_executor import DirectiveExecutor

__all__ = [
    "settings",
    "AiCanSettings",
    "BusMessageV3",
    "DirectiveMessage",
    "AckMessage",
    "StatusMessage",
    "CoordinationMessage",
    "create_ack",
    "create_status",
    "init_observability",
    "AtomicBusWriter",
    "DirectiveExecutor",
]
PY

# Create atomic write test
cat > tests/test_atomic_write.py <<'PY'
"""
Test atomic bus writes under concurrent load
"""
import json
import threading
from pathlib import Path
from aican.common.bus_writer import AtomicBusWriter
from aican.common.schema_v3 import create_status


def test_atomic_write_concurrency(tmp_path: Path):
    """
    Test that concurrent writes are atomic (no partial lines or corruption)
    """
    bus_file = tmp_path / "test_bus.jsonl"
    writer = AtomicBusWriter(bus_file)

    N = 100  # Number of concurrent writes
    results = []

    def write_message(i: int):
        msg = create_status(
            correlation_id=f"test-{i}",
            from_agent="test",
            summary=f"message-{i}",
            pointers=[],
        )
        writer.write_message(msg)
        results.append(i)

    # Launch concurrent writes
    threads = [threading.Thread(target=write_message, args=(i,)) for i in range(N)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    # Verify all writes succeeded
    assert len(results) == N

    # Verify file integrity
    lines = bus_file.read_text().strip().splitlines()
    assert len(lines) == N, f"Expected {N} lines, got {len(lines)}"

    # Verify each line is valid JSON
    for line in lines:
        msg = json.loads(line)
        assert msg["schema"] == "v3"
        assert msg["type"] == "STATUS"


def test_atomic_write_idempotency(tmp_path: Path):
    """
    Test that idempotency key prevents duplicate execution
    """
    from aican.common.directive_executor import DirectiveExecutor
    from aican.common.schema_v3 import DirectiveMessage

    executor = DirectiveExecutor(cache_dir=tmp_path / "cache")

    directive = DirectiveMessage(
        idempotency_key="test-directive-1",
        correlation_id="test-corr-1",
        **{"from": "test"},
        to=["CC"],
        summary="test directive",
        details={"execution_hint": "local-shell", "cmd": "echo hello"},
    )

    # Execute first time
    result1 = executor.execute(directive)
    assert "executed" in result1.summary.lower() or "success" in result1.summary.lower()

    # Execute second time - should be cached
    result2 = executor.execute(directive)
    assert "cached" in result2.summary.lower() or "already executed" in result2.summary.lower()
PY

echo "✅ CC-3 Complete: Directive executor + atomic writes + OTel implemented"
