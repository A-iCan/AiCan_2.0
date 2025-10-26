#!/usr/bin/env python3
"""
Standalone test script for outbox_writer module.
Can be run directly without pytest infrastructure.

Usage:
    python3 tests/test_outbox_writer_standalone.py
"""

import json
import os
import sys
import tempfile
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from aican.agents.io.outbox_writer import write_to_outbox, outbox_smoke_test


def test_basic_write():
    """Test basic write_to_outbox functionality."""
    print("Test: Basic write...")
    
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.jsonl') as f:
        temp_outbox = f.name
    
    try:
        result = write_to_outbox(
            message_type="TEST",
            content={"test_key": "test_value"},
            agent_id="test_agent",
            correlation_id="test-123",
            outbox_path=temp_outbox
        )
        
        assert result is True, "write_to_outbox should return True"
        
        with open(temp_outbox, 'r') as f:
            message = json.loads(f.readline())
        
        assert message["message_type"] == "TEST"
        assert message["agent_id"] == "test_agent"
        assert message["content"]["test_key"] == "test_value"
        
        print("  ✅ PASSED")
        return True
    except Exception as e:
        print(f"  ❌ FAILED: {e}")
        return False
    finally:
        if os.path.exists(temp_outbox):
            os.unlink(temp_outbox)


def test_multiple_messages():
    """Test writing multiple messages."""
    print("Test: Multiple messages...")
    
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.jsonl') as f:
        temp_outbox = f.name
    
    try:
        # Write 5 messages
        for i in range(5):
            result = write_to_outbox(
                message_type="TEST",
                content={"index": i},
                agent_id=f"agent_{i}",
                outbox_path=temp_outbox
            )
            assert result is True
        
        # Verify
        with open(temp_outbox, 'r') as f:
            lines = f.readlines()
        
        assert len(lines) == 5, f"Expected 5 lines, got {len(lines)}"
        
        for i, line in enumerate(lines):
            message = json.loads(line)
            assert message["content"]["index"] == i
        
        print("  ✅ PASSED")
        return True
    except Exception as e:
        print(f"  ❌ FAILED: {e}")
        return False
    finally:
        if os.path.exists(temp_outbox):
            os.unlink(temp_outbox)


def test_directory_creation():
    """Test that parent directories are created."""
    print("Test: Directory creation...")
    
    with tempfile.TemporaryDirectory() as tmpdir:
        outbox_path = os.path.join(tmpdir, "nested", "dir", "outbox.jsonl")
        
        try:
            result = write_to_outbox(
                message_type="TEST",
                content={"test": True},
                agent_id="test_agent",
                outbox_path=outbox_path
            )
            
            assert result is True
            assert os.path.exists(outbox_path)
            
            print("  ✅ PASSED")
            return True
        except Exception as e:
            print(f"  ❌ FAILED: {e}")
            return False


def test_optional_correlation_id():
    """Test without correlation_id."""
    print("Test: Optional correlation_id...")
    
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.jsonl') as f:
        temp_outbox = f.name
    
    try:
        result = write_to_outbox(
            message_type="STATUS",
            content={"status": "ok"},
            agent_id="test_agent",
            outbox_path=temp_outbox
        )
        
        assert result is True
        
        with open(temp_outbox, 'r') as f:
            message = json.loads(f.readline())
        
        # Should not have correlation_id or it should be None
        has_correlation = "correlation_id" in message
        if has_correlation:
            assert message["correlation_id"] is None
        
        print("  ✅ PASSED")
        return True
    except Exception as e:
        print(f"  ❌ FAILED: {e}")
        return False
    finally:
        if os.path.exists(temp_outbox):
            os.unlink(temp_outbox)


def test_envelope_structure():
    """Test message envelope structure."""
    print("Test: Envelope structure...")
    
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.jsonl') as f:
        temp_outbox = f.name
    
    try:
        write_to_outbox(
            message_type="COORDINATION",
            content={"action": "deploy"},
            agent_id="deploy_agent",
            correlation_id="deploy-123",
            outbox_path=temp_outbox
        )
        
        with open(temp_outbox, 'r') as f:
            envelope = json.loads(f.readline())
        
        required_fields = ["timestamp", "message_type", "agent_id", "content"]
        for field in required_fields:
            assert field in envelope, f"Missing field: {field}"
        
        # Verify timestamp format
        from datetime import datetime
        datetime.fromisoformat(envelope["timestamp"].replace('Z', '+00:00'))
        
        print("  ✅ PASSED")
        return True
    except Exception as e:
        print(f"  ❌ FAILED: {e}")
        return False
    finally:
        if os.path.exists(temp_outbox):
            os.unlink(temp_outbox)


def test_smoke_test_function():
    """Test the smoke_test function."""
    print("Test: Smoke test function...")
    
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.jsonl') as f:
        temp_outbox = f.name
    
    try:
        # Set environment variable
        os.environ["AICAN_OUTBOX_PATH"] = temp_outbox
        
        result = outbox_smoke_test()
        
        assert result is True, "Smoke test should pass"
        
        # Verify message was written
        with open(temp_outbox, 'r') as f:
            message = json.loads(f.readline())
        
        assert message["message_type"] == "SMOKE_TEST"
        
        print("  ✅ PASSED")
        return True
    except Exception as e:
        print(f"  ❌ FAILED: {e}")
        return False
    finally:
        if "AICAN_OUTBOX_PATH" in os.environ:
            del os.environ["AICAN_OUTBOX_PATH"]
        if os.path.exists(temp_outbox):
            os.unlink(temp_outbox)


def main():
    """Run all tests."""
    print("=" * 60)
    print("Running outbox_writer standalone tests")
    print("=" * 60)
    print()
    
    tests = [
        test_basic_write,
        test_multiple_messages,
        test_directory_creation,
        test_optional_correlation_id,
        test_envelope_structure,
        test_smoke_test_function,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        if test():
            passed += 1
        else:
            failed += 1
    
    print()
    print("=" * 60)
    print(f"Results: {passed} passed, {failed} failed")
    print("=" * 60)
    
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
