"""
Runtime Guard Import Tests

Tests for the runtime_guard module to ensure it can be imported
and used by other components (CI, monitoring, bus integration).

These tests use mocking for ps aux to avoid dependency on actual
running processes during testing.

Author: Claude Code (CC) - Infrastructure Agent
Date: 2025-11-16
SOP: v25.1 Anti-Hallucination Protocol Compliant
"""

import pytest
from unittest.mock import patch, MagicMock
import json


class TestRuntimeGuardImports:
    """Test runtime_guard module imports."""

    def test_runtime_guard_module_importable(self):
        """Test that runtime_guard module can be imported."""
        from aican.agents import runtime_guard
        assert runtime_guard is not None

    def test_agent_runtime_status_dataclass_importable(self):
        """Test AgentRuntimeStatus dataclass can be imported."""
        from aican.agents.runtime_guard import AgentRuntimeStatus
        assert AgentRuntimeStatus is not None

    def test_check_agent_function_importable(self):
        """Test check_agent function can be imported."""
        from aican.agents.runtime_guard import check_agent
        assert check_agent is not None
        assert callable(check_agent)

    def test_check_core_agents_function_importable(self):
        """Test check_core_agents function can be imported."""
        from aican.agents.runtime_guard import check_core_agents
        assert check_core_agents is not None
        assert callable(check_core_agents)

    def test_get_operational_status_function_importable(self):
        """Test get_operational_status function can be imported."""
        from aican.agents.runtime_guard import get_operational_status
        assert get_operational_status is not None
        assert callable(get_operational_status)


class TestAgentRuntimeStatusDataclass:
    """Test AgentRuntimeStatus dataclass structure."""

    def test_agent_runtime_status_can_be_instantiated(self):
        """Test AgentRuntimeStatus can be created."""
        from aican.agents.runtime_guard import AgentRuntimeStatus

        status = AgentRuntimeStatus(
            name="test_agent",
            expected_process_hint="test_agent.py",
            is_running=True,
            last_checked_at=1234567890.0,
            evidence={"ps_hint": "test_agent.py", "running": "True"},
            p0_required=False,
        )

        assert status.name == "test_agent"
        assert status.expected_process_hint == "test_agent.py"
        assert status.is_running is True
        assert status.last_checked_at == 1234567890.0
        assert status.evidence["ps_hint"] == "test_agent.py"
        assert status.p0_required is False

    def test_agent_runtime_status_has_expected_fields(self):
        """Test AgentRuntimeStatus has all expected fields."""
        from aican.agents.runtime_guard import AgentRuntimeStatus
        import dataclasses

        fields = {f.name for f in dataclasses.fields(AgentRuntimeStatus)}

        expected_fields = {
            "name",
            "expected_process_hint",
            "is_running",
            "last_checked_at",
            "evidence",
            "p0_required",
        }

        assert fields == expected_fields


class TestCheckAgentWithMock:
    """Test check_agent function with mocked ps aux."""

    @patch('aican.agents.runtime_guard._ps_contains')
    def test_check_agent_returns_status_running(self, mock_ps):
        """Test check_agent returns status when process is running."""
        from aican.agents.runtime_guard import check_agent

        # Mock ps aux to return True (process found)
        mock_ps.return_value = True

        status = check_agent("test_agent", "test_agent.py", p0_required=True)

        assert status.name == "test_agent"
        assert status.expected_process_hint == "test_agent.py"
        assert status.is_running is True
        assert status.p0_required is True
        assert "ps_hint" in status.evidence

    @patch('aican.agents.runtime_guard._ps_contains')
    def test_check_agent_returns_status_not_running(self, mock_ps):
        """Test check_agent returns status when process is NOT running."""
        from aican.agents.runtime_guard import check_agent

        # Mock ps aux to return False (process not found)
        mock_ps.return_value = False

        status = check_agent("test_agent", "test_agent.py", p0_required=False)

        assert status.name == "test_agent"
        assert status.expected_process_hint == "test_agent.py"
        assert status.is_running is False
        assert status.p0_required is False


class TestCheckCoreAgentsWithMock:
    """Test check_core_agents function with mocked ps aux."""

    @patch('aican.agents.runtime_guard._ps_contains')
    def test_check_core_agents_returns_list_of_statuses(self, mock_ps):
        """Test check_core_agents returns list of AgentRuntimeStatus."""
        from aican.agents.runtime_guard import check_core_agents, AgentRuntimeStatus

        # Mock ps aux to return False for all (no processes running)
        mock_ps.return_value = False

        statuses = check_core_agents()

        # Should return a list
        assert isinstance(statuses, list)

        # Should have multiple agents
        assert len(statuses) > 0

        # All items should be AgentRuntimeStatus
        for status in statuses:
            assert isinstance(status, AgentRuntimeStatus)
            assert hasattr(status, "name")
            assert hasattr(status, "is_running")
            assert hasattr(status, "expected_process_hint")
            assert hasattr(status, "p0_required")

    @patch('aican.agents.runtime_guard._ps_contains')
    def test_check_core_agents_includes_p0_agents(self, mock_ps):
        """Test check_core_agents includes P0 agents."""
        from aican.agents.runtime_guard import check_core_agents

        # Mock ps aux
        mock_ps.return_value = False

        statuses = check_core_agents()

        # Should have at least one P0 agent
        p0_agents = [s for s in statuses if s.p0_required]
        assert len(p0_agents) > 0

        # Check expected P0 agents are present
        p0_names = {s.name for s in p0_agents}
        assert "product_agent_h59" in p0_names
        assert "gmail_product_agent" in p0_names
        assert "notion_integration_agent" in p0_names


class TestGetOperationalStatusWithMock:
    """Test get_operational_status function with mocked ps aux."""

    @patch('aican.agents.runtime_guard._ps_contains')
    def test_get_operational_status_all_p0_running(self, mock_ps):
        """Test operational status when all P0 agents are running."""
        from aican.agents.runtime_guard import get_operational_status

        # Mock ps aux to return True for all (all processes running)
        mock_ps.return_value = True

        status = get_operational_status()

        assert isinstance(status, dict)
        assert status["operational"] is True
        assert status["p0_agents_running"] == status["p0_agents_total"]
        assert len(status["blockers"]) == 0

    @patch('aican.agents.runtime_guard._ps_contains')
    def test_get_operational_status_p0_not_running(self, mock_ps):
        """Test operational status when P0 agents are NOT running."""
        from aican.agents.runtime_guard import get_operational_status

        # Mock ps aux to return False for all (no processes running)
        mock_ps.return_value = False

        status = get_operational_status()

        assert isinstance(status, dict)
        assert status["operational"] is False
        assert status["p0_agents_running"] == 0
        assert status["p0_agents_total"] > 0
        assert len(status["blockers"]) > 0

    @patch('aican.agents.runtime_guard._ps_contains')
    def test_get_operational_status_has_expected_structure(self, mock_ps):
        """Test operational status returns expected structure."""
        from aican.agents.runtime_guard import get_operational_status

        mock_ps.return_value = False

        status = get_operational_status()

        # Check all expected keys
        expected_keys = {
            "operational",
            "p0_agents_running",
            "p0_agents_total",
            "p1_agents_running",
            "p1_agents_total",
            "agents",
            "blockers",
            "checked_at",
        }

        assert set(status.keys()) == expected_keys

        # Check types
        assert isinstance(status["operational"], bool)
        assert isinstance(status["p0_agents_running"], int)
        assert isinstance(status["p0_agents_total"], int)
        assert isinstance(status["p1_agents_running"], int)
        assert isinstance(status["p1_agents_total"], int)
        assert isinstance(status["agents"], list)
        assert isinstance(status["blockers"], list)
        assert isinstance(status["checked_at"], float)


class TestRuntimeGuardCLI:
    """Test runtime_guard as CLI tool."""

    @patch('aican.agents.runtime_guard._ps_contains')
    def test_runtime_guard_main_can_be_called(self, mock_ps):
        """Test runtime_guard.main() can be called."""
        from aican.agents.runtime_guard import main
        import sys
        from io import StringIO

        # Mock ps aux to return True (all running)
        mock_ps.return_value = True

        # Capture stdout
        captured_output = StringIO()
        old_stdout = sys.stdout
        sys.stdout = captured_output

        try:
            # Should exit with 0 when operational
            with pytest.raises(SystemExit) as exc_info:
                main()

            assert exc_info.value.code == 0

            # Check output contains JSON
            output = captured_output.getvalue()
            assert "operational" in output

            # Verify it's valid JSON
            json_start = output.find("{")
            json_str = output[json_start:output.find("}", json_start) + 1]
            data = json.loads(json_str)
            assert "operational" in data

        finally:
            sys.stdout = old_stdout


if __name__ == "__main__":
    # Allow running tests directly
    pytest.main([__file__, "-v"])
