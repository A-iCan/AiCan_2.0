"""Tests for A2A (Agent-to-Agent) Protocol.

Tests the industry-standard A2A protocol implementation compatible with
Salesforce Agentforce, Google Vertex AI, and AWS Bedrock.
"""

import pytest
from datetime import datetime

from aican.protocols.a2a_protocol import (
    AgentCapability,
    AgentMetadata,
    A2AMessage,
    A2AResponse,
    AgentRegistry
)


class TestAgentMetadata:
    """Test AgentMetadata dataclass."""

    def test_create_agent_metadata(self):
        """Test creating agent metadata."""
        metadata = AgentMetadata(
            agent_id="test-agent-1",
            name="Test Agent",
            capabilities=[AgentCapability.CODE_GENERATION],
            endpoint="http://localhost:8000/agent",
            version="1.0.0"
        )

        assert metadata.agent_id == "test-agent-1"
        assert metadata.name == "Test Agent"
        assert AgentCapability.CODE_GENERATION in metadata.capabilities
        assert metadata.status == "available"
        assert metadata.max_concurrent_tasks == 5

    def test_metadata_defaults(self):
        """Test default values in metadata."""
        metadata = AgentMetadata(
            agent_id="test-agent",
            name="Test",
            capabilities=[],
            endpoint="http://test",
            version="1.0"
        )

        assert metadata.success_rate == 1.0
        assert metadata.average_latency_ms == 0.0
        assert isinstance(metadata.registered_at, datetime)


class TestA2AMessage:
    """Test A2AMessage dataclass."""

    def test_create_a2a_message(self):
        """Test creating A2A message."""
        message = A2AMessage(
            sender_id="agent-1",
            recipient_id="agent-2",
            task_description="Generate code for sorting algorithm",
            capabilities_required=[AgentCapability.CODE_GENERATION],
            priority=8,
            correlation_id="task-123"
        )

        assert message.sender_id == "agent-1"
        assert message.recipient_id == "agent-2"
        assert message.priority == 8
        assert len(message.message_id) > 0

    def test_message_defaults(self):
        """Test default message values."""
        message = A2AMessage()

        assert message.priority == 5
        assert message.timeout_seconds == 300
        assert isinstance(message.timestamp, datetime)
        assert isinstance(message.context, dict)


class TestA2AResponse:
    """Test A2AResponse dataclass."""

    def test_create_successful_response(self):
        """Test creating successful response."""
        response = A2AResponse(
            message_id="resp-1",
            original_message_id="msg-1",
            sender_id="agent-2",
            status="success",
            result={"code": "def sort(arr): return sorted(arr)"},
            duration_ms=150.5
        )

        assert response.status == "success"
        assert response.result["code"] is not None
        assert response.duration_ms == 150.5
        assert response.error is None

    def test_create_error_response(self):
        """Test creating error response."""
        response = A2AResponse(
            message_id="resp-2",
            original_message_id="msg-2",
            sender_id="agent-3",
            status="error",
            error="Agent timeout after 300s"
        )

        assert response.status == "error"
        assert "timeout" in response.error
        assert response.result is None


class TestAgentRegistry:
    """Test AgentRegistry functionality."""

    @pytest.fixture
    def registry(self):
        """Create agent registry fixture."""
        return AgentRegistry()

    @pytest.fixture
    def sample_metadata(self):
        """Create sample agent metadata."""
        return AgentMetadata(
            agent_id="code-agent-1",
            name="Code Agent",
            capabilities=[
                AgentCapability.CODE_GENERATION,
                AgentCapability.CODE_REVIEW
            ],
            endpoint="http://localhost:8001",
            version="1.0.0"
        )

    def test_register_agent(self, registry, sample_metadata):
        """Test registering an agent."""
        registry.register_agent(
            agent_id=sample_metadata.agent_id,
            capabilities=sample_metadata.capabilities,
            endpoint=sample_metadata.endpoint,
            metadata=sample_metadata
        )

        # Verify agent is registered
        agent = registry.get_agent("code-agent-1")
        assert agent is not None
        assert agent.name == "Code Agent"

    def test_find_agents_by_capability(self, registry):
        """Test finding agents by capability."""
        # Register multiple agents
        agent1 = AgentMetadata(
            agent_id="agent-1",
            name="Agent 1",
            capabilities=[AgentCapability.CODE_GENERATION],
            endpoint="http://localhost:8001",
            version="1.0"
        )
        agent2 = AgentMetadata(
            agent_id="agent-2",
            name="Agent 2",
            capabilities=[AgentCapability.CODE_REVIEW],
            endpoint="http://localhost:8002",
            version="1.0"
        )
        agent3 = AgentMetadata(
            agent_id="agent-3",
            name="Agent 3",
            capabilities=[
                AgentCapability.CODE_GENERATION,
                AgentCapability.DEPLOYMENT
            ],
            endpoint="http://localhost:8003",
            version="1.0"
        )

        registry.register_agent("agent-1", agent1.capabilities, agent1.endpoint, agent1)
        registry.register_agent("agent-2", agent2.capabilities, agent2.endpoint, agent2)
        registry.register_agent("agent-3", agent3.capabilities, agent3.endpoint, agent3)

        # Find agents with CODE_GENERATION capability
        code_agents = registry.find_agents(AgentCapability.CODE_GENERATION)

        assert len(code_agents) == 2
        agent_ids = [a.agent_id for a in code_agents]
        assert "agent-1" in agent_ids
        assert "agent-3" in agent_ids

    def test_find_agents_with_filters(self, registry):
        """Test finding agents with filters."""
        # Register agents with different success rates
        agent1 = AgentMetadata(
            agent_id="agent-high",
            name="High Success Agent",
            capabilities=[AgentCapability.DEPLOYMENT],
            endpoint="http://localhost:8001",
            version="1.0"
        )
        agent1.success_rate = 0.95

        agent2 = AgentMetadata(
            agent_id="agent-low",
            name="Low Success Agent",
            capabilities=[AgentCapability.DEPLOYMENT],
            endpoint="http://localhost:8002",
            version="1.0"
        )
        agent2.success_rate = 0.60

        registry.register_agent("agent-high", agent1.capabilities, agent1.endpoint, agent1)
        registry.register_agent("agent-low", agent2.capabilities, agent2.endpoint, agent2)

        # Find agents with min success rate of 0.80
        agents = registry.find_agents(
            AgentCapability.DEPLOYMENT,
            filters={"min_success_rate": 0.80}
        )

        assert len(agents) == 1
        assert agents[0].agent_id == "agent-high"

    def test_find_agents_sorted_by_performance(self, registry):
        """Test that agents are sorted by performance."""
        # Register agents with different performance metrics
        agent1 = AgentMetadata(
            agent_id="agent-fast",
            name="Fast Agent",
            capabilities=[AgentCapability.MONITORING],
            endpoint="http://localhost:8001",
            version="1.0"
        )
        agent1.success_rate = 0.95
        agent1.average_latency_ms = 100.0

        agent2 = AgentMetadata(
            agent_id="agent-slow",
            name="Slow Agent",
            capabilities=[AgentCapability.MONITORING],
            endpoint="http://localhost:8002",
            version="1.0"
        )
        agent2.success_rate = 0.90
        agent2.average_latency_ms = 500.0

        registry.register_agent("agent-fast", agent1.capabilities, agent1.endpoint, agent1)
        registry.register_agent("agent-slow", agent2.capabilities, agent2.endpoint, agent2)

        agents = registry.find_agents(AgentCapability.MONITORING)

        # Should be sorted by success rate (descending)
        assert agents[0].agent_id == "agent-fast"
        assert agents[1].agent_id == "agent-slow"

    def test_deregister_agent(self, registry, sample_metadata):
        """Test deregistering an agent."""
        registry.register_agent(
            sample_metadata.agent_id,
            sample_metadata.capabilities,
            sample_metadata.endpoint,
            sample_metadata
        )

        # Verify agent exists
        assert registry.get_agent("code-agent-1") is not None

        # Deregister
        registry.deregister_agent("code-agent-1")

        # Verify agent is removed
        assert registry.get_agent("code-agent-1") is None

    def test_update_agent_metrics(self, registry, sample_metadata):
        """Test updating agent metrics."""
        registry.register_agent(
            sample_metadata.agent_id,
            sample_metadata.capabilities,
            sample_metadata.endpoint,
            sample_metadata
        )

        # Update metrics
        registry.update_agent_metrics(
            "code-agent-1",
            success_rate=0.85,
            average_latency_ms=250.0,
            status="busy"
        )

        agent = registry.get_agent("code-agent-1")
        assert agent.success_rate == 0.85
        assert agent.average_latency_ms == 250.0
        assert agent.status == "busy"

    def test_filter_by_status(self, registry):
        """Test filtering agents by status."""
        agent1 = AgentMetadata(
            agent_id="agent-available",
            name="Available Agent",
            capabilities=[AgentCapability.BUSINESS_LOGIC],
            endpoint="http://localhost:8001",
            version="1.0",
            status="available"
        )

        agent2 = AgentMetadata(
            agent_id="agent-busy",
            name="Busy Agent",
            capabilities=[AgentCapability.BUSINESS_LOGIC],
            endpoint="http://localhost:8002",
            version="1.0",
            status="busy"
        )

        registry.register_agent("agent-available", agent1.capabilities, agent1.endpoint, agent1)
        registry.register_agent("agent-busy", agent2.capabilities, agent2.endpoint, agent2)

        # Find only available agents
        available = registry.find_agents(
            AgentCapability.BUSINESS_LOGIC,
            filters={"status": "available"}
        )

        assert len(available) == 1
        assert available[0].agent_id == "agent-available"

    def test_get_nonexistent_agent(self, registry):
        """Test getting non-existent agent."""
        agent = registry.get_agent("nonexistent")
        assert agent is None

    def test_find_agents_no_results(self, registry):
        """Test finding agents when no matches."""
        agents = registry.find_agents(AgentCapability.DATA_ANALYSIS)
        assert len(agents) == 0


@pytest.mark.integration
class TestA2AIntegration:
    """Integration tests for A2A protocol."""

    def test_full_agent_discovery_workflow(self):
        """Test complete agent discovery workflow."""
        registry = AgentRegistry()

        # Register multiple agents
        agents_data = [
            ("code-gen", AgentCapability.CODE_GENERATION, 0.95, 150.0),
            ("code-review", AgentCapability.CODE_REVIEW, 0.90, 200.0),
            ("deployment", AgentCapability.DEPLOYMENT, 0.85, 300.0),
        ]

        for agent_id, capability, success, latency in agents_data:
            metadata = AgentMetadata(
                agent_id=agent_id,
                name=f"{agent_id.replace('-', ' ').title()}",
                capabilities=[capability],
                endpoint=f"http://localhost:8000/{agent_id}",
                version="1.0"
            )
            metadata.success_rate = success
            metadata.average_latency_ms = latency

            registry.register_agent(agent_id, [capability], metadata.endpoint, metadata)

        # Discover best agent for code generation
        candidates = registry.find_agents(
            AgentCapability.CODE_GENERATION,
            filters={"min_success_rate": 0.90}
        )

        assert len(candidates) == 1
        assert candidates[0].agent_id == "code-gen"
        assert candidates[0].success_rate == 0.95

    def test_message_response_correlation(self):
        """Test message and response correlation."""
        # Create message
        message = A2AMessage(
            sender_id="client-agent",
            recipient_id="server-agent",
            task_description="Execute task",
            correlation_id="correlation-123"
        )

        # Create response
        response = A2AResponse(
            message_id="response-1",
            original_message_id=message.message_id,
            sender_id="server-agent",
            status="success",
            result={"completed": True}
        )

        # Verify correlation
        assert response.original_message_id == message.message_id
        assert message.correlation_id == "correlation-123"
