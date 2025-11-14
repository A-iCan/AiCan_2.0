"""
Unit tests for schema v3 Pydantic models

Tests cover:
- Valid message construction for all kinds (MESSAGE, DIRECTIVE, REPLY, STATUS)
- Invalid message rejection with proper error messages
- Required field validation
- Backward compatibility with legacy messages
- Legacy to v3 conversion
"""

import pytest
from datetime import datetime
from pydantic import ValidationError

from src.agents.schema_v3 import (
    DirectiveMessage,
    ReplyMessage,
    StatusMessage,
    GenericMessage,
    LegacyMessage,
    MessageKind,
    Priority,
    parse_message,
    validate_message,
)


class TestValidMessages:
    """Test valid message construction"""

    def test_valid_directive_message(self):
        """Test creating a valid DIRECTIVE message"""
        msg = DirectiveMessage(
            schema="v3",
            kind=MessageKind.DIRECTIVE,
            correlation_id="test-correlation-id-001",
            idempotency_key="test-idempotency-key-001",
            from_agent="CG",
            to=["Claude Code"],
            priority=Priority.HIGH,
            pointers=["https://github.com/example/repo"],
            summary="Test directive",
            details={"goals": ["Test goal 1"], "acceptance": ["Test criteria 1"]}
        )

        assert msg.schema == "v3"
        assert msg.kind == MessageKind.DIRECTIVE
        assert msg.correlation_id == "test-correlation-id-001"
        assert msg.idempotency_key == "test-idempotency-key-001"
        assert msg.from_agent == "CG"
        assert msg.to == ["Claude Code"]
        assert msg.priority == Priority.HIGH
        assert msg.summary == "Test directive"
        assert "goals" in msg.details

    def test_valid_reply_message(self):
        """Test creating a valid REPLY message"""
        msg = ReplyMessage(
            schema="v3",
            kind=MessageKind.REPLY,
            correlation_id="test-reply-001",
            idempotency_key="test-reply-key-001",
            from_agent="CC",
            to="CG",
            priority=Priority.MEDIUM,
            pointers=[],
            in_reply_to="original-correlation-id",
            status="ACK",
            content={"message": "Acknowledged"}
        )

        assert msg.kind == MessageKind.REPLY
        assert msg.in_reply_to == "original-correlation-id"
        assert msg.status == "ACK"

    def test_valid_status_message(self):
        """Test creating a valid STATUS message"""
        msg = StatusMessage(
            schema="v3",
            kind=MessageKind.STATUS,
            correlation_id="test-status-001",
            idempotency_key="test-status-key-001",
            from_agent="CC1",
            to="ALL",
            priority=Priority.LOW,
            pointers=[],
            status="HEALTHY",
            details={"cpu": 45.2, "memory": 60.1}
        )

        assert msg.kind == MessageKind.STATUS
        assert msg.status == "HEALTHY"
        assert msg.details["cpu"] == 45.2

    def test_valid_generic_message(self):
        """Test creating a valid MESSAGE"""
        msg = GenericMessage(
            schema="v3",
            kind=MessageKind.MESSAGE,
            correlation_id="test-message-001",
            idempotency_key="test-message-key-001",
            from_agent="CU",
            to=["CC", "CG"],
            priority=Priority.CRITICAL,
            pointers=["https://example.com/doc"],
            content={"text": "Hello, team!"}
        )

        assert msg.kind == MessageKind.MESSAGE
        assert msg.content["text"] == "Hello, team!"
        assert len(msg.to) == 2

    def test_message_with_alias_from(self):
        """Test using 'from' field instead of 'from_agent'"""
        msg = DirectiveMessage(
            schema="v3",
            **{
                "from": "CG",  # Using alias
                "to": ["CC"],
                "priority": "high",
                "correlation_id": "test-001",
                "idempotency_key": "key-001",
                "summary": "Test"
            }
        )

        assert msg.from_agent == "CG"


class TestInvalidMessages:
    """Test invalid message rejection"""

    def test_missing_schema_field(self):
        """Test that missing 'schema' field raises error"""
        with pytest.raises(ValidationError) as exc_info:
            DirectiveMessage(
                kind=MessageKind.DIRECTIVE,
                correlation_id="test-001",
                idempotency_key="key-001",
                from_agent="CG",
                to=["CC"],
                priority=Priority.HIGH,
                summary="Test"
            )

        assert "schema" in str(exc_info.value)

    def test_wrong_schema_version(self):
        """Test that wrong schema version raises error"""
        with pytest.raises(ValidationError) as exc_info:
            DirectiveMessage(
                schema="v2",  # Wrong version
                kind=MessageKind.DIRECTIVE,
                correlation_id="test-001",
                idempotency_key="key-001",
                from_agent="CG",
                to=["CC"],
                priority=Priority.HIGH,
                summary="Test"
            )

        assert "schema" in str(exc_info.value).lower() or "literal" in str(exc_info.value).lower()

    def test_missing_correlation_id(self):
        """Test that missing correlation_id raises error"""
        with pytest.raises(ValidationError) as exc_info:
            DirectiveMessage(
                schema="v3",
                kind=MessageKind.DIRECTIVE,
                idempotency_key="key-001",
                from_agent="CG",
                to=["CC"],
                priority=Priority.HIGH,
                summary="Test"
            )

        assert "correlation_id" in str(exc_info.value)

    def test_missing_idempotency_key(self):
        """Test that missing idempotency_key raises error"""
        with pytest.raises(ValidationError) as exc_info:
            DirectiveMessage(
                schema="v3",
                kind=MessageKind.DIRECTIVE,
                correlation_id="test-001",
                from_agent="CG",
                to=["CC"],
                priority=Priority.HIGH,
                summary="Test"
            )

        assert "idempotency_key" in str(exc_info.value)

    def test_missing_from_field(self):
        """Test that missing 'from' field raises error"""
        with pytest.raises(ValidationError) as exc_info:
            DirectiveMessage(
                schema="v3",
                kind=MessageKind.DIRECTIVE,
                correlation_id="test-001",
                idempotency_key="key-001",
                to=["CC"],
                priority=Priority.HIGH,
                summary="Test"
            )

        assert "from" in str(exc_info.value).lower()

    def test_missing_to_field(self):
        """Test that missing 'to' field raises error"""
        with pytest.raises(ValidationError) as exc_info:
            DirectiveMessage(
                schema="v3",
                kind=MessageKind.DIRECTIVE,
                correlation_id="test-001",
                idempotency_key="key-001",
                from_agent="CG",
                priority=Priority.HIGH,
                summary="Test"
            )

        assert "to" in str(exc_info.value).lower()

    def test_empty_to_list(self):
        """Test that empty 'to' list raises error"""
        with pytest.raises(ValidationError) as exc_info:
            DirectiveMessage(
                schema="v3",
                kind=MessageKind.DIRECTIVE,
                correlation_id="test-001",
                idempotency_key="key-001",
                from_agent="CG",
                to=[],  # Empty list
                priority=Priority.HIGH,
                summary="Test"
            )

        assert "to" in str(exc_info.value).lower()

    def test_missing_priority(self):
        """Test that missing priority raises error"""
        with pytest.raises(ValidationError) as exc_info:
            DirectiveMessage(
                schema="v3",
                kind=MessageKind.DIRECTIVE,
                correlation_id="test-001",
                idempotency_key="key-001",
                from_agent="CG",
                to=["CC"],
                summary="Test"
            )

        assert "priority" in str(exc_info.value).lower()

    def test_directive_missing_summary(self):
        """Test that DIRECTIVE without summary raises error"""
        with pytest.raises(ValidationError) as exc_info:
            DirectiveMessage(
                schema="v3",
                kind=MessageKind.DIRECTIVE,
                correlation_id="test-001",
                idempotency_key="key-001",
                from_agent="CG",
                to=["CC"],
                priority=Priority.HIGH
            )

        assert "summary" in str(exc_info.value)

    def test_reply_missing_in_reply_to(self):
        """Test that REPLY without in_reply_to raises error"""
        with pytest.raises(ValidationError) as exc_info:
            ReplyMessage(
                schema="v3",
                kind=MessageKind.REPLY,
                correlation_id="test-001",
                idempotency_key="key-001",
                from_agent="CC",
                to="CG",
                priority=Priority.MEDIUM,
                status="ACK"
            )

        assert "in_reply_to" in str(exc_info.value)

    def test_status_missing_status_field(self):
        """Test that STATUS without status field raises error"""
        with pytest.raises(ValidationError) as exc_info:
            StatusMessage(
                schema="v3",
                kind=MessageKind.STATUS,
                correlation_id="test-001",
                idempotency_key="key-001",
                from_agent="CC",
                to="ALL",
                priority=Priority.LOW
            )

        assert "status" in str(exc_info.value)


class TestLegacyMessages:
    """Test legacy message support and conversion"""

    def test_parse_legacy_message(self):
        """Test parsing a legacy message"""
        legacy_data = {
            "from": "CC",
            "to": "ALL",
            "priority": "P0",
            "sop": "v25.1",
            "type": "STATUS",
            "ts": "2025-11-14T10:00:00Z",
            "correlation_id": "legacy-001",
            "stream": "coordination",
            "payload": {"status": "COMPLETE"},
            "event_id": "cc-status-001"
        }

        msg = LegacyMessage(**legacy_data)

        assert msg.from_agent == "CC"
        assert msg.type == "STATUS"
        assert msg.correlation_id == "legacy-001"

    def test_legacy_to_v3_conversion_status(self):
        """Test converting legacy STATUS to v3"""
        legacy = LegacyMessage(
            **{
                "from": "CC",
                "to": "ALL",
                "priority": "P0",
                "type": "STATUS",
                "ts": "2025-11-14T10:00:00Z",
                "correlation_id": "legacy-status-001",
                "payload": {"status": "HEALTHY"}
            }
        )

        v3_msg = legacy.to_v3()

        assert isinstance(v3_msg, StatusMessage)
        assert v3_msg.schema == "v3"
        assert v3_msg.kind == MessageKind.STATUS
        assert v3_msg.status == "HEALTHY"
        assert v3_msg.correlation_id == "legacy-status-001"

    def test_legacy_to_v3_conversion_coordination(self):
        """Test converting legacy COORDINATION to v3 DIRECTIVE"""
        legacy = LegacyMessage(
            **{
                "from": "CG",
                "to": "CC",
                "priority": "P1",
                "type": "COORDINATION",
                "ts": "2025-11-14T10:00:00Z",
                "correlation_id": "legacy-coord-001",
                "payload": {
                    "summary": "Execute task",
                    "artifact_url": "https://github.com/example/pr/123"
                }
            }
        )

        v3_msg = legacy.to_v3()

        assert isinstance(v3_msg, DirectiveMessage)
        assert v3_msg.kind == MessageKind.DIRECTIVE
        assert v3_msg.summary == "Execute task"
        assert "https://github.com/example/pr/123" in v3_msg.pointers


class TestParseAndValidate:
    """Test parse_message and validate_message functions"""

    def test_parse_v3_directive(self):
        """Test parsing v3 DIRECTIVE from dict"""
        data = {
            "schema": "v3",
            "kind": "DIRECTIVE",
            "from": "CG",
            "to": ["CC"],
            "priority": "high",
            "correlation_id": "test-001",
            "idempotency_key": "key-001",
            "summary": "Do something",
            "pointers": []
        }

        msg = parse_message(data)

        assert isinstance(msg, DirectiveMessage)
        assert msg.summary == "Do something"

    def test_parse_legacy_message(self):
        """Test parsing legacy message from dict"""
        data = {
            "from": "CC",
            "to": "ALL",
            "priority": "P0",
            "type": "STATUS",
            "ts": "2025-11-14T10:00:00Z",
            "correlation_id": "legacy-001",
            "payload": {}
        }

        msg = parse_message(data)

        assert isinstance(msg, LegacyMessage)
        assert msg.type == "STATUS"

    def test_parse_invalid_message(self):
        """Test parsing invalid message raises error"""
        data = {
            "invalid": "data"
        }

        with pytest.raises(ValueError) as exc_info:
            parse_message(data)

        assert "Invalid message format" in str(exc_info.value)

    def test_validate_message_valid(self):
        """Test validate_message with valid data"""
        data = {
            "schema": "v3",
            "kind": "MESSAGE",
            "from": "CC",
            "to": "CG",
            "priority": "low",
            "correlation_id": "test-001",
            "idempotency_key": "key-001",
            "pointers": []
        }

        is_valid, msg, error = validate_message(data)

        assert is_valid is True
        assert msg is not None
        assert error is None
        assert isinstance(msg, GenericMessage)

    def test_validate_message_invalid(self):
        """Test validate_message with invalid data"""
        data = {
            "schema": "v3",
            "kind": "DIRECTIVE",
            "from": "CG",
            "to": ["CC"],
            "priority": "high",
            "correlation_id": "test-001",
            "idempotency_key": "key-001"
            # Missing required 'summary' field
        }

        is_valid, msg, error = validate_message(data)

        assert is_valid is False
        assert msg is None
        assert error is not None
        assert "summary" in error.lower()


class TestEdgeCases:
    """Test edge cases and special scenarios"""

    def test_pointers_default_empty_list(self):
        """Test that pointers defaults to empty list"""
        msg = GenericMessage(
            schema="v3",
            kind=MessageKind.MESSAGE,
            correlation_id="test-001",
            idempotency_key="key-001",
            from_agent="CC",
            to="CG",
            priority=Priority.LOW
        )

        assert msg.pointers == []

    def test_timestamp_auto_generated(self):
        """Test that timestamp is auto-generated if not provided"""
        msg = GenericMessage(
            schema="v3",
            kind=MessageKind.MESSAGE,
            correlation_id="test-001",
            idempotency_key="key-001",
            from_agent="CC",
            to="CG",
            priority=Priority.LOW
        )

        assert msg.timestamp is not None
        assert isinstance(msg.timestamp, datetime)

    def test_to_field_supports_string(self):
        """Test that 'to' field accepts both string and list"""
        msg1 = GenericMessage(
            schema="v3",
            kind=MessageKind.MESSAGE,
            correlation_id="test-001",
            idempotency_key="key-001",
            from_agent="CC",
            to="CG",  # String
            priority=Priority.LOW
        )

        msg2 = GenericMessage(
            schema="v3",
            kind=MessageKind.MESSAGE,
            correlation_id="test-002",
            idempotency_key="key-002",
            from_agent="CC",
            to=["CG", "CU"],  # List
            priority=Priority.LOW
        )

        assert msg1.to == "CG"
        assert msg2.to == ["CG", "CU"]

    def test_legacy_priority_mapping(self):
        """Test that legacy priorities (P0, P1, etc.) work"""
        msg = GenericMessage(
            schema="v3",
            kind=MessageKind.MESSAGE,
            correlation_id="test-001",
            idempotency_key="key-001",
            from_agent="CC",
            to="CG",
            priority=Priority.P0  # Legacy format
        )

        assert msg.priority == Priority.P0
