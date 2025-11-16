"""
Tests for Bus Message v3
=========================

Comprehensive test suite for bus message schema v3.

Author: Claude Code (CC) - Test Infrastructure
Date: 2025-11-16
SOP: v25.1 Anti-Hallucination Protocol Compliant
"""

import sys
import json
import tempfile
from pathlib import Path
from datetime import datetime

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from aican.bus.message_v3 import (
    BusMessageV3,
    Pointer,
    Directive,
    Result,
    MessageStatus,
    DirectiveKind,
    PointerType,
    new_message,
    new_github_issue_pointer,
    new_github_pr_pointer,
    BusWriter,
    BusReader
)


class TestPointer:
    """Test suite for Pointer class."""

    def test_pointer_creation(self):
        """Test creating a pointer."""
        ptr = Pointer(
            type=PointerType.GITHUB_ISSUE,
            url="https://github.com/A-iCan/AiCan_2.0/issues/525",
            label="Test Issue"
        )

        assert ptr.type == PointerType.GITHUB_ISSUE
        assert ptr.url == "https://github.com/A-iCan/AiCan_2.0/issues/525"
        assert ptr.label == "Test Issue"

    def test_pointer_to_dict(self):
        """Test pointer serialization."""
        ptr = Pointer(
            type=PointerType.GITHUB_PR,
            url="https://github.com/A-iCan/AiCan_2.0/pull/123",
            meta={"pr_number": 123}
        )

        data = ptr.to_dict()

        assert data["type"] == "github.pr"
        assert data["url"] == "https://github.com/A-iCan/AiCan_2.0/pull/123"
        assert data["meta"]["pr_number"] == 123

    def test_pointer_from_dict(self):
        """Test pointer deserialization."""
        data = {
            "type": "github.issue",
            "url": "https://github.com/test/repo/issues/1",
            "label": "Test",
            "meta": {"issue_number": 1}
        }

        ptr = Pointer.from_dict(data)

        assert ptr.type == PointerType.GITHUB_ISSUE
        assert ptr.url == "https://github.com/test/repo/issues/1"
        assert ptr.label == "Test"

    def test_github_issue_pointer_factory(self):
        """Test GitHub issue pointer factory."""
        ptr = new_github_issue_pointer(525, "Coordination Thread")

        assert ptr.type == PointerType.GITHUB_ISSUE
        assert "issues/525" in ptr.url
        assert ptr.label == "Coordination Thread"
        assert ptr.meta["issue_number"] == 525

    def test_github_pr_pointer_factory(self):
        """Test GitHub PR pointer factory."""
        ptr = new_github_pr_pointer(123, "Feature PR")

        assert ptr.type == PointerType.GITHUB_PR
        assert "pull/123" in ptr.url
        assert ptr.label == "Feature PR"


class TestDirective:
    """Test suite for Directive class."""

    def test_directive_creation(self):
        """Test creating a directive."""
        directive = Directive(
            kind=DirectiveKind.ANALYZE,
            payload={"scope": "test"}
        )

        assert directive.kind == DirectiveKind.ANALYZE
        assert directive.payload["scope"] == "test"

    def test_directive_to_dict(self):
        """Test directive serialization."""
        directive = Directive(
            kind=DirectiveKind.RESPOND,
            payload={"target": "github"}
        )

        data = directive.to_dict()

        assert data["kind"] == "RESPOND"
        assert data["payload"]["target"] == "github"

    def test_directive_from_dict(self):
        """Test directive deserialization."""
        data = {
            "kind": "SYNC_STATUS",
            "payload": {"interval": 60}
        }

        directive = Directive.from_dict(data)

        assert directive.kind == DirectiveKind.SYNC_STATUS
        assert directive.payload["interval"] == 60


class TestResult:
    """Test suite for Result class."""

    def test_result_creation(self):
        """Test creating a result."""
        result = Result(
            summary="Test completed",
            metrics={"duration_ms": 100}
        )

        assert result.summary == "Test completed"
        assert result.metrics["duration_ms"] == 100
        assert result.error is None

    def test_result_with_error(self):
        """Test result with error."""
        result = Result(
            summary="Failed",
            error="Test error",
            error_code="TEST_ERROR"
        )

        assert result.error == "Test error"
        assert result.error_code == "TEST_ERROR"

    def test_result_to_dict(self):
        """Test result serialization."""
        result = Result(
            summary="Done",
            pointers=[new_github_issue_pointer(1)],
            metrics={"count": 5}
        )

        data = result.to_dict()

        assert data["summary"] == "Done"
        assert len(data["pointers"]) == 1
        assert data["metrics"]["count"] == 5


class TestBusMessageV3:
    """Test suite for BusMessageV3 class."""

    def test_new_message_basic(self):
        """Test creating a new message."""
        msg = new_message(
            role="CG",
            agent="CG-Test-Agent",
            priority=5,
            pointers=[new_github_issue_pointer(1)],
            directive=Directive(kind=DirectiveKind.ANALYZE, payload={})
        )

        assert msg.schema == "v3"
        assert msg.role == "CG"
        assert msg.agent == "CG-Test-Agent"
        assert msg.priority == 5
        assert msg.status == MessageStatus.PENDING
        assert len(msg.pointers) == 1

    def test_message_with_correlation_id(self):
        """Test message with explicit correlation_id."""
        correlation_id = "test-correlation-123"

        msg = new_message(
            role="CC",
            agent="CC-Test",
            priority=3,
            pointers=[],
            directive=Directive(kind=DirectiveKind.HEARTBEAT, payload={}),
            correlation_id=correlation_id
        )

        assert msg.correlation_id == correlation_id

    def test_message_with_idempotency_key(self):
        """Test message with explicit idempotency_key."""
        key = "test-idempotency-key"

        msg = new_message(
            role="TAA",
            agent="TAA-Test",
            priority=7,
            pointers=[],
            directive=Directive(kind=DirectiveKind.VERIFY, payload={}),
            idempotency_key=key
        )

        assert msg.idempotency_key == key

    def test_message_priority_validation(self):
        """Test priority range validation."""
        # Valid priorities
        for priority in range(0, 10):
            msg = new_message(
                role="Test",
                agent="Test",
                priority=priority,
                pointers=[],
                directive=Directive(kind=DirectiveKind.HEARTBEAT, payload={})
            )
            assert msg.priority == priority

        # Invalid priority
        try:
            BusMessageV3(
                schema="v3",
                role="Test",
                agent="Test",
                priority=10,  # Invalid
                correlation_id="test",
                idempotency_key="test",
                created_at="2025-11-16T00:00:00Z",
                updated_at="2025-11-16T00:00:00Z",
                status=MessageStatus.PENDING,
                pointers=[],
                directive=Directive(kind=DirectiveKind.HEARTBEAT, payload={})
            )
            assert False, "Should raise ValueError for priority > 9"
        except ValueError as e:
            assert "Priority must be 0-9" in str(e)

    def test_message_schema_validation(self):
        """Test schema version validation."""
        try:
            BusMessageV3(
                schema="v2",  # Invalid
                role="Test",
                agent="Test",
                priority=5,
                correlation_id="test",
                idempotency_key="test",
                created_at="2025-11-16T00:00:00Z",
                updated_at="2025-11-16T00:00:00Z",
                status=MessageStatus.PENDING,
                pointers=[],
                directive=Directive(kind=DirectiveKind.HEARTBEAT, payload={})
            )
            assert False, "Should raise ValueError for invalid schema"
        except ValueError as e:
            assert "Invalid schema version" in str(e)

    def test_message_update_status(self):
        """Test updating message status."""
        msg = new_message(
            role="CG",
            agent="CG-Test",
            priority=5,
            pointers=[],
            directive=Directive(kind=DirectiveKind.ANALYZE, payload={})
        )

        assert msg.status == MessageStatus.PENDING

        # Update to RUNNING
        running = msg.update_status(MessageStatus.RUNNING)
        assert running.status == MessageStatus.RUNNING
        assert msg.status == MessageStatus.PENDING  # Original unchanged

        # Update to COMPLETED with result
        result = Result(summary="Done")
        completed = running.update_status(MessageStatus.COMPLETED, result)
        assert completed.status == MessageStatus.COMPLETED
        assert completed.result.summary == "Done"

    def test_message_to_dict(self):
        """Test message serialization to dict."""
        msg = new_message(
            role="CG",
            agent="CG-Serialize-Test",
            priority=7,
            pointers=[new_github_issue_pointer(525)],
            directive=Directive(
                kind=DirectiveKind.ANALYZE,
                payload={"scope": "test"}
            )
        )

        data = msg.to_dict()

        assert data["schema"] == "v3"
        assert data["role"] == "CG"
        assert data["agent"] == "CG-Serialize-Test"
        assert data["priority"] == 7
        assert data["status"] == "PENDING"
        assert len(data["pointers"]) == 1
        assert data["directive"]["kind"] == "ANALYZE"

    def test_message_from_dict(self):
        """Test message deserialization from dict."""
        original = new_message(
            role="CC",
            agent="CC-Test",
            priority=3,
            pointers=[new_github_pr_pointer(123)],
            directive=Directive(kind=DirectiveKind.RESPOND, payload={"target": "gh"})
        )

        data = original.to_dict()
        restored = BusMessageV3.from_dict(data)

        assert restored.role == original.role
        assert restored.agent == original.agent
        assert restored.priority == original.priority
        assert len(restored.pointers) == len(original.pointers)

    def test_message_to_jsonl(self):
        """Test message serialization to JSONL."""
        msg = new_message(
            role="CG",
            agent="CG-JSONL-Test",
            priority=5,
            pointers=[],
            directive=Directive(kind=DirectiveKind.HEARTBEAT, payload={})
        )

        jsonl = msg.to_jsonl()

        # Should be valid JSON
        data = json.loads(jsonl)
        assert data["schema"] == "v3"

        # Should not contain newlines
        assert "\n" not in jsonl

    def test_message_from_jsonl(self):
        """Test message deserialization from JSONL."""
        original = new_message(
            role="TAA",
            agent="TAA-JSONL",
            priority=8,
            pointers=[new_github_issue_pointer(1)],
            directive=Directive(kind=DirectiveKind.VERIFY, payload={})
        )

        jsonl = original.to_jsonl()
        restored = BusMessageV3.from_jsonl(jsonl)

        assert restored.role == original.role
        assert restored.agent == original.agent
        assert restored.priority == original.priority


class TestBusWriterReader:
    """Test suite for BusWriter and BusReader."""

    def test_write_and_read_single_message(self):
        """Test writing and reading a single message."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bus_path = Path(tmpdir) / "test_bus.jsonl"

            # Write message
            writer = BusWriter(bus_path)
            msg = new_message(
                role="CG",
                agent="CG-Write-Test",
                priority=5,
                pointers=[],
                directive=Directive(kind=DirectiveKind.HEARTBEAT, payload={})
            )
            writer.write(msg)

            # Read message
            reader = BusReader(bus_path)
            messages = reader.read_all()

            assert len(messages) == 1
            assert messages[0].agent == "CG-Write-Test"

    def test_write_batch(self):
        """Test writing multiple messages in batch."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bus_path = Path(tmpdir) / "test_bus.jsonl"

            # Create messages
            messages = [
                new_message(
                    role="CG",
                    agent=f"CG-Agent-{i}",
                    priority=i,
                    pointers=[],
                    directive=Directive(kind=DirectiveKind.HEARTBEAT, payload={})
                )
                for i in range(5)
            ]

            # Write batch
            writer = BusWriter(bus_path)
            writer.write_batch(messages)

            # Read all
            reader = BusReader(bus_path)
            read_messages = reader.read_all()

            assert len(read_messages) == 5

    def test_read_by_status(self):
        """Test reading messages by status."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bus_path = Path(tmpdir) / "test_bus.jsonl"

            # Create messages with different statuses
            writer = BusWriter(bus_path)

            pending = new_message(
                role="CG", agent="CG-1", priority=1, pointers=[],
                directive=Directive(kind=DirectiveKind.HEARTBEAT, payload={})
            )
            writer.write(pending)

            completed = pending.update_status(
                MessageStatus.COMPLETED,
                Result(summary="Done")
            )
            writer.write(completed)

            # Read by status
            reader = BusReader(bus_path)
            pending_msgs = reader.read_by_status(MessageStatus.PENDING)
            completed_msgs = reader.read_by_status(MessageStatus.COMPLETED)

            assert len(pending_msgs) == 1
            assert len(completed_msgs) == 1

    def test_read_by_agent(self):
        """Test reading messages by agent."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bus_path = Path(tmpdir) / "test_bus.jsonl"

            writer = BusWriter(bus_path)

            # Write messages for different agents
            for agent in ["CG-Agent-A", "CG-Agent-B", "CG-Agent-A"]:
                msg = new_message(
                    role="CG", agent=agent, priority=5, pointers=[],
                    directive=Directive(kind=DirectiveKind.HEARTBEAT, payload={})
                )
                writer.write(msg)

            # Read by agent
            reader = BusReader(bus_path)
            agent_a_msgs = reader.read_by_agent("CG-Agent-A")

            assert len(agent_a_msgs) == 2

    def test_read_by_correlation(self):
        """Test reading messages by correlation ID."""
        with tempfile.TemporaryDirectory() as tmpdir:
            bus_path = Path(tmpdir) / "test_bus.jsonl"

            writer = BusWriter(bus_path)
            correlation_id = "test-correlation-123"

            # Write messages with same correlation ID
            for i in range(3):
                msg = new_message(
                    role="CG", agent=f"CG-{i}", priority=i, pointers=[],
                    directive=Directive(kind=DirectiveKind.HEARTBEAT, payload={}),
                    correlation_id=correlation_id
                )
                writer.write(msg)

            # Read by correlation
            reader = BusReader(bus_path)
            correlated_msgs = reader.read_by_correlation(correlation_id)

            assert len(correlated_msgs) == 3


# Run tests if executed directly
if __name__ == "__main__":
    import traceback

    test_classes = [
        TestPointer,
        TestDirective,
        TestResult,
        TestBusMessageV3,
        TestBusWriterReader
    ]
    total_tests = 0
    passed_tests = 0
    failed_tests = 0

    for test_class in test_classes:
        print(f"\n{'=' * 80}")
        print(f"Running {test_class.__name__}")
        print('=' * 80)

        test_instance = test_class()
        test_methods = [m for m in dir(test_instance) if m.startswith("test_")]

        for test_method in test_methods:
            total_tests += 1
            test_name = test_method.replace("_", " ").title()

            try:
                getattr(test_instance, test_method)()
                print(f"✅ {test_name}")
                passed_tests += 1
            except Exception as e:
                print(f"❌ {test_name}")
                print(f"   Error: {str(e)}")
                traceback.print_exc()
                failed_tests += 1

    print(f"\n{'=' * 80}")
    print("SUMMARY")
    print('=' * 80)
    print(f"Total: {total_tests}")
    print(f"Passed: {passed_tests} ✅")
    print(f"Failed: {failed_tests} ❌")
    print(f"Success Rate: {(passed_tests/total_tests*100):.1f}%")

    sys.exit(0 if failed_tests == 0 else 1)
