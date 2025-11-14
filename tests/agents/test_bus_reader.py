"""
Unit tests for BusReader

Tests cover:
- Reading valid v3 messages from bus file
- Reading legacy messages from bus file
- Invalid message rejection and logging
- Filtering by correlation_id, kind, and agent
- Statistics tracking
- Backward compatibility conversion
"""

import json
import pytest
import tempfile
from pathlib import Path

from src.agents.bus_reader import BusReader, MessageValidationError, read_bus
from src.agents.schema_v3 import (
    DirectiveMessage,
    StatusMessage,
    LegacyMessage,
    MessageKind,
)


@pytest.fixture
def temp_bus_file():
    """Create a temporary bus file for testing"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.jsonl', delete=False) as f:
        bus_path = Path(f.name)

        # Write some test messages
        messages = [
            # Valid v3 DIRECTIVE
            {
                "schema": "v3",
                "kind": "DIRECTIVE",
                "from": "CG",
                "to": ["CC"],
                "priority": "high",
                "correlation_id": "test-001",
                "idempotency_key": "key-001",
                "summary": "Test directive 1",
                "pointers": []
            },
            # Valid v3 STATUS
            {
                "schema": "v3",
                "kind": "STATUS",
                "from": "CC",
                "to": "ALL",
                "priority": "low",
                "correlation_id": "test-002",
                "idempotency_key": "key-002",
                "status": "HEALTHY",
                "pointers": []
            },
            # Legacy STATUS message
            {
                "from": "CU",
                "to": "ALL",
                "priority": "P1",
                "type": "STATUS",
                "ts": "2025-11-14T10:00:00Z",
                "correlation_id": "legacy-001",
                "payload": {"status": "COMPLETE"}
            },
            # Invalid message (missing required fields)
            {
                "schema": "v3",
                "kind": "DIRECTIVE",
                "from": "CG"
                # Missing required fields
            },
            # Invalid JSON line (will be added as raw text)
        ]

        for msg in messages:
            f.write(json.dumps(msg) + '\n')

        # Add invalid JSON line
        f.write('{ invalid json\n')

    yield bus_path

    # Cleanup
    bus_path.unlink()


class TestBusReaderBasics:
    """Test basic bus reader functionality"""

    def test_reader_initialization(self, temp_bus_file):
        """Test creating a BusReader instance"""
        reader = BusReader(temp_bus_file, strict=False, log_invalid=True)

        assert reader.bus_path == temp_bus_file
        assert reader.strict is False
        assert reader.log_invalid is True
        assert reader.stats["total_read"] == 0

    def test_read_all_messages(self, temp_bus_file):
        """Test reading all messages from bus"""
        reader = BusReader(temp_bus_file, strict=False)
        messages = list(reader.read_all(skip_invalid=True))

        # Should have 3 valid messages (2 v3 + 1 legacy)
        assert len(messages) == 3

        # Check statistics
        stats = reader.get_stats()
        assert stats["valid_v3"] == 2
        assert stats["valid_legacy"] == 1
        assert stats["invalid"] == 2  # 1 incomplete message + 1 invalid JSON

    def test_read_all_with_conversion(self, temp_bus_file):
        """Test reading all messages with legacy conversion"""
        reader = BusReader(temp_bus_file, strict=False)
        messages = list(reader.read_all(skip_invalid=True, convert_legacy=True))

        # All messages should be v3 format
        for msg in messages:
            assert not isinstance(msg, LegacyMessage)
            assert msg.schema == "v3"

        stats = reader.get_stats()
        # After conversion, all valid messages become v3
        assert stats["valid_v3"] == 3


class TestFiltering:
    """Test message filtering functionality"""

    def test_read_by_correlation_id(self, temp_bus_file):
        """Test filtering messages by correlation_id"""
        reader = BusReader(temp_bus_file, strict=False)
        messages = reader.read_by_correlation_id(
            correlation_id="test-001",
            skip_invalid=True
        )

        assert len(messages) == 1
        assert messages[0].correlation_id == "test-001"

    def test_read_by_kind(self, temp_bus_file):
        """Test filtering messages by kind"""
        reader = BusReader(temp_bus_file, strict=False)
        messages = reader.read_by_kind(
            kind=MessageKind.STATUS,
            skip_invalid=True
        )

        # Should find 1 v3 STATUS message (legacy not counted unless converted)
        assert len(messages) == 1
        assert messages[0].kind == MessageKind.STATUS

    def test_read_by_kind_with_conversion(self, temp_bus_file):
        """Test filtering by kind with legacy conversion"""
        reader = BusReader(temp_bus_file, strict=False)
        messages = reader.read_by_kind(
            kind=MessageKind.STATUS,
            skip_invalid=True,
            convert_legacy=True
        )

        # Should find 2 STATUS messages (1 v3 + 1 converted legacy)
        assert len(messages) == 2
        for msg in messages:
            assert msg.kind == MessageKind.STATUS

    def test_read_for_agent(self, temp_bus_file):
        """Test filtering messages for specific agent"""
        reader = BusReader(temp_bus_file, strict=False)
        messages = reader.read_for_agent(
            agent_id="CC",
            skip_invalid=True
        )

        # Should find messages addressed to CC
        assert len(messages) >= 1

        for msg in messages:
            if isinstance(msg.to, str):
                assert msg.to in ["CC", "ALL"]
            elif isinstance(msg.to, list):
                assert "CC" in msg.to or "ALL" in msg.to

    def test_read_for_agent_all(self, temp_bus_file):
        """Test that ALL broadcasts are received by any agent"""
        reader = BusReader(temp_bus_file, strict=False)
        messages = reader.read_for_agent(
            agent_id="SOME_RANDOM_AGENT",
            skip_invalid=True
        )

        # Should find messages addressed to ALL
        assert len(messages) >= 1

        for msg in messages:
            if isinstance(msg.to, str):
                assert msg.to == "ALL"


class TestLatestMessages:
    """Test getting latest messages"""

    def test_get_latest_n_messages(self, temp_bus_file):
        """Test getting latest N messages"""
        reader = BusReader(temp_bus_file, strict=False)
        messages = reader.get_latest(n=2, skip_invalid=True)

        # Should return at most 2 messages
        assert len(messages) <= 2

        # Should be in reverse order (most recent first)
        if len(messages) == 2:
            # Just check we got messages (order depends on file content)
            assert all(hasattr(msg, 'correlation_id') for msg in messages)

    def test_get_latest_more_than_available(self, temp_bus_file):
        """Test getting more messages than available"""
        reader = BusReader(temp_bus_file, strict=False)
        messages = reader.get_latest(n=100, skip_invalid=True)

        # Should return all available messages (3 valid ones)
        assert len(messages) == 3


class TestInvalidMessageHandling:
    """Test handling of invalid messages"""

    def test_strict_mode_raises_on_invalid(self, temp_bus_file):
        """Test that strict mode raises on invalid messages"""
        reader = BusReader(temp_bus_file, strict=True)

        with pytest.raises(MessageValidationError):
            list(reader.read_all(skip_invalid=False))

    def test_non_strict_mode_skips_invalid(self, temp_bus_file):
        """Test that non-strict mode skips invalid messages"""
        reader = BusReader(temp_bus_file, strict=False)
        messages = list(reader.read_all(skip_invalid=True))

        # Should successfully read valid messages and skip invalid
        assert len(messages) > 0

        stats = reader.get_stats()
        assert stats["invalid"] > 0

    def test_statistics_tracking(self, temp_bus_file):
        """Test that statistics are tracked correctly"""
        reader = BusReader(temp_bus_file, strict=False)
        list(reader.read_all(skip_invalid=True))

        stats = reader.get_stats()

        assert stats["total_read"] > 0
        assert stats["valid_v3"] > 0
        assert stats["valid_legacy"] > 0
        assert stats["invalid"] > 0

    def test_reset_statistics(self, temp_bus_file):
        """Test resetting statistics"""
        reader = BusReader(temp_bus_file, strict=False)
        list(reader.read_all(skip_invalid=True))

        # Stats should be populated
        stats = reader.get_stats()
        assert stats["total_read"] > 0

        # Reset stats
        reader.reset_stats()
        stats = reader.get_stats()

        # All stats should be 0
        assert stats["total_read"] == 0
        assert stats["valid_v3"] == 0
        assert stats["valid_legacy"] == 0
        assert stats["invalid"] == 0


class TestConvenienceFunction:
    """Test the read_bus convenience function"""

    def test_read_bus_all(self, temp_bus_file):
        """Test read_bus without filters"""
        messages = read_bus(temp_bus_file, skip_invalid=True)

        assert len(messages) == 3

    def test_read_bus_by_correlation_id(self, temp_bus_file):
        """Test read_bus with correlation_id filter"""
        messages = read_bus(
            temp_bus_file,
            correlation_id="test-001",
            skip_invalid=True
        )

        assert len(messages) == 1
        assert messages[0].correlation_id == "test-001"

    def test_read_bus_by_kind(self, temp_bus_file):
        """Test read_bus with kind filter"""
        messages = read_bus(
            temp_bus_file,
            kind=MessageKind.DIRECTIVE,
            skip_invalid=True
        )

        assert len(messages) == 1
        assert messages[0].kind == MessageKind.DIRECTIVE

    def test_read_bus_by_agent(self, temp_bus_file):
        """Test read_bus with agent_id filter"""
        messages = read_bus(
            temp_bus_file,
            agent_id="CC",
            skip_invalid=True
        )

        assert len(messages) >= 1

    def test_read_bus_latest(self, temp_bus_file):
        """Test read_bus with latest filter"""
        messages = read_bus(
            temp_bus_file,
            latest=2,
            skip_invalid=True
        )

        assert len(messages) <= 2


class TestEdgeCases:
    """Test edge cases"""

    def test_nonexistent_file(self):
        """Test reading from nonexistent file"""
        reader = BusReader("/tmp/nonexistent_bus_file.jsonl", strict=False)
        messages = list(reader.read_all(skip_invalid=True))

        # Should return empty list without error
        assert len(messages) == 0

    def test_empty_file(self):
        """Test reading from empty file"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.jsonl', delete=False) as f:
            bus_path = Path(f.name)

        try:
            reader = BusReader(bus_path, strict=False)
            messages = list(reader.read_all(skip_invalid=True))

            assert len(messages) == 0

            stats = reader.get_stats()
            assert stats["total_read"] == 0
        finally:
            bus_path.unlink()

    def test_file_with_only_empty_lines(self):
        """Test reading file with only empty lines"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.jsonl', delete=False) as f:
            bus_path = Path(f.name)
            f.write('\n\n\n')

        try:
            reader = BusReader(bus_path, strict=False)
            messages = list(reader.read_all(skip_invalid=True))

            assert len(messages) == 0

            stats = reader.get_stats()
            assert stats["skipped"] == 3
        finally:
            bus_path.unlink()
