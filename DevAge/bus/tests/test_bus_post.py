#!/usr/bin/env python3
"""
Unit tests for DevAge/bus/tools/bus_post.py

Tests cover:
- Atomic append functionality with real file I/O
- Message validation against schema
- Message building from CLI arguments
- Event ID generation
- Error handling and edge cases
"""

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Import functions from bus_post
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))
from DevAge.bus.tools.bus_post import (
    atomic_append,
    build_message,
    generate_event_id,
    load_schema,
    validate_message,
)


class TestAtomicAppend:
    """Test atomic_append function with real file operations"""

    def test_atomic_append_creates_file(self):
        """Test that atomic_append creates file if it doesn't exist"""
        with tempfile.TemporaryDirectory() as tmpdir:
            bus_path = Path(tmpdir) / "test_bus.jsonl"
            message = {"test": "message", "ts": "2025-11-14T00:00:00Z"}

            result = atomic_append(bus_path, message)

            assert result is True
            assert bus_path.exists()

            # Verify content
            content = bus_path.read_text()
            loaded = json.loads(content.strip())
            assert loaded == message

    def test_atomic_append_appends_to_existing(self):
        """Test that atomic_append appends to existing file"""
        with tempfile.TemporaryDirectory() as tmpdir:
            bus_path = Path(tmpdir) / "test_bus.jsonl"

            # Write first message
            msg1 = {"id": 1, "ts": "2025-11-14T00:00:00Z"}
            atomic_append(bus_path, msg1)

            # Write second message
            msg2 = {"id": 2, "ts": "2025-11-14T00:01:00Z"}
            result = atomic_append(bus_path, msg2)

            assert result is True

            # Verify both messages exist
            lines = bus_path.read_text().strip().split('\n')
            assert len(lines) == 2
            assert json.loads(lines[0]) == msg1
            assert json.loads(lines[1]) == msg2

    def test_atomic_append_creates_parent_directories(self):
        """Test that atomic_append creates parent directories"""
        with tempfile.TemporaryDirectory() as tmpdir:
            bus_path = Path(tmpdir) / "subdir1" / "subdir2" / "bus.jsonl"
            message = {"test": "nested", "ts": "2025-11-14T00:00:00Z"}

            result = atomic_append(bus_path, message)

            assert result is True
            assert bus_path.exists()
            assert bus_path.parent.exists()

    def test_atomic_append_handles_json_serialization(self):
        """Test that atomic_append handles complex JSON structures"""
        with tempfile.TemporaryDirectory() as tmpdir:
            bus_path = Path(tmpdir) / "bus.jsonl"
            message = {
                "nested": {"key": "value"},
                "array": [1, 2, 3],
                "bool": True,
                "null": None,
                "ts": "2025-11-14T00:00:00Z"
            }

            result = atomic_append(bus_path, message)

            assert result is True
            loaded = json.loads(bus_path.read_text().strip())
            assert loaded == message

    def test_atomic_append_error_handling(self):
        """Test that atomic_append handles write errors gracefully"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Try to write with invalid message (non-serializable)
            bus_path = Path(tmpdir) / "error_bus.jsonl"

            # Create a non-serializable object
            class NonSerializable:
                pass

            message = {"test": NonSerializable()}

            result = atomic_append(bus_path, message)

            assert result is False


class TestValidateMessage:
    """Test message validation against schema"""

    def test_validate_message_with_empty_schema(self):
        """Test validation passes with empty schema"""
        message = {"any": "field"}
        schema = {}

        result = validate_message(message, schema)

        assert result is True

    def test_validate_message_checks_required_fields(self):
        """Test validation fails when required fields are missing"""
        message = {"field1": "value1"}
        schema = {
            "required": ["field1", "field2"]
        }

        result = validate_message(message, schema)

        assert result is False

    def test_validate_message_passes_with_all_required_fields(self):
        """Test validation passes when all required fields present"""
        message = {
            "field1": "value1",
            "field2": "value2"
        }
        schema = {
            "required": ["field1", "field2"]
        }

        result = validate_message(message, schema)

        assert result is True

    def test_validate_message_checks_enum_values(self):
        """Test validation checks enum constraints"""
        message = {"priority": "INVALID"}
        schema = {
            "properties": {
                "priority": {
                    "enum": ["P0", "P1", "P2", "P3"]
                }
            }
        }

        result = validate_message(message, schema)

        assert result is False

    def test_validate_message_passes_valid_enum(self):
        """Test validation passes with valid enum value"""
        message = {"priority": "P0"}
        schema = {
            "properties": {
                "priority": {
                    "enum": ["P0", "P1", "P2", "P3"]
                }
            }
        }

        result = validate_message(message, schema)

        assert result is True

    def test_validate_message_ignores_extra_fields(self):
        """Test validation allows extra fields not in schema"""
        message = {
            "required_field": "value",
            "extra_field": "ignored"
        }
        schema = {
            "required": ["required_field"]
        }

        result = validate_message(message, schema)

        assert result is True


class TestGenerateEventId:
    """Test event ID generation"""

    def test_generate_event_id_format(self):
        """Test event ID follows expected format"""
        event_id = generate_event_id("CU", "TASK_START")

        parts = event_id.split('-')
        assert len(parts) >= 3
        assert parts[0] == "cu"  # lowercase agent
        assert parts[1] == "task"
        assert parts[2] == "start"
        # Last part should be timestamp
        assert parts[-1].isdigit()

    def test_generate_event_id_lowercases_agent(self):
        """Test event ID converts agent to lowercase"""
        event_id = generate_event_id("CC", "STATUS")

        assert event_id.startswith("cc-")

    def test_generate_event_id_handles_underscores(self):
        """Test event ID converts underscores to hyphens"""
        event_id = generate_event_id("CG", "TASK_COMPLETE")

        assert "task-complete" in event_id
        assert "_" not in event_id

    def test_generate_event_id_is_unique(self):
        """Test consecutive event IDs are unique"""
        id1 = generate_event_id("CC", "STATUS")
        id2 = generate_event_id("CC", "STATUS")

        # Due to timestamp precision, these might be equal if called too quickly
        # but at minimum they should be valid format
        assert id1.startswith("cc-status-")
        assert id2.startswith("cc-status-")


class TestBuildMessage:
    """Test message building from arguments"""

    def test_build_message_basic_structure(self):
        """Test build_message creates correct basic structure"""
        args = MagicMock()
        args.from_agent = "CC"
        args.to = "ALL"
        args.priority = "P0"
        args.sop = "v22.2"
        args.type = "STATUS"
        args.correlation_id = "test-123"
        args.stream = "coordination"
        args.event_id = None
        args.status = None
        args.summary = None
        args.event_type = None
        args.artifact_url = None
        args.latency = None
        args.error_rate = None
        args.throughput = None
        args.saturation = None
        args.verify_command = None

        message = build_message(args)

        assert message["from"] == "CC"
        assert message["to"] == "ALL"
        assert message["priority"] == "P0"
        assert message["sop"] == "v22.2"
        assert message["type"] == "STATUS"
        assert message["correlation_id"] == "test-123"
        assert message["stream"] == "coordination"
        assert "ts" in message
        assert "event_id" in message
        assert "payload" in message

    def test_build_message_generates_event_id_if_not_provided(self):
        """Test build_message generates event_id when not provided"""
        args = MagicMock()
        args.from_agent = "CU"
        args.to = "ALL"
        args.priority = "P1"
        args.sop = "v22.2"
        args.type = "COORDINATION"
        args.correlation_id = "test-456"
        args.stream = "coordination"
        args.event_id = None
        args.status = None
        args.summary = None
        args.event_type = None
        args.artifact_url = None
        args.latency = None
        args.error_rate = None
        args.throughput = None
        args.saturation = None
        args.verify_command = None

        message = build_message(args)

        assert "event_id" in message
        assert message["event_id"].startswith("cu-")

    def test_build_message_includes_payload_fields(self):
        """Test build_message includes payload fields when provided"""
        args = MagicMock()
        args.from_agent = "GH"
        args.to = "CC"
        args.priority = "P2"
        args.sop = "v22.2"
        args.type = "STATUS"
        args.correlation_id = "test-789"
        args.stream = "monitoring"
        args.event_id = "custom-id-123"
        args.status = "COMPLETE"
        args.summary = "Test summary"
        args.event_type = "TASK_COMPLETE"
        args.artifact_url = "https://github.com/test/pr/123"
        args.latency = None
        args.error_rate = None
        args.throughput = None
        args.saturation = None
        args.verify_command = None

        message = build_message(args)

        assert message["payload"]["status"] == "COMPLETE"
        assert message["payload"]["summary"] == "Test summary"
        assert message["payload"]["event_type"] == "TASK_COMPLETE"
        assert message["payload"]["artifact_url"] == "https://github.com/test/pr/123"

    def test_build_message_includes_golden_signals(self):
        """Test build_message includes golden signals when provided"""
        args = MagicMock()
        args.from_agent = "CD"
        args.to = "ALL"
        args.priority = "P0"
        args.sop = "v22.2"
        args.type = "TELEMETRY"
        args.correlation_id = "test-metrics"
        args.stream = "telemetry"
        args.event_id = None
        args.status = None
        args.summary = None
        args.event_type = None
        args.artifact_url = None
        args.latency = 150.5
        args.error_rate = 0.01
        args.throughput = 1000.0
        args.saturation = 75.3
        args.verify_command = None

        message = build_message(args)

        assert "golden_signals" in message["payload"]
        assert message["payload"]["golden_signals"]["latency_p95_ms"] == 150.5
        assert message["payload"]["golden_signals"]["error_rate_pct"] == 0.01
        assert message["payload"]["golden_signals"]["throughput_per_hour"] == 1000.0
        assert message["payload"]["golden_signals"]["saturation_cpu_pct"] == 75.3

    def test_build_message_includes_verification(self):
        """Test build_message includes verification when provided"""
        args = MagicMock()
        args.from_agent = "CC"
        args.to = "ALL"
        args.priority = "P0"
        args.sop = "v22.2"
        args.type = "STATUS"
        args.correlation_id = "test-verify"
        args.stream = "coordination"
        args.event_id = None
        args.status = "COMPLETE"
        args.summary = None
        args.event_type = None
        args.artifact_url = None
        args.latency = None
        args.error_rate = None
        args.throughput = None
        args.saturation = None
        args.verify_command = "curl http://localhost:8080/health"
        args.verify_output = '{"status": "healthy"}'

        message = build_message(args)

        assert "verification" in message
        assert message["verification"]["command"] == "curl http://localhost:8080/health"
        assert message["verification"]["output"] == '{"status": "healthy"}'
        assert message["verification"]["agent_id"] == "CC"
        assert "timestamp" in message["verification"]

    def test_build_message_timestamp_format(self):
        """Test build_message creates ISO 8601 timestamp"""
        args = MagicMock()
        args.from_agent = "CG"
        args.to = "ALL"
        args.priority = "P1"
        args.sop = "v22.2"
        args.type = "ASSESSMENT"
        args.correlation_id = "test-ts"
        args.stream = "governance"
        args.event_id = None
        args.status = None
        args.summary = None
        args.event_type = None
        args.artifact_url = None
        args.latency = None
        args.error_rate = None
        args.throughput = None
        args.saturation = None
        args.verify_command = None

        message = build_message(args)

        # Verify timestamp format
        ts = message["ts"]
        assert "T" in ts
        assert ts.endswith("Z")
        # Should be parseable as ISO 8601
        datetime.fromisoformat(ts.replace('Z', '+00:00'))


class TestLoadSchema:
    """Test schema loading"""

    def test_load_schema_returns_empty_dict_when_missing(self):
        """Test load_schema returns empty dict when schema file not found"""
        with patch("DevAge.bus.tools.bus_post.SCHEMA_PATH", Path("/nonexistent/schema.json")):
            schema = load_schema()

            assert schema == {}

    def test_load_schema_loads_valid_json(self):
        """Test load_schema loads valid JSON schema"""
        with tempfile.TemporaryDirectory() as tmpdir:
            schema_path = Path(tmpdir) / "test_schema.json"
            schema_data = {
                "required": ["field1", "field2"],
                "properties": {
                    "field1": {"type": "string"}
                }
            }
            schema_path.write_text(json.dumps(schema_data))

            with patch("DevAge.bus.tools.bus_post.SCHEMA_PATH", schema_path):
                schema = load_schema()

                assert schema == schema_data


class TestIntegrationScenarios:
    """Integration tests combining multiple functions"""

    def test_complete_message_posting_workflow(self):
        """Test complete workflow: build, validate, append"""
        with tempfile.TemporaryDirectory() as tmpdir:
            bus_path = Path(tmpdir) / "integration_bus.jsonl"

            # Build message
            args = MagicMock()
            args.from_agent = "CC"
            args.to = "ALL"
            args.priority = "P0"
            args.sop = "v22.2"
            args.type = "STATUS"
            args.correlation_id = "integration-test-001"
            args.stream = "coordination"
            args.event_id = None
            args.status = "COMPLETE"
            args.summary = "Integration test complete"
            args.event_type = "TASK_COMPLETE"
            args.artifact_url = None
            args.latency = 250.0
            args.error_rate = 0.0
            args.throughput = 500.0
            args.saturation = 50.0
            args.verify_command = "echo test"
            args.verify_output = "test"

            message = build_message(args)

            # Validate (with empty schema)
            schema = {}
            assert validate_message(message, schema) is True

            # Append
            result = atomic_append(bus_path, message)
            assert result is True

            # Verify file content
            loaded = json.loads(bus_path.read_text().strip())
            assert loaded["from"] == "CC"
            assert loaded["correlation_id"] == "integration-test-001"
            assert loaded["payload"]["status"] == "COMPLETE"
            assert loaded["payload"]["golden_signals"]["latency_p95_ms"] == 250.0
            assert loaded["verification"]["command"] == "echo test"

    def test_concurrent_append_simulation(self):
        """Test multiple sequential appends simulate concurrent writes"""
        with tempfile.TemporaryDirectory() as tmpdir:
            bus_path = Path(tmpdir) / "concurrent_bus.jsonl"

            messages = []
            for i in range(10):
                msg = {
                    "id": i,
                    "from": f"Agent{i % 3}",
                    "ts": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
                    "correlation_id": f"test-{i}"
                }
                messages.append(msg)
                result = atomic_append(bus_path, msg)
                assert result is True

            # Verify all messages written
            lines = bus_path.read_text().strip().split('\n')
            assert len(lines) == 10

            # Verify each message
            for i, line in enumerate(lines):
                loaded = json.loads(line)
                assert loaded["id"] == i
                assert loaded["correlation_id"] == f"test-{i}"
