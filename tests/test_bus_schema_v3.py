"""
Comprehensive Tests for Bus Schema v3

Tests production-grade event-driven coordination with:
- Idempotency key handling
- Priority-based message filtering
- Pointers-only validation (no embedded payloads)
- CloudEvents-inspired structure
- Actor/target routing

Based on best practices from AWS EventBridge, Google Cloud EventArc,
and CNCF CloudEvents specification.
"""

import asyncio
import json
import pytest
import tempfile
from pathlib import Path
from datetime import datetime, timezone

from aican.orchestrator.bus_schema_v3 import (
    BusMessageV3,
    Actor,
    Priority,
    MessageType,
    create_status_message,
    create_coordination_message,
    create_ack_message
)
from aican.orchestrator.bus_client import BusClientV3


class TestBusMessageV3Schema:
    """Test schema v3 message structure and validation."""

    def test_minimal_valid_message(self):
        """Test creating a minimal valid message."""
        msg = BusMessageV3(
            type=MessageType.STATUS,
            priority=Priority.P2,
            actor=Actor.CC,
            correlation_id="test-001",
            idempotency_key="idem-001",
            target=["ALL"]
        )

        assert msg.schema == "v3"
        assert msg.type == "STATUS"
        assert msg.priority == "P2"
        assert msg.actor == "CC"
        assert msg.correlation_id == "test-001"
        assert msg.idempotency_key == "idem-001"
        assert msg.target == ["ALL"]
        assert msg.timestamp is not None

    def test_full_message_with_pointers(self):
        """Test creating a full message with all fields."""
        msg = BusMessageV3(
            type=MessageType.COORDINATION,
            priority=Priority.P0,
            actor=Actor.CG,
            correlation_id="coord-123",
            idempotency_key="idem-456",
            target=["CC", "CU"],
            event="coordination:validate-deployment",
            pointers={
                "issue": "https://github.com/A-iCan/AiCan_2.0/issues/525",
                "pr": "https://github.com/A-iCan/AiCan_2.0/pull/123",
                "workflow": "https://github.com/A-iCan/AiCan_2.0/actions/runs/789"
            },
            metadata={"sop_version": "v22.2.3", "session_id": "xyz"},
            notes="P0: Critical deployment validation required"
        )

        assert msg.event == "coordination:validate-deployment"
        assert len(msg.pointers) == 3
        assert msg.pointers["issue"].startswith("https://")
        assert msg.metadata["sop_version"] == "v22.2.3"
        assert msg.notes == "P0: Critical deployment validation required"

    def test_auto_generated_fields(self):
        """Test that correlation_id, idempotency_key, and timestamp are auto-generated."""
        msg = BusMessageV3(
            type=MessageType.STATUS,
            priority=Priority.P2,
            actor=Actor.CC,
            target=["ALL"]
        )

        # Should have auto-generated values
        assert msg.correlation_id.startswith("corr-")
        assert msg.idempotency_key.startswith("idem-")
        assert msg.timestamp.endswith("Z")  # ISO 8601 with Z suffix

    def test_invalid_schema_version(self):
        """Test that invalid schema version raises error."""
        with pytest.raises(ValueError, match="Schema must be 'v3'"):
            BusMessageV3(
                schema="v2",  # Invalid
                type=MessageType.STATUS,
                priority=Priority.P2,
                actor=Actor.CC,
                correlation_id="test-001",
                idempotency_key="idem-001",
                target=["ALL"]
            )

    def test_invalid_pointer_not_url(self):
        """Test that non-URL pointers raise error."""
        with pytest.raises(ValueError, match="must be a URL or file path"):
            BusMessageV3(
                type=MessageType.STATUS,
                priority=Priority.P2,
                actor=Actor.CC,
                correlation_id="test-001",
                idempotency_key="idem-001",
                target=["ALL"],
                pointers={"invalid": "not-a-url"}  # Invalid: not URL or path
            )

    def test_pointers_accept_various_url_schemes(self):
        """Test that pointers accept http, https, file, and absolute/relative paths."""
        msg = BusMessageV3(
            type=MessageType.STATUS,
            priority=Priority.P2,
            actor=Actor.CC,
            correlation_id="test-001",
            idempotency_key="idem-001",
            target=["ALL"],
            pointers={
                "http_url": "http://example.com/resource",
                "https_url": "https://example.com/resource",
                "file_url": "file:///tmp/file.txt",
                "absolute_path": "/home/user/file.txt",
                "relative_path": "./relative/file.txt"
            }
        )

        assert len(msg.pointers) == 5

    def test_json_serialization_deserialization(self):
        """Test converting message to/from JSON."""
        original = BusMessageV3(
            type=MessageType.COORDINATION,
            priority=Priority.P1,
            actor=Actor.CC,
            correlation_id="test-json",
            idempotency_key="idem-json",
            target=["CU"],
            event="test:json-conversion",
            pointers={"test": "https://example.com/test"},
            metadata={"version": "1.0"},
            notes="Test JSON conversion"
        )

        # Serialize to JSON
        json_str = original.to_json()
        assert isinstance(json_str, str)

        # Deserialize from JSON
        restored = BusMessageV3.from_json(json_str)

        # Verify all fields match
        assert restored.schema == original.schema
        assert restored.type == original.type
        assert restored.priority == original.priority
        assert restored.actor == original.actor
        assert restored.correlation_id == original.correlation_id
        assert restored.idempotency_key == original.idempotency_key
        assert restored.target == original.target
        assert restored.event == original.event
        assert restored.pointers == original.pointers
        assert restored.metadata == original.metadata
        assert restored.notes == original.notes

    def test_cloudevents_id_uniqueness(self):
        """Test that CloudEvents ID is unique per message."""
        msg1 = BusMessageV3(
            type=MessageType.STATUS,
            priority=Priority.P2,
            actor=Actor.CC,
            correlation_id="test-001",
            idempotency_key="idem-001",
            target=["ALL"]
        )

        msg2 = BusMessageV3(
            type=MessageType.STATUS,
            priority=Priority.P2,
            actor=Actor.CC,
            correlation_id="test-001",
            idempotency_key="idem-002",  # Different idempotency key
            target=["ALL"]
        )

        # CloudEvents IDs should be different
        assert msg1.get_cloudevents_id() != msg2.get_cloudevents_id()

    def test_idempotency_validation(self):
        """Test idempotency key validation."""
        msg = BusMessageV3(
            type=MessageType.STATUS,
            priority=Priority.P2,
            actor=Actor.CC,
            correlation_id="test-001",
            idempotency_key="idem-test",
            target=["ALL"]
        )

        processed_keys = set()

        # First check: should be new
        assert msg.validate_idempotency(processed_keys) is True

        # Add to processed
        processed_keys.add(msg.idempotency_key)

        # Second check: should be duplicate
        assert msg.validate_idempotency(processed_keys) is False


class TestBusMessageHelpers:
    """Test helper functions for creating common message types."""

    def test_create_status_message(self):
        """Test creating a status message helper."""
        msg = create_status_message(
            actor=Actor.CC,
            correlation_id="status-001",
            priority=Priority.P1,
            status="complete",
            pointers={"issue": "https://github.com/example/repo/issues/1"},
            target=["ALL"],
            notes="Task completed successfully"
        )

        assert msg.type == "STATUS"
        assert msg.event == "task:complete"
        assert msg.priority == "P1"
        assert msg.metadata["sop_version"] == "v22.2.3"

    def test_create_coordination_message(self):
        """Test creating a coordination message helper."""
        msg = create_coordination_message(
            actor=Actor.CG,
            correlation_id="coord-001",
            priority=Priority.P0,
            directive="validate-deployment",
            pointers={"deployment": "https://example.com/deploy"},
            target=["CC", "CU"],
            notes="P0: Validate before go-live"
        )

        assert msg.type == "COORDINATION"
        assert msg.event == "coordination:validate-deployment"
        assert msg.priority == "P0"
        assert msg.metadata["directive"] == "validate-deployment"

    def test_create_ack_message(self):
        """Test creating an ACK message helper."""
        msg = create_ack_message(
            actor=Actor.CU,
            correlation_id="ack-001",
            priority=Priority.P1,
            pointers={"original_message": "https://example.com/msg"},
            target=["ALL"],
            notes="Acknowledged, starting work"
        )

        assert msg.type == "ACK"
        assert msg.event == "coordination:ack"
        assert msg.priority == "P1"


class TestBusClientV3:
    """Test BusClientV3 for production-grade event-driven coordination."""

    @pytest.fixture
    def temp_bus_file(self):
        """Create a temporary bus file for testing."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.jsonl') as f:
            yield f.name
        # Cleanup
        Path(f.name).unlink(missing_ok=True)

    @pytest.mark.asyncio
    async def test_post_message_v3(self, temp_bus_file):
        """Test posting schema v3 message to bus."""
        client = BusClientV3(bus_path=temp_bus_file, actor=Actor.CC)

        msg = await client.post_message_v3(
            msg_type=MessageType.STATUS,
            priority=Priority.P1,
            correlation_id="test-post-001",
            pointers={"issue": "https://github.com/example/repo/issues/1"},
            notes="Test post"
        )

        # Verify message was posted
        assert msg.actor == Actor.CC
        assert msg.correlation_id == "test-post-001"

        # Verify file contains the message
        with open(temp_bus_file, 'r') as f:
            lines = f.readlines()
            assert len(lines) == 1
            data = json.loads(lines[0])
            assert data["schema"] == "v3"
            assert data["correlation_id"] == "test-post-001"

    @pytest.mark.asyncio
    async def test_post_status_v3(self, temp_bus_file):
        """Test posting a STATUS message."""
        client = BusClientV3(bus_path=temp_bus_file, actor=Actor.CC)

        msg = await client.post_status_v3(
            correlation_id="status-001",
            priority=Priority.P2,
            status="in_progress",
            pointers={"task": "https://example.com/task/123"},
            notes="Task in progress"
        )

        assert msg.type == "STATUS"
        assert msg.event == "task:in_progress"

    @pytest.mark.asyncio
    async def test_post_coordination_v3(self, temp_bus_file):
        """Test posting a COORDINATION message."""
        client = BusClientV3(bus_path=temp_bus_file, actor=Actor.CG)

        msg = await client.post_coordination_v3(
            correlation_id="coord-001",
            priority=Priority.P0,
            directive="execute-deployment",
            target=["CC", "CU"],
            pointers={"deploy": "https://example.com/deploy/prod"},
            notes="P0: Execute production deployment"
        )

        assert msg.type == "COORDINATION"
        assert msg.event == "coordination:execute-deployment"
        assert "CC" in msg.target
        assert "CU" in msg.target

    @pytest.mark.asyncio
    async def test_post_ack_v3(self, temp_bus_file):
        """Test posting an ACK message."""
        client = BusClientV3(bus_path=temp_bus_file, actor=Actor.CU)

        msg = await client.post_ack_v3(
            correlation_id="ack-001",
            priority=Priority.P1,
            pointers={"original": "https://example.com/msg/orig"},
            notes="Acknowledged, working on it"
        )

        assert msg.type == "ACK"
        assert msg.event == "coordination:ack"

    @pytest.mark.asyncio
    async def test_listen_v3_filters_by_correlation_id(self, temp_bus_file):
        """Test listening for messages filtered by correlation_id."""
        client = BusClientV3(bus_path=temp_bus_file, actor=Actor.CC)

        # Post multiple messages with different correlation IDs
        await client.post_status_v3(
            correlation_id="task-A",
            priority=Priority.P2,
            status="complete",
            notes="Task A complete"
        )

        await client.post_status_v3(
            correlation_id="task-B",
            priority=Priority.P2,
            status="complete",
            notes="Task B complete"
        )

        # Listen for task-A only
        received = []
        async def listen_task():
            async for msg in client.listen_v3(correlation_id="task-A", timeout=0.5):
                received.append(msg)

        await listen_task()

        # Should only receive task-A message
        assert len(received) == 1
        assert received[0].correlation_id == "task-A"

    @pytest.mark.asyncio
    async def test_listen_v3_filters_by_target(self, temp_bus_file):
        """Test listening for messages filtered by target."""
        client = BusClientV3(bus_path=temp_bus_file, actor=Actor.CC)

        # Post message to specific target
        await client.post_coordination_v3(
            correlation_id="coord-001",
            priority=Priority.P1,
            directive="execute",
            target=["CU"],  # Only to CU
            notes="For CU only"
        )

        # Post message to ALL
        await client.post_coordination_v3(
            correlation_id="coord-002",
            priority=Priority.P1,
            directive="status",
            target=["ALL"],
            notes="For everyone"
        )

        # CC listens with target filter "CC"
        received_cc = []
        async def listen_cc():
            async for msg in client.listen_v3(target_filter="CC", timeout=0.5):
                received_cc.append(msg)

        await listen_cc()

        # CC should only receive the ALL message
        assert len(received_cc) == 1
        assert received_cc[0].correlation_id == "coord-002"

    @pytest.mark.asyncio
    async def test_idempotency_duplicate_detection(self, temp_bus_file):
        """Test that duplicate messages (same idempotency_key) are skipped."""
        client = BusClientV3(bus_path=temp_bus_file, actor=Actor.CC)

        # Post the same message twice (simulate at-least-once delivery)
        idem_key = "test-idem-001"

        await client.post_message_v3(
            msg_type=MessageType.STATUS,
            priority=Priority.P2,
            correlation_id="dup-test",
            idempotency_key=idem_key,  # Explicit idempotency key
            notes="First delivery"
        )

        await client.post_message_v3(
            msg_type=MessageType.STATUS,
            priority=Priority.P2,
            correlation_id="dup-test",
            idempotency_key=idem_key,  # Same idempotency key (duplicate)
            notes="Second delivery (duplicate)"
        )

        # Listen with skip_duplicates=True (default)
        received = []
        async def listen_dedupe():
            async for msg in client.listen_v3(correlation_id="dup-test", timeout=0.5):
                received.append(msg)

        await listen_dedupe()

        # Should only receive first message, duplicate skipped
        assert len(received) == 1
        assert received[0].notes == "First delivery"

    @pytest.mark.asyncio
    async def test_wait_for_response_v3(self, temp_bus_file):
        """Test waiting for a specific response."""
        client = BusClientV3(bus_path=temp_bus_file, actor=Actor.CC)

        # Post a request
        await client.post_coordination_v3(
            correlation_id="wait-test",
            priority=Priority.P1,
            directive="execute",
            target=["CU"],
            notes="Execute task"
        )

        # Simulate CU responding (in background)
        async def respond_later():
            await asyncio.sleep(0.1)  # Delay response
            cu_client = BusClientV3(bus_path=temp_bus_file, actor=Actor.CU)
            await cu_client.post_ack_v3(
                correlation_id="wait-test",
                priority=Priority.P1,
                notes="CU acknowledges"
            )

        asyncio.create_task(respond_later())

        # Wait for CU's response
        response = await client.wait_for_response_v3(
            correlation_id="wait-test",
            expected_actor=Actor.CU,
            timeout=1.0
        )

        # Verify received response from CU
        assert response is not None
        assert response.actor == "CU"
        assert response.type == "ACK"

    @pytest.mark.asyncio
    async def test_clear_idempotency_cache(self, temp_bus_file):
        """Test clearing idempotency cache."""
        client = BusClientV3(bus_path=temp_bus_file, actor=Actor.CC)

        # Post and process a message
        await client.post_status_v3(
            correlation_id="cache-test",
            priority=Priority.P2,
            status="complete",
            idempotency_key="cache-idem-001",
            notes="Test cache"
        )

        # Listen to populate cache
        async for msg in client.listen_v3(correlation_id="cache-test", timeout=0.1):
            pass

        # Verify cache has the key
        assert "cache-idem-001" in client._processed_idempotency_keys

        # Clear cache
        client.clear_idempotency_cache()

        # Verify cache is empty
        assert len(client._processed_idempotency_keys) == 0


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v", "--asyncio-mode=auto"])
