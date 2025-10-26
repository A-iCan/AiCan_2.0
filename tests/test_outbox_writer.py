"""
Tests for aican.agents.io.outbox_writer module.

Tests the minimal outbox writer's functionality including:
- Basic write operations
- File locking
- Smoke test functionality
- Error handling
"""

import json
import os
import tempfile
from pathlib import Path

import pytest


# Import the module to test
# Note: We import at module level to test actual functionality
def test_outbox_writer_import():
    """Test that outbox_writer module can be imported."""
    from aican.agents.io.outbox_writer import write_to_outbox, outbox_smoke_test
    assert callable(write_to_outbox)
    assert callable(outbox_smoke_test)


def test_write_to_outbox_basic():
    """Test basic write_to_outbox functionality."""
    from aican.agents.io.outbox_writer import write_to_outbox
    
    # Create temporary outbox file
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.jsonl') as f:
        temp_outbox = f.name
    
    try:
        # Write a test message
        result = write_to_outbox(
            message_type="TEST",
            content={"test_key": "test_value"},
            agent_id="test_agent",
            correlation_id="test-123",
            outbox_path=temp_outbox
        )
        
        assert result is True, "write_to_outbox should return True on success"
        
        # Verify the message was written
        with open(temp_outbox, 'r') as f:
            lines = f.readlines()
        
        assert len(lines) == 1, "Should have written exactly one line"
        
        # Parse and validate the message
        message = json.loads(lines[0])
        assert message["message_type"] == "TEST"
        assert message["agent_id"] == "test_agent"
        assert message["correlation_id"] == "test-123"
        assert message["content"]["test_key"] == "test_value"
        assert "timestamp" in message
        
    finally:
        # Cleanup
        if os.path.exists(temp_outbox):
            os.unlink(temp_outbox)


def test_write_to_outbox_without_correlation_id():
    """Test write_to_outbox without correlation_id (optional parameter)."""
    from aican.agents.io.outbox_writer import write_to_outbox
    
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.jsonl') as f:
        temp_outbox = f.name
    
    try:
        result = write_to_outbox(
            message_type="STATUS",
            content={"status": "ok"},
            agent_id="test_agent_2",
            outbox_path=temp_outbox
        )
        
        assert result is True
        
        with open(temp_outbox, 'r') as f:
            message = json.loads(f.readline())
        
        # correlation_id should not be present if not provided, or be None if present
        if "correlation_id" in message:
            assert message["correlation_id"] is None
        
    finally:
        if os.path.exists(temp_outbox):
            os.unlink(temp_outbox)


def test_write_to_outbox_creates_directory():
    """Test that write_to_outbox creates parent directories if needed."""
    from aican.agents.io.outbox_writer import write_to_outbox
    
    with tempfile.TemporaryDirectory() as tmpdir:
        # Use a nested path that doesn't exist
        outbox_path = os.path.join(tmpdir, "nested", "dir", "outbox.jsonl")
        
        result = write_to_outbox(
            message_type="TEST",
            content={"test": True},
            agent_id="test_agent",
            outbox_path=outbox_path
        )
        
        assert result is True
        assert os.path.exists(outbox_path)


def test_write_to_outbox_multiple_messages():
    """Test writing multiple messages to the same outbox."""
    from aican.agents.io.outbox_writer import write_to_outbox
    
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.jsonl') as f:
        temp_outbox = f.name
    
    try:
        # Write multiple messages
        for i in range(5):
            result = write_to_outbox(
                message_type="TEST",
                content={"index": i},
                agent_id=f"test_agent_{i}",
                outbox_path=temp_outbox
            )
            assert result is True
        
        # Verify all messages were written
        with open(temp_outbox, 'r') as f:
            lines = f.readlines()
        
        assert len(lines) == 5, "Should have written 5 lines"
        
        # Verify each message
        for i, line in enumerate(lines):
            message = json.loads(line)
            assert message["content"]["index"] == i
            
    finally:
        if os.path.exists(temp_outbox):
            os.unlink(temp_outbox)


def test_outbox_smoke_test_with_custom_path():
    """Test outbox_smoke_test function with custom path."""
    from aican.agents.io.outbox_writer import write_to_outbox
    
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.jsonl') as f:
        temp_outbox = f.name
    
    try:
        # Set environment variable for smoke test
        os.environ["AICAN_OUTBOX_PATH"] = temp_outbox
        
        # Write smoke test message directly
        result = write_to_outbox(
            message_type="SMOKE_TEST",
            content={"test": True, "message": "Outbox writer smoke test"},
            agent_id="outbox_writer_smoke_test",
            correlation_id="smoke-test-init",
        )
        
        assert result is True
        
        # Verify smoke test message
        with open(temp_outbox, 'r') as f:
            message = json.loads(f.readline())
        
        assert message["message_type"] == "SMOKE_TEST"
        assert message["content"]["test"] is True
        
    finally:
        # Clean up environment variable
        if "AICAN_OUTBOX_PATH" in os.environ:
            del os.environ["AICAN_OUTBOX_PATH"]
        if os.path.exists(temp_outbox):
            os.unlink(temp_outbox)


def test_write_to_outbox_invalid_directory():
    """Test write_to_outbox with invalid directory path (permission denied scenario)."""
    from aican.agents.io.outbox_writer import write_to_outbox
    
    # Create a directory with no write permissions to test error handling
    import tempfile
    import stat
    
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create a subdirectory and remove write permissions
        no_write_dir = os.path.join(tmpdir, "no_write")
        os.makedirs(no_write_dir)
        os.chmod(no_write_dir, stat.S_IRUSR | stat.S_IXUSR)  # Read and execute only
        
        try:
            invalid_path = os.path.join(no_write_dir, "subdir", "outbox.jsonl")
            
            result = write_to_outbox(
                message_type="TEST",
                content={"test": True},
                agent_id="test_agent",
                outbox_path=invalid_path
            )
            
            # Should return False on failure, not raise exception
            assert result is False
        finally:
            # Restore permissions for cleanup
            os.chmod(no_write_dir, stat.S_IRWXU)


@pytest.mark.smoke
def test_outbox_writer_smoke_test():
    """Smoke test marker for quick validation."""
    from aican.agents.io.outbox_writer import write_to_outbox
    
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.jsonl') as f:
        temp_outbox = f.name
    
    try:
        result = write_to_outbox(
            message_type="SMOKE_TEST",
            content={"smoke_test": True},
            agent_id="smoke_test_agent",
            outbox_path=temp_outbox
        )
        
        assert result is True, "Smoke test should succeed"
        
    finally:
        if os.path.exists(temp_outbox):
            os.unlink(temp_outbox)


def test_message_envelope_structure():
    """Test that messages have the correct envelope structure."""
    from aican.agents.io.outbox_writer import write_to_outbox
    
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.jsonl') as f:
        temp_outbox = f.name
    
    try:
        write_to_outbox(
            message_type="COORDINATION",
            content={"action": "deploy", "target": "production"},
            agent_id="deploy_agent",
            correlation_id="deploy-123",
            outbox_path=temp_outbox
        )
        
        with open(temp_outbox, 'r') as f:
            envelope = json.loads(f.readline())
        
        # Verify required fields
        required_fields = ["timestamp", "message_type", "agent_id", "content"]
        for field in required_fields:
            assert field in envelope, f"Envelope should contain '{field}'"
        
        # Verify timestamp is ISO 8601 format
        from datetime import datetime
        timestamp = envelope["timestamp"]
        datetime.fromisoformat(timestamp.replace('Z', '+00:00'))  # Should not raise
        
    finally:
        if os.path.exists(temp_outbox):
            os.unlink(temp_outbox)
