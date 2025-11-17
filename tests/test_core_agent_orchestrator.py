"""
Tests for Core Agent Orchestrator

Verifies that the orchestrator correctly reads the configuration and filters agents
according to the persistence policy.

Test Requirements (from GG's directive):
1. The orchestrator attempts to start exactly 4 agents
2. It correctly omits the 60+ experimental agents (7 on-demand agents in our case)
"""

import json
import pytest
from pathlib import Path
import sys

# Add parent directory to path to import the orchestrator
sys.path.insert(0, str(Path(__file__).parent.parent))

from services.orchestrator.core_agent_orchestrator import (
    load_agent_runtime,
    PERSISTENT_AGENT_NAMES,
    RUNTIME_CONFIG_PATH
)


class TestCoreAgentOrchestrator:
    """Test suite for Core Agent Orchestrator"""

    def test_config_file_exists(self):
        """Verify that the runtime configuration file exists"""
        config_path = Path(RUNTIME_CONFIG_PATH)
        assert config_path.exists(), f"Config file not found at {RUNTIME_CONFIG_PATH}"

    def test_config_file_valid_json(self):
        """Verify that the configuration file is valid JSON"""
        config_path = Path(RUNTIME_CONFIG_PATH)
        with open(config_path, 'r') as f:
            data = json.load(f)

        assert 'core_agents' in data, "Config must have 'core_agents' key"
        assert isinstance(data['core_agents'], dict), "'core_agents' must be a dictionary"

    def test_load_agent_runtime(self):
        """Test that load_agent_runtime correctly parses the config"""
        agents = load_agent_runtime(RUNTIME_CONFIG_PATH)

        assert isinstance(agents, dict), "load_agent_runtime should return a dictionary"
        assert len(agents) > 0, "Should load at least one agent"

    def test_persistent_agents_count(self):
        """
        CRITICAL TEST: Verify exactly 4 persistent agents are configured.

        This is the core requirement from GG's directive:
        - WorkflowConfigurationAgent (Control Plane)
        - AgentMonitor (Monitoring Plane)
        - RefinedAgentCleanup (Janitor)
        - Deployment (Deployment Controller)
        """
        agents = load_agent_runtime(RUNTIME_CONFIG_PATH)

        persistent_count = sum(
            1 for name, metadata in agents.items()
            if metadata.get('persistence') == 'persistent' or name in PERSISTENT_AGENT_NAMES
        )

        assert persistent_count == 4, (
            f"Expected exactly 4 persistent agents, found {persistent_count}. "
            "This violates the core architecture requirement."
        )

    def test_on_demand_agents_count(self):
        """
        Verify that on-demand agents are correctly configured and NOT started persistently.
        """
        agents = load_agent_runtime(RUNTIME_CONFIG_PATH)

        on_demand_count = sum(
            1 for name, metadata in agents.items()
            if metadata.get('persistence') == 'on_demand'
        )

        # Should have 7 on-demand agents (11 total - 4 persistent = 7)
        assert on_demand_count >= 7, (
            f"Expected at least 7 on-demand agents, found {on_demand_count}"
        )

    def test_persistent_agent_names(self):
        """
        Verify that all 4 required persistent agents are present in the config.
        """
        agents = load_agent_runtime(RUNTIME_CONFIG_PATH)

        required_agents = {
            "WorkflowConfigurationAgent",
            "AgentMonitor",
            "RefinedAgentCleanup",
            "Deployment"
        }

        # Check which persistent agents are actually in the config
        persistent_agents_in_config = {
            name for name, metadata in agents.items()
            if metadata.get('persistence') == 'persistent' or name in PERSISTENT_AGENT_NAMES
        }

        # Verify all required agents are present
        missing_agents = required_agents - persistent_agents_in_config
        assert not missing_agents, (
            f"Missing required persistent agents: {missing_agents}"
        )

    def test_agent_metadata_structure(self):
        """
        Verify that each agent has the required metadata fields.
        """
        agents = load_agent_runtime(RUNTIME_CONFIG_PATH)

        required_fields = ['persistence', 'role', 'primary_function', 'entrypoint']

        for name, metadata in agents.items():
            for field in required_fields:
                assert field in metadata, (
                    f"Agent '{name}' missing required field: '{field}'"
                )

    def test_persistent_agents_have_restart_policy(self):
        """
        Verify that persistent agents have a restart policy defined.
        """
        agents = load_agent_runtime(RUNTIME_CONFIG_PATH)

        for name, metadata in agents.items():
            if metadata.get('persistence') == 'persistent':
                assert 'restart_policy' in metadata, (
                    f"Persistent agent '{name}' must have a restart_policy"
                )
                assert metadata['restart_policy'] in ['always', 'on-failure', 'unless-stopped'], (
                    f"Invalid restart_policy for agent '{name}': {metadata.get('restart_policy')}"
                )

    def test_on_demand_agents_have_timeout(self):
        """
        Verify that on-demand agents have a timeout configured.
        """
        agents = load_agent_runtime(RUNTIME_CONFIG_PATH)

        for name, metadata in agents.items():
            if metadata.get('persistence') == 'on_demand':
                assert 'timeout_seconds' in metadata, (
                    f"On-demand agent '{name}' must have a timeout_seconds"
                )
                assert isinstance(metadata['timeout_seconds'], int), (
                    f"timeout_seconds for agent '{name}' must be an integer"
                )
                assert metadata['timeout_seconds'] > 0, (
                    f"timeout_seconds for agent '{name}' must be positive"
                )

    def test_no_experimental_agents_persistent(self):
        """
        CRITICAL TEST: Verify that experimental/on-demand agents are NOT marked as persistent.

        This prevents the "agent zoo" problem where too many agents run continuously.
        """
        agents = load_agent_runtime(RUNTIME_CONFIG_PATH)

        # On-demand agents should never be persistent
        on_demand_names = {
            "ResearchAgent", "CodeAgent", "TestAgent", "DocumentationAgent",
            "IntegrationAgent", "SecurityAgent", "AnalyticsAgent"
        }

        for name in on_demand_names:
            if name in agents:
                persistence = agents[name].get('persistence')
                assert persistence == 'on_demand', (
                    f"Agent '{name}' should be on_demand but is: {persistence}"
                )


@pytest.mark.integration
class TestOrchestratorExecution:
    """Integration tests for orchestrator execution (requires running the orchestrator)"""

    def test_orchestrator_imports(self):
        """Verify that the orchestrator module can be imported without errors"""
        from services.orchestrator import core_agent_orchestrator

        assert hasattr(core_agent_orchestrator, 'main'), "Orchestrator must have main() function"
        assert hasattr(core_agent_orchestrator, 'start_persistent_agents'), (
            "Orchestrator must have start_persistent_agents() function"
        )

    def test_persistent_agent_class(self):
        """Verify that PersistentAgent class is properly defined"""
        from services.orchestrator.core_agent_orchestrator import PersistentAgent

        # Create a mock agent
        metadata = {
            'persistence': 'persistent',
            'role': 'test',
            'primary_function': 'Testing',
            'entrypoint': 'test.module',
            'health_check_interval_seconds': 30
        }

        agent = PersistentAgent('TestAgent', metadata)

        assert agent.name == 'TestAgent'
        assert agent.metadata == metadata
        assert not agent.is_running, "Agent should not be running initially"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
