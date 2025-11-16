#!/usr/bin/env python3
"""
Runtime guard import tests.

Verifies that runtime_guard.py can be imported and its functions are available.
Part of Layer 1 of the 4-layer guardrail system.

Tests:
    - Runtime guard module imports
    - Core functions exist and are callable
    - AgentRuntimeStatus dataclass is available
"""

import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import pytest


def test_runtime_guard_imports():
    """Test that runtime_guard module can be imported."""
    try:
        from aican.agents import runtime_guard
        assert runtime_guard is not None
    except ImportError as e:
        pytest.fail(f"Failed to import runtime_guard: {e}")


def test_agent_runtime_status_exists():
    """Test that AgentRuntimeStatus dataclass exists."""
    from aican.agents.runtime_guard import AgentRuntimeStatus

    # Verify it's a dataclass
    assert hasattr(AgentRuntimeStatus, '__dataclass_fields__')

    # Verify required fields
    expected_fields = {'name', 'expected_process_hint', 'is_running', 'last_checked_at', 'evidence'}
    actual_fields = set(AgentRuntimeStatus.__dataclass_fields__.keys())
    assert expected_fields == actual_fields, f"Expected fields {expected_fields}, got {actual_fields}"


def test_ps_contains_function_exists():
    """Test that _ps_contains function exists."""
    from aican.agents.runtime_guard import _ps_contains

    assert callable(_ps_contains), "_ps_contains must be callable"


def test_check_agent_function_exists():
    """Test that check_agent function exists."""
    from aican.agents.runtime_guard import check_agent

    assert callable(check_agent), "check_agent must be callable"


def test_check_core_agents_function_exists():
    """Test that check_core_agents function exists."""
    from aican.agents.runtime_guard import check_core_agents

    assert callable(check_core_agents), "check_core_agents must be callable"


def test_check_agent_returns_status():
    """Test that check_agent returns AgentRuntimeStatus."""
    from aican.agents.runtime_guard import check_agent, AgentRuntimeStatus

    # Call with dummy values
    status = check_agent("test_agent", "nonexistent_process_hint_12345")

    # Verify return type
    assert isinstance(status, AgentRuntimeStatus)
    assert status.name == "test_agent"
    assert status.expected_process_hint == "nonexistent_process_hint_12345"
    assert status.is_running is False  # Should not be running (nonexistent hint)
    assert isinstance(status.last_checked_at, float)
    assert isinstance(status.evidence, dict)


def test_check_core_agents_returns_list():
    """Test that check_core_agents returns list of AgentRuntimeStatus."""
    from aican.agents.runtime_guard import check_core_agents, AgentRuntimeStatus

    statuses = check_core_agents()

    # Verify return type
    assert isinstance(statuses, list)
    assert len(statuses) > 0, "Should check at least one agent"

    # Verify each item is AgentRuntimeStatus
    for status in statuses:
        assert isinstance(status, AgentRuntimeStatus)
        assert status.name in ['notion_integration_agent', 'n8n_automation_agent', 'product_agent_h59']


def test_ps_contains_handles_nonexistent_hint():
    """Test that _ps_contains handles nonexistent process hints gracefully."""
    from aican.agents.runtime_guard import _ps_contains

    # Use a hint that definitely won't exist
    result = _ps_contains("nonexistent_totally_fake_process_xyz_12345")

    # Should return False, not raise exception
    assert result is False


def test_ps_contains_finds_python():
    """Test that _ps_contains can find the current Python process."""
    from aican.agents.runtime_guard import _ps_contains

    # Current Python process should be running
    result = _ps_contains("python")

    # Should find python in ps aux output
    assert result is True, "Should find python process in ps aux"


if __name__ == "__main__":
    # Run tests directly
    print("Running runtime_guard import tests...")
    print()

    tests = [
        ("Importing runtime_guard", test_runtime_guard_imports),
        ("AgentRuntimeStatus exists", test_agent_runtime_status_exists),
        ("_ps_contains function exists", test_ps_contains_function_exists),
        ("check_agent function exists", test_check_agent_function_exists),
        ("check_core_agents function exists", test_check_core_agents_function_exists),
        ("check_agent returns status", test_check_agent_returns_status),
        ("check_core_agents returns list", test_check_core_agents_returns_list),
        ("_ps_contains handles nonexistent hint", test_ps_contains_handles_nonexistent_hint),
        ("_ps_contains finds python", test_ps_contains_finds_python),
    ]

    failed = 0
    for name, test_func in tests:
        try:
            print(f"Testing: {name}...")
            test_func()
            print("   ✅ PASSED")
        except Exception as e:
            print(f"   ❌ FAILED: {e}")
            failed += 1

    print()
    if failed == 0:
        print("=" * 80)
        print("✅ ALL RUNTIME_GUARD IMPORT TESTS PASSED")
        print("=" * 80)
    else:
        print("=" * 80)
        print(f"❌ {failed}/{len(tests)} TESTS FAILED")
        print("=" * 80)
        import sys
        sys.exit(1)
