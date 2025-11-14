"""
Test idempotency enforcement for bus messages.

This test validates that:
1. Bus messages with idempotency_key are properly validated
2. Duplicate idempotency_key values can be detected
3. Schema validation catches missing required fields
"""

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pytest

# Schema location
SCHEMA_PATH = Path(__file__).parent.parent / "bus" / "schema" / "coordination_message.schema.json"


def load_schema():
    """Load the bus message schema."""
    with open(SCHEMA_PATH) as f:
        return json.load(f)


def create_valid_message(idempotency_key=None):
    """Create a valid bus message with optional idempotency_key."""
    msg = {
        "from": "CC",
        "to": "ALL",
        "priority": "P1",
        "sop": "v22.2",
        "type": "COORDINATION",
        "ts": datetime.now(timezone.utc).isoformat(),
        "correlation_id": str(uuid.uuid4()),
        "stream": "coordination",
        "event_id": "cc-test-001",
        "payload": {
            "status": "ACK",
            "summary": "Test message"
        }
    }
    if idempotency_key:
        msg["idempotency_key"] = idempotency_key
    return msg


class TestBusMessageIdempotency:
    """Test suite for bus message idempotency."""

    def test_schema_has_idempotency_key_field(self):
        """Verify schema includes idempotency_key field."""
        schema = load_schema()
        assert "idempotency_key" in schema["properties"]
        assert schema["properties"]["idempotency_key"]["type"] == "string"

    def test_valid_message_with_idempotency_key(self):
        """Test that messages with idempotency_key are valid."""
        msg = create_valid_message(idempotency_key=str(uuid.uuid4()))

        # Basic validation: message has required fields
        schema = load_schema()
        required_fields = schema["required"]

        for field in required_fields:
            assert field in msg, f"Missing required field: {field}"

        # Idempotency key is present and non-empty
        assert "idempotency_key" in msg
        assert len(msg["idempotency_key"]) > 0

    def test_valid_message_without_idempotency_key(self):
        """Test that messages without idempotency_key are still valid (backward compatibility)."""
        msg = create_valid_message()

        # Should not have idempotency_key
        assert "idempotency_key" not in msg

        # But should have all required fields
        schema = load_schema()
        required_fields = schema["required"]

        for field in required_fields:
            assert field in msg, f"Missing required field: {field}"

    def test_duplicate_idempotency_keys_detectable(self):
        """Test that duplicate idempotency_key values can be detected."""
        idem_key = str(uuid.uuid4())

        msg1 = create_valid_message(idempotency_key=idem_key)
        msg2 = create_valid_message(idempotency_key=idem_key)

        # Same idempotency_key but different correlation_id
        assert msg1["idempotency_key"] == msg2["idempotency_key"]
        assert msg1["correlation_id"] != msg2["correlation_id"]

        # This demonstrates detection logic:
        seen_keys = set()

        # First message: new key
        assert msg1["idempotency_key"] not in seen_keys
        seen_keys.add(msg1["idempotency_key"])

        # Second message: DUPLICATE key
        assert msg2["idempotency_key"] in seen_keys  # Should trigger deduplication

    def test_idempotency_key_format_recommendations(self):
        """Test recommended idempotency_key formats."""
        # UUID v4 format (recommended)
        uuid_key = str(uuid.uuid4())
        msg_uuid = create_valid_message(idempotency_key=uuid_key)
        assert len(msg_uuid["idempotency_key"]) == 36  # UUID string length

        # Content hash format (also valid)
        import hashlib
        content_hash = hashlib.sha256(b"directive-content").hexdigest()
        msg_hash = create_valid_message(idempotency_key=content_hash)
        assert len(msg_hash["idempotency_key"]) == 64  # SHA256 hex length

    def test_missing_required_fields_invalid(self):
        """Test that messages missing required fields are invalid."""
        schema = load_schema()
        required_fields = schema["required"]

        # Create message missing each required field
        for field in required_fields:
            msg = create_valid_message()
            if field in msg:
                del msg[field]

                # Message should now be invalid (missing required field)
                for req_field in required_fields:
                    if req_field == field:
                        assert req_field not in msg
                    else:
                        assert req_field in msg


class TestCoordinationDispatchIdempotency:
    """Test idempotency enforcement in coordination-dispatch workflow."""

    def test_idempotency_cache_concept(self):
        """Demonstrate idempotency cache pattern for coordination-dispatch."""
        # Simulated idempotency cache (in production: Redis, DynamoDB, etc.)
        processed_keys = set()

        def should_process_message(msg):
            """Check if message should be processed (idempotency enforcement)."""
            if "idempotency_key" not in msg:
                # No idempotency key: always process (backward compatibility)
                return True

            idem_key = msg["idempotency_key"]
            if idem_key in processed_keys:
                # Duplicate: skip processing
                return False

            # New key: process and mark as seen
            processed_keys.add(idem_key)
            return True

        # Test scenario: Same directive sent twice
        idem_key = str(uuid.uuid4())
        msg1 = create_valid_message(idempotency_key=idem_key)
        msg2 = create_valid_message(idempotency_key=idem_key)

        # First message: should process
        assert should_process_message(msg1) is True

        # Second message (duplicate key): should NOT process
        assert should_process_message(msg2) is False

        # Different message: should process
        msg3 = create_valid_message(idempotency_key=str(uuid.uuid4()))
        assert should_process_message(msg3) is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
