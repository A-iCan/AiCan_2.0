#!/usr/bin/env python3
"""
Example usage of BusReader with OpenTelemetry instrumentation.

Demonstrates:
- Structured logging with correlation_id and idempotency_key
- OTel spans for ACK→EXEC→STATUS workflow
- OTel metrics (ack_latency_ms, exec_latency_ms, errors_total)
- Configuration via OTEL_SERVICE_NAME environment variable

Usage:
    # Basic usage (console output only)
    OTEL_SERVICE_NAME=aican-l2-bus-reader python3 examples/bus_reader_otel_demo.py

    # With OTLP exporter (requires collector running)
    OTEL_SERVICE_NAME=aican-l2-bus-reader \
    OTEL_EXPORTER_OTLP_TRACES_ENABLED=true \
    OTEL_EXPORTER_OTLP_METRICS_ENABLED=true \
    OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317 \
    python3 examples/bus_reader_otel_demo.py
"""

import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from aican.orchestrator.bus_reader import BusReader


async def demo_executor(message: dict) -> dict:
    """
    Example executor function that processes a message.

    In a real implementation, this would contain your business logic.
    """
    print(f"\n📋 Executing task: {message.get('payload', {}).get('task_name', 'unknown')}")

    # Simulate some work
    await asyncio.sleep(0.1)

    # Return result
    return {
        "status": "completed",
        "processed_items": 42,
        "processing_time_ms": 100,
    }


async def demo_failing_executor(message: dict) -> dict:
    """Example executor that fails to demonstrate error handling."""
    print(f"\n❌ Simulating failure for: {message.get('payload', {}).get('task_name', 'unknown')}")
    raise ValueError("Simulated processing error")


async def main():
    """Run bus reader demonstration."""
    print("=" * 80)
    print("BusReader OpenTelemetry Instrumentation Demo")
    print("=" * 80)

    # Check configuration
    service_name = os.getenv("OTEL_SERVICE_NAME", "aican-l2-bus-reader")
    traces_enabled = os.getenv("OTEL_EXPORTER_OTLP_TRACES_ENABLED", "false") == "true"
    metrics_enabled = os.getenv("OTEL_EXPORTER_OTLP_METRICS_ENABLED", "false") == "true"
    otlp_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317")

    print(f"\n📊 Configuration:")
    print(f"   Service Name: {service_name}")
    print(f"   OTLP Traces:  {'✓ Enabled' if traces_enabled else '✗ Disabled (console only)'}")
    print(f"   OTLP Metrics: {'✓ Enabled' if metrics_enabled else '✗ Disabled (console only)'}")
    if traces_enabled or metrics_enabled:
        print(f"   OTLP Endpoint: {otlp_endpoint}")
    print()

    # Create temporary bus file
    with tempfile.NamedTemporaryFile(mode="w", suffix=".jsonl", delete=False) as f:
        bus_path = f.name

    try:
        print(f"🚌 Bus file: {bus_path}\n")

        # Initialize BusReader
        reader = BusReader(bus_path=bus_path, agent_id="demo-agent")

        print("=" * 80)
        print("Demo 1: Successful Message Processing")
        print("=" * 80)

        # Create a test message
        test_message = {
            "from": "orchestrator",
            "to": "demo-agent",
            "type": "TASK",
            "correlation_id": "demo-corr-001",
            "event_id": "demo-event-001",
            "priority": "P1",
            "payload": {
                "task_name": "process_data",
                "data": {"items": [1, 2, 3, 4, 5]},
            },
        }

        print(f"\n📨 Processing message:")
        print(f"   Type: {test_message['type']}")
        print(f"   Correlation ID: {test_message['correlation_id']}")
        print(f"   Priority: {test_message['priority']}")

        # Process through full ACK→EXEC→STATUS workflow
        status_msg = await reader.process_message_workflow(test_message, demo_executor)

        print(f"\n✅ Workflow completed!")
        print(f"   Final status: {status_msg['payload']['status']}")
        print(f"   Result: {status_msg['payload'].get('result', {})}")

        # Show bus contents
        print(f"\n📝 Messages written to bus:")
        with open(bus_path, "r") as f:
            for i, line in enumerate(f, 1):
                msg = json.loads(line)
                print(f"   {i}. {msg['type']}: {msg.get('correlation_id', 'N/A')}")

        print("\n" + "=" * 80)
        print("Demo 2: Failed Message Processing (Error Handling)")
        print("=" * 80)

        # Create another test message that will fail
        failing_message = {
            "from": "orchestrator",
            "to": "demo-agent",
            "type": "TASK",
            "correlation_id": "demo-corr-002",
            "event_id": "demo-event-002",
            "priority": "P0",
            "payload": {
                "task_name": "failing_task",
            },
        }

        print(f"\n📨 Processing failing message:")
        print(f"   Correlation ID: {failing_message['correlation_id']}")

        # Process failing message
        status_msg = await reader.process_message_workflow(
            failing_message, demo_failing_executor
        )

        print(f"\n⚠️  Workflow completed with error!")
        print(f"   Final status: {status_msg['payload']['status']}")
        print(f"   Error: {status_msg['payload'].get('error', 'N/A')}")

        print("\n" + "=" * 80)
        print("Demo 3: Structured Logs Analysis")
        print("=" * 80)

        print(f"\n📊 Log fields included in every record:")
        print(f"   ✓ correlation_id - Links related messages")
        print(f"   ✓ idempotency_key - Prevents duplicate processing")
        print(f"   ✓ event - Structured event name")
        print(f"   ✓ level - Log level (info, error, etc.)")
        print(f"   ✓ timestamp - ISO 8601 timestamp")

        print(f"\n📈 OpenTelemetry Metrics Collected:")
        print(f"   ✓ ack_latency_ms - Time to acknowledge message")
        print(f"   ✓ exec_latency_ms - Time to execute message")
        print(f"   ✓ status_latency_ms - Time to post status")
        print(f"   ✓ errors_total - Error counter with phase and type")
        print(f"   ✓ messages_processed_total - Total messages processed")
        print(f"   ✓ messages_acked_total - Total messages acknowledged")

        print(f"\n🔍 OpenTelemetry Spans Created:")
        print(f"   ✓ bus_message_workflow - Top-level workflow span")
        print(f"   ├── bus_ack - Acknowledgment phase")
        print(f"   ├── bus_execute - Execution phase")
        print(f"   └── bus_status - Status posting phase")

        print("\n" + "=" * 80)
        print("✅ Demo Complete!")
        print("=" * 80)

        if traces_enabled or metrics_enabled:
            print(f"\n📤 Traces and metrics sent to: {otlp_endpoint}")
            print(
                f"   Check your observability backend (Jaeger, Prometheus, etc.) for data"
            )
        else:
            print(f"\n💡 Tip: Enable OTLP export to send traces/metrics to a collector:")
            print(f"   export OTEL_EXPORTER_OTLP_TRACES_ENABLED=true")
            print(f"   export OTEL_EXPORTER_OTLP_METRICS_ENABLED=true")
            print(f"   export OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317")

    finally:
        # Cleanup
        if os.path.exists(bus_path):
            print(f"\n🧹 Cleaning up: {bus_path}")
            os.remove(bus_path)


if __name__ == "__main__":
    # Ensure OTEL_SERVICE_NAME is set
    if "OTEL_SERVICE_NAME" not in os.environ:
        os.environ["OTEL_SERVICE_NAME"] = "aican-l2-bus-reader"

    asyncio.run(main())
