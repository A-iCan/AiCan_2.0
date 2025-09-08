"""
Unit Tests for Tu Agent and Specialized Agents

Comprehensive unit tests covering Tu Agent functionality, workflow orchestration,
chain of command, approval processes, and modular component integration.
"""

import asyncio
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List
from unittest.mock import AsyncMock, MagicMock, Mock, patch

import pytest

from aican.agents.specialized import BaseSpecializedAgent
from aican.agents.tu_agent.core import TuAgent, create_tu_agent
from aican.state.models import AiCanAgentState, Artifact, ArtifactType
from tests.conftest import (
    PerformanceMetrics,
    assert_performance_metrics,
    assert_workflow_result,
    create_test_artifact,
)


class TestTuAgentCore:
    """Test Tu Agent core functionality"""

    @pytest.fixture
    async def tu_agent(self):
        """Create Tu Agent for testing"""
        agent = create_tu_agent("test_tu_agent")
        await agent.initialize()
        return agent

    @pytest.mark.asyncio
    async def test_tu_agent_initialization(self, tu_agent):
        """Test Tu Agent initialization"""
        assert tu_agent.agent_id == "test_tu_agent"
        assert tu_agent.is_active
        assert tu_agent.orchestrator is not None
        assert tu_agent.workflow_orchestrator is not None
        assert tu_agent.credential_manager is not None
        assert tu_agent.cache_manager is not None
        assert isinstance(tu_agent.metrics, dict)
        assert tu_agent.metrics["workflows_executed"] == 0

    def test_tu_agent_capabilities(self, tu_agent):
        """Test Tu Agent capabilities definition"""
        capabilities = tu_agent._define_capabilities()

        # Verify core orchestration capabilities
        assert "multi_agent_coordination" in capabilities
        assert "workflow_management" in capabilities
        assert "task_decomposition" in capabilities
        assert "natural_language_processing" in capabilities

        # Verify remote development capabilities
        assert "vscode_setup" in capabilities
        assert "ssh_configuration" in capabilities
        assert "security_hardening" in capabilities

        # Verify integration capabilities
        assert "notion_api" in capabilities
        assert "real_time_sync" in capabilities
        assert "error_recovery" in capabilities

        # Verify advanced features
        assert "dynamic_team_formation" in capabilities
        assert "modular_architecture" in capabilities

        # Verify all capabilities have reasonable confidence scores
        for capability, confidence in capabilities.items():
            assert 0.0 <= confidence <= 1.0
            assert confidence >= 0.8  # Tu should have high confidence

    @pytest.mark.asyncio
    async def test_task_description_extraction(self, tu_agent, mock_agent_state):
        """Test task description extraction from agent state"""
        # Test with tasks array
        description = tu_agent._extract_task_description(mock_agent_state)
        assert description == "Test workflow execution"

        # Test with messages only
        state_with_messages = {
            "messages": [
                {
                    "role": "user",
                    "content": "Execute comprehensive development workflow",
                }
            ]
        }
        description = tu_agent._extract_task_description(state_with_messages)
        assert description == "Execute comprehensive development workflow"

        # Test with empty state
        empty_state = {}
        description = tu_agent._extract_task_description(empty_state)
        assert description == "general workflow orchestration"

    def test_workflow_type_determination(self, tu_agent):
        """Test workflow type determination logic"""
        test_cases = [
            ("Update notion documentation", "notion_integration"),
            ("Setup remote development environment", "remote_development"),
            ("Comprehensive development workflow", "comprehensive_development"),
            ("Custom task processing", "custom"),
            ("notion sync and documentation", "notion_integration"),
            ("vscode remote setup", "remote_development"),
        ]

        for task_description, expected_type in test_cases:
            workflow_type = tu_agent._determine_workflow_type(task_description)
            assert workflow_type == expected_type

    @pytest.mark.asyncio
    async def test_workflow_execution_start(self, tu_agent, mock_agent_state):
        """Test workflow execution start"""
        with patch.object(
            tu_agent.workflow_orchestrator, "start_workflow"
        ) as mock_start:
            mock_start.return_value = "workflow_123"

            workflow_id = await tu_agent._start_workflow_execution(
                "notion_integration", "Test workflow", mock_agent_state
            )

            assert workflow_id == "workflow_123"
            assert workflow_id in tu_agent.active_workflows

            # Verify correct template mapping
            mock_start.assert_called_once()
            args, kwargs = mock_start.call_args
            assert (
                args[0] == "notion_workflow_sync"
            )  # Template ID for notion_integration

            context = args[1]
            assert context["task_description"] == "Test workflow"
            assert context["workflow_type"] == "notion_integration"
            assert context["agent_state"] == mock_agent_state

    @pytest.mark.asyncio
    async def test_workflow_monitoring_completion(self, tu_agent, mock_agent_state):
        """Test workflow monitoring and completion"""
        workflow_id = "test_workflow_001"

        # Mock workflow status progression
        final_status = {
            "is_active": False,
            "status": "completed",
            "phases": [],
            "duration_seconds": 2.5,
            "success_rate": 1.0,
        }
        status_progression = [
            {"is_active": True, "status": "running"},
            {"is_active": True, "status": "running"},
            final_status,
            final_status,  # Called again for final status
        ]

        with patch.object(
            tu_agent.workflow_orchestrator, "get_workflow_status"
        ) as mock_status:
            mock_status.side_effect = status_progression

            with patch.object(tu_agent, "_sync_workflow_to_notion") as mock_sync:
                mock_sync.return_value = None

                # Add workflow to active workflows
                tu_agent.active_workflows[workflow_id] = workflow_id

                result = await tu_agent._execute_workflow_with_monitoring(
                    workflow_id, mock_agent_state
                )

                assert result["success"]
                assert result["workflow_status"]["status"] == "completed"
                assert "artifact" in result
                assert "confidence" in result
                assert result["integration_status"] == "active"

                # Verify Notion sync was called
                mock_sync.assert_called_once()

    @pytest.mark.asyncio
    async def test_workflow_monitoring_failure(self, tu_agent, mock_agent_state):
        """Test workflow monitoring with failure"""
        workflow_id = "test_workflow_002"

        with patch.object(
            tu_agent.workflow_orchestrator, "get_workflow_status"
        ) as mock_status:
            mock_status.return_value = None  # Simulate workflow not found

            tu_agent.active_workflows[workflow_id] = workflow_id

            with pytest.raises(Exception):  # Should raise WorkflowError
                await tu_agent._execute_workflow_with_monitoring(
                    workflow_id, mock_agent_state
                )

    @pytest.mark.asyncio
    async def test_notion_sync_integration(self, tu_agent, mock_agent_state):
        """Test Notion sync integration"""
        workflow_id = "sync_test_workflow"
        workflow_status = {
            "name": "Test Workflow",
            "phases": [{"status": "completed"}],
            "duration_seconds": 1.5,
            "success_rate": 1.0,
        }

        with patch(
            "aican.agents.tu_agent.core.NotionIntegrationEngine"
        ) as mock_notion_engine:
            mock_engine_instance = AsyncMock()
            mock_notion_engine.return_value.__aenter__.return_value = (
                mock_engine_instance
            )

            mock_engine_instance.sync_workflow_to_notion.return_value = Mock(
                url="https://notion.so/test"
            )
            mock_engine_instance.trigger_n8n_workflow.return_value = {"success": True}

            initial_notion_syncs = tu_agent.metrics["notion_syncs"]
            initial_n8n_triggers = tu_agent.metrics["n8n_triggers"]

            await tu_agent._sync_workflow_to_notion(
                workflow_id, workflow_status, mock_agent_state
            )

            # Verify metrics were updated
            assert tu_agent.metrics["notion_syncs"] == initial_notion_syncs + 1
            assert tu_agent.metrics["n8n_triggers"] == initial_n8n_triggers + 1

            # Verify Notion engine was called correctly
            mock_engine_instance.sync_workflow_to_notion.assert_called_once()
            mock_engine_instance.trigger_n8n_workflow.assert_called_once()

    @pytest.mark.asyncio
    async def test_notion_sync_error_handling(self, tu_agent, mock_agent_state):
        """Test Notion sync error handling"""
        workflow_id = "error_test_workflow"
        workflow_status = {"name": "Test Workflow"}

        with patch(
            "aican.agents.tu_agent.core.NotionIntegrationEngine"
        ) as mock_notion_engine:
            mock_notion_engine.side_effect = Exception("Notion API error")

            # Should not raise exception, just log error
            await tu_agent._sync_workflow_to_notion(
                workflow_id, workflow_status, mock_agent_state
            )

            # Metrics should not be updated on error
            assert tu_agent.metrics["notion_syncs"] == 0

    def test_workflow_artifact_creation(self, tu_agent):
        """Test workflow artifact creation"""
        workflow_id = "artifact_test_workflow"
        workflow_status = {
            "phases": [
                {"status": "completed"},
                {"status": "completed"},
                {"status": "failed"},
            ],
            "success_rate": 0.8,
            "duration_seconds": 3.2,
            "template_id": "test_template",
        }

        artifact = tu_agent._create_workflow_artifact(workflow_id, workflow_status)

        # Check that artifact is a dictionary with required fields
        assert isinstance(artifact, dict)
        assert "type" in artifact
        assert "created_by" in artifact
        assert "version" in artifact
        assert "validation_status" in artifact

        assert artifact["type"] == ArtifactType.CONFIGURATION
        assert artifact["created_by"] == tu_agent.agent_id
        assert artifact["version"] == "2.0_modular"
        assert artifact["validation_status"] == "validated"

        # Verify content structure
        content = artifact["content"]
        assert "workflow_execution" in content
        assert "performance_metrics" in content
        assert "agent_capabilities" in content
        assert "execution_summary" in content

        execution_summary = content["execution_summary"]
        assert execution_summary["phases_total"] == 3
        assert execution_summary["phases_completed"] == 2
        assert execution_summary["success_rate"] == 0.8
        assert execution_summary["duration_seconds"] == 3.2

        # Verify metadata
        metadata = artifact["metadata"]
        assert metadata["workflow_id"] == workflow_id
        assert metadata["template_id"] == "test_template"
        assert metadata["agent_version"] == "2.0_modular"
        assert "modular_components" in metadata
        assert "integration_features" in metadata

    def test_confidence_calculation(self, tu_agent):
        """Test confidence score calculation"""
        test_cases = [
            ({"success_rate": 1.0, "status": "completed"}, 1.0),  # Perfect execution
            ({"success_rate": 0.8, "status": "completed"}, 0.98),  # Good execution
            ({"success_rate": 0.5, "status": "completed"}, 0.95),  # Decent execution
            ({"success_rate": 0.8, "status": "failed"}, 0.78),  # Failed execution
            ({"success_rate": 0.0, "status": "failed"}, 0.65),  # Complete failure
        ]

        for workflow_status, expected_min_confidence in test_cases:
            confidence = tu_agent._calculate_confidence(workflow_status)
            assert 0.0 <= confidence <= 0.99
            assert confidence >= expected_min_confidence - 0.05  # Allow small variance

    def test_metrics_updating(self, tu_agent):
        """Test performance metrics updating"""
        initial_metrics = tu_agent.metrics.copy()

        # Simulate successful execution
        tu_agent._update_metrics(True, 2.5)

        assert (
            tu_agent.metrics["workflows_executed"]
            == initial_metrics["workflows_executed"] + 1
        )
        assert (
            tu_agent.metrics["successful_workflows"]
            == initial_metrics["successful_workflows"] + 1
        )
        assert (
            tu_agent.metrics["failed_workflows"] == initial_metrics["failed_workflows"]
        )
        assert tu_agent.metrics["average_execution_time"] > 0

        # Simulate failed execution
        tu_agent._update_metrics(False, 1.0)

        assert (
            tu_agent.metrics["workflows_executed"]
            == initial_metrics["workflows_executed"] + 2
        )
        assert (
            tu_agent.metrics["successful_workflows"]
            == initial_metrics["successful_workflows"] + 1
        )
        assert (
            tu_agent.metrics["failed_workflows"]
            == initial_metrics["failed_workflows"] + 1
        )
        assert tu_agent.metrics["error_count"] == initial_metrics["error_count"] + 1

    def test_performance_summary(self, tu_agent):
        """Test performance summary generation"""
        # Execute some operations to populate metrics
        tu_agent._update_metrics(True, 1.5)
        tu_agent._update_metrics(True, 2.0)
        tu_agent._update_metrics(False, 0.5)

        summary = tu_agent._get_performance_summary()

        assert "execution_metrics" in summary
        assert "success_rate" in summary
        assert "active_workflows" in summary
        assert "cache_performance" in summary
        assert "capabilities_count" in summary
        assert "modular_components" in summary

        # Verify success rate calculation
        expected_success_rate = 2 / 3  # 2 successful out of 3 total
        assert abs(summary["success_rate"] - expected_success_rate) < 0.01

        assert summary["capabilities_count"] == len(tu_agent.capabilities)
        assert "core" in summary["modular_components"]
        assert "workflow" in summary["modular_components"]

    @pytest.mark.asyncio
    async def test_comprehensive_status(self, tu_agent):
        """Test comprehensive status reporting"""
        status = await tu_agent.get_comprehensive_status()

        assert "agent_info" in status
        assert "performance_metrics" in status
        assert "active_workflows" in status
        assert "component_status" in status
        assert "security_summary" in status
        assert "timestamp" in status

        agent_info = status["agent_info"]
        assert agent_info["id"] == tu_agent.agent_id
        assert agent_info["version"] == "2.0_modular"
        assert "capabilities" in agent_info

        component_status = status["component_status"]
        assert component_status["workflow_orchestrator"] == "active"
        assert component_status["notion_integration"] == "available"
        assert component_status["credential_manager"] == "active"
        assert component_status["cache_manager"] == "active"

    @pytest.mark.asyncio
    async def test_full_execution_workflow(self, tu_agent, mock_agent_state):
        """Test complete execution workflow"""
        with patch.object(tu_agent, "_start_workflow_execution") as mock_start:
            mock_start.return_value = "full_test_workflow"

            with patch.object(
                tu_agent, "_execute_workflow_with_monitoring"
            ) as mock_monitor:
                mock_monitor.return_value = {
                    "success": True,
                    "workflow_status": {"status": "completed", "duration_seconds": 2.0},
                    "artifact": create_test_artifact(),
                    "confidence": 0.95,
                    "integration_status": "active",
                    "performance_metrics": {},
                }

                result = await tu_agent.execute(mock_agent_state)

                assert result["success"] == True
                assert "execution_time" in result
                assert result["agent_version"] == "2.0_modular"
                assert "timestamp" in result
                assert "workflow_id" in result

                # Verify methods were called
                mock_start.assert_called_once()
                mock_monitor.assert_called_once()

    @pytest.mark.asyncio
    async def test_execution_error_handling(self, tu_agent, mock_agent_state):
        """Test execution error handling"""
        with patch.object(tu_agent, "_start_workflow_execution") as mock_start:
            mock_start.side_effect = Exception("Workflow start error")

            result = await tu_agent.execute(mock_agent_state)

            assert result["success"] == False
            assert "error" in result
            assert result["error_type"] == "Exception"
            assert "execution_time" in result
            assert result["agent_version"] == "2.0_modular"

            # Verify metrics were updated for failure
            assert tu_agent.metrics["error_count"] > 0
            assert tu_agent.metrics["failed_workflows"] > 0


class TestTuAgentFactory:
    """Test Tu Agent factory function"""

    def test_create_tu_agent_default(self):
        """Test creating Tu Agent with default parameters"""
        agent = create_tu_agent()

        assert agent.agent_id == "tu_master_orchestrator"
        assert agent.orchestrator is not None
        assert agent.workflow_orchestrator is not None
        assert agent.credential_manager is not None
        assert agent.cache_manager is not None

    def test_create_tu_agent_custom_id(self):
        """Test creating Tu Agent with custom ID"""
        custom_id = "custom_tu_agent_001"
        agent = create_tu_agent(agent_id=custom_id)

        assert agent.agent_id == custom_id

    def test_create_tu_agent_with_config(self):
        """Test creating Tu Agent with custom configuration"""
        custom_config = {"test_attribute": "test_value"}

        agent = create_tu_agent(custom_config=custom_config)

        # Since test_attribute doesn't exist on TuAgent, it shouldn't be set
        # But the factory should handle this gracefully
        assert hasattr(agent, "logger")  # Verify agent was created properly


class TestBaseSpecializedAgent:
    """Test base specialized agent functionality"""

    class TestSpecializedAgent(BaseSpecializedAgent):
        """Test implementation of specialized agent"""

        def _define_capabilities(self) -> Dict[str, float]:
            return {"test_capability": 0.9}

        async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
            return {"status": "completed", "test": True}

    @pytest.fixture
    def specialized_agent(self):
        return self.TestSpecializedAgent("test_specialized", None)

    @pytest.mark.asyncio
    async def test_specialized_agent_creation(self, specialized_agent):
        """Test specialized agent creation"""
        assert specialized_agent.agent_id == "test_specialized"
        assert hasattr(specialized_agent, "capabilities")

        await specialized_agent.initialize()
        assert specialized_agent.is_active

    @pytest.mark.asyncio
    async def test_specialized_agent_execution(
        self, specialized_agent, mock_agent_state
    ):
        """Test specialized agent execution"""
        await specialized_agent.initialize()

        result = await specialized_agent.execute(mock_agent_state)

        assert result["status"] == "completed"
        assert result["test"] == True

    def test_specialized_agent_capabilities(self, specialized_agent):
        """Test specialized agent capabilities"""
        capabilities = specialized_agent._define_capabilities()

        assert "test_capability" in capabilities
        assert capabilities["test_capability"] == 0.9


@pytest.mark.integration
class TestTuAgentChainOfCommand:
    """Test Tu Agent chain of command and approval workflows"""

    @pytest.fixture
    async def tu_agent_with_mocks(self):
        """Create Tu Agent with mocked dependencies for integration testing"""
        agent = create_tu_agent("integration_test_tu")
        await agent.initialize()
        return agent

    @pytest.mark.asyncio
    async def test_approval_workflow_sequence(
        self, tu_agent_with_mocks, mock_agent_state
    ):
        """Test the complete approval workflow sequence"""
        # Mock the workflow orchestrator to simulate approval flow
        with patch.object(
            tu_agent_with_mocks.workflow_orchestrator, "start_workflow"
        ) as mock_start:
            mock_start.return_value = "approval_workflow_001"

            with patch.object(
                tu_agent_with_mocks.workflow_orchestrator, "get_workflow_status"
            ) as mock_status:
                # Simulate approval workflow progression
                final_status = {
                    "is_active": False,
                    "status": "completed",
                    "phases": [],
                    "duration_seconds": 1.0,
                    "success_rate": 1.0,
                }
                mock_status.side_effect = [
                    {"is_active": True, "status": "pending_approval"},
                    {"is_active": True, "status": "approved_by_tu"},
                    final_status,
                    final_status,  # Called again for final status
                ]

                with patch.object(tu_agent_with_mocks, "_sync_workflow_to_notion"):
                    result = await tu_agent_with_mocks.execute(mock_agent_state)

                    assert result["success"]
                    assert "workflow_id" in result

                    # Verify Tu Agent acted as approval authority
                    mock_start.assert_called_once()
                    assert mock_status.call_count >= 2

    @pytest.mark.asyncio
    async def test_escalation_to_user(self, tu_agent_with_mocks, mock_agent_state):
        """Test escalation to user for restricted operations"""
        # Mock a scenario requiring user approval
        sensitive_state = mock_agent_state.copy()
        sensitive_state["tasks"][0]["description"] = "Access personal email data"

        with patch.object(
            tu_agent_with_mocks.workflow_orchestrator, "start_workflow"
        ) as mock_start:
            mock_start.return_value = "escalation_workflow_001"

            with patch.object(
                tu_agent_with_mocks.workflow_orchestrator, "get_workflow_status"
            ) as mock_status:
                mock_status.side_effect = [
                    {"is_active": True, "status": "escalated_to_user"},
                    {
                        "is_active": False,
                        "status": "user_approval_required",
                        "phases": [],
                        "duration_seconds": 0.5,
                        "success_rate": 0.0,
                    },
                ]

                result = await tu_agent_with_mocks.execute(sensitive_state)

                # Should complete but indicate user approval needed
                assert "workflow_id" in result
                # Tu should handle the escalation appropriately


@pytest.mark.performance
class TestTuAgentPerformance:
    """Test Tu Agent performance characteristics"""

    @pytest.mark.asyncio
    async def test_concurrent_workflow_execution(self, performance_test_data):
        """Test Tu Agent handling concurrent workflows"""
        agent = create_tu_agent("performance_test_tu")
        await agent.initialize()

        # Create multiple concurrent execution tasks
        tasks = []
        for i in range(performance_test_data["concurrent_workflows"]):
            mock_state = {
                "tasks": [{"description": f"Performance test workflow {i}"}],
                "session_id": f"perf_session_{i}",
            }

            # Mock the workflow execution to avoid external dependencies
            with patch.object(
                agent, "_execute_workflow_with_monitoring"
            ) as mock_monitor:
                mock_monitor.return_value = {
                    "success": True,
                    "workflow_status": {"status": "completed", "duration_seconds": 0.1},
                    "artifact": create_test_artifact(),
                    "confidence": 0.95,
                    "integration_status": "active",
                    "performance_metrics": {},
                }

                task = agent.execute(mock_state)
                tasks.append(task)

        start_time = time.time()
        results = await asyncio.gather(*tasks, return_exceptions=True)
        execution_time = time.time() - start_time

        # Verify all executions completed successfully
        successful_results = [
            r for r in results if isinstance(r, dict) and r.get("success")
        ]
        assert len(successful_results) == performance_test_data["concurrent_workflows"]

        # Performance metrics
        metrics = PerformanceMetrics(
            execution_time=execution_time,
            memory_usage=0,  # Would need actual monitoring
            cpu_usage=0.0,
            concurrent_operations=performance_test_data["concurrent_workflows"],
        )

        # Basic performance assertions
        assert execution_time < performance_test_data["max_execution_time"]
        assert (
            agent.metrics["workflows_executed"]
            == performance_test_data["concurrent_workflows"]
        )

    @pytest.mark.asyncio
    async def test_workflow_execution_latency(self, tu_agent):
        """Test Tu Agent workflow execution latency"""
        mock_state = {
            "tasks": [{"description": "Latency test workflow"}],
            "session_id": "latency_test",
        }

        # Mock quick workflow execution
        with patch.object(
            tu_agent, "_execute_workflow_with_monitoring"
        ) as mock_monitor:
            mock_monitor.return_value = {
                "success": True,
                "workflow_status": {"status": "completed", "duration_seconds": 0.05},
                "artifact": create_test_artifact(),
                "confidence": 0.95,
                "integration_status": "active",
                "performance_metrics": {},
            }

            start_time = time.time()
            result = await tu_agent.execute(mock_state)
            execution_time = time.time() - start_time

            assert result["success"]
            assert execution_time < 1.0  # Should complete within 1 second
            assert "execution_time" in result

    def test_memory_efficiency(self, tu_agent):
        """Test Tu Agent memory efficiency"""
        initial_metrics = tu_agent.metrics.copy()

        # Simulate many workflow executions to test memory management
        for i in range(100):
            tu_agent._update_metrics(True, 1.0)

        # Verify metrics are maintained efficiently
        assert tu_agent.metrics["workflows_executed"] == 100
        assert len(tu_agent.active_workflows) == 0  # Should not accumulate

        # Verify cache efficiency
        cache_stats = tu_agent.cache_manager.get_stats()
        assert "performance" in cache_stats
