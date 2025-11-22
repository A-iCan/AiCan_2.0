"""
Integration tests for Dev Science Orchestrator with SupervisorAgent

Tests the three-phase validation system:
1. Pre-execution: Hypothesis validation + guardrails
2. Execution: Run supervisor agent
3. Post-execution: Results validation + regression detection
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime, timezone

from aican.orchestrator.dev_science_orchestrator import (
    DevScienceOrchestrator,
    get_dev_science_orchestrator,
)
from aican.dev_science_method import DevScienceConfig, HypothesisState
from aican.state.models import AiCanAgentState, Task, TaskStatus


class MockSupervisorAgent:
    """Mock SupervisorAgent for testing"""

    def __init__(self):
        self.executions = []

    async def execute(self, state: AiCanAgentState) -> dict:
        """Mock execute method"""
        self.executions.append(state)
        return {
            "success": True,
            "final_state": state,
            "supervisor_metrics": {
                "decisions_made": 1,
                "successful_delegations": 1
            },
            "metrics": {
                "error_rate_percent": 0.5,
                "latency_p95_ms": 4000,
                "cost_per_request_dollars": 0.10,
                "success_rate_percent": 99,
                "validation_score_percent": 85,
                "performance_regression_percent": 10,
                "reliability_regression_percent": 5
            }
        }


@pytest.fixture
def mock_supervisor():
    """Create mock supervisor agent"""
    return MockSupervisorAgent()


@pytest.fixture
def orchestrator(mock_supervisor):
    """Create DevScienceOrchestrator instance"""
    config = DevScienceConfig(
        enable_hypothesis_validation=True,
        enable_metrics_collection=True,
        enable_regression_detection=True,
        enable_guardrails_enforcement=True,
        experiment_timeout_seconds=5
    )
    return DevScienceOrchestrator(mock_supervisor, config, enable_framework=True)


@pytest.fixture
def sample_state():
    """Create sample workflow state"""
    return AiCanAgentState(
        tasks=[Task(
            task_id="test_task_001",
            task_type="test",
            description="Test task",
            status=TaskStatus.PENDING
        )],
        domain_context={
            "error_rate_percent": 0.5,
            "latency_p95_ms": 4000
        }
    )


class TestDevScienceOrchestratorBasic:
    """Test basic orchestrator functionality"""

    @pytest.mark.asyncio
    async def test_orchestrator_initialization(self, orchestrator):
        """Test orchestrator initializes correctly"""
        assert orchestrator is not None
        assert orchestrator.enable_framework is True
        assert orchestrator.supervisor_agent is not None
        assert len(orchestrator.execution_history) == 0

    @pytest.mark.asyncio
    async def test_orchestrator_with_framework_disabled(self, mock_supervisor):
        """Test orchestrator executes without framework when disabled"""
        orchestrator = DevScienceOrchestrator(
            mock_supervisor,
            enable_framework=False
        )
        state = AiCanAgentState(tasks=[])

        result = await orchestrator.execute(state)

        # Should execute directly without framework
        assert "success" in result
        assert len(orchestrator.execution_history) == 0

    @pytest.mark.asyncio
    async def test_get_status(self, orchestrator):
        """Test status reporting"""
        status = orchestrator.get_status()

        assert "framework_enabled" in status
        assert "middleware_status" in status
        assert "executions" in status
        assert status["framework_enabled"] is True


class TestThreePhaseValidation:
    """Test the three-phase execution model"""

    @pytest.mark.asyncio
    async def test_phase_1_hypothesis_validation(self, orchestrator, sample_state):
        """Test Phase 1: Pre-execution validation"""
        # Create hypothesis first
        await orchestrator.middleware.validate_hypothesis(
            hypothesis_id="h_test_001",
            title="Test Hypothesis",
            description="Test",
            hypothesis_statement="If we execute, then we get results",
            success_criteria="Task completes",
            sample_size=10
        )

        # Execute with hypothesis
        result = await orchestrator.execute(
            sample_state,
            hypothesis_id="h_test_001",
            task_name="test_task"
        )

        assert result["status"] == "completed"
        assert result["hypothesis_id"] == "h_test_001"
        assert "execution_id" in result

    @pytest.mark.asyncio
    async def test_phase_1_blocks_invalid_hypothesis(self, orchestrator, sample_state):
        """Test Phase 1 blocks execution with invalid hypothesis"""
        result = await orchestrator.execute(
            sample_state,
            hypothesis_id="h_nonexistent",
            task_name="test_task"
        )

        assert result["status"] == "blocked"
        assert result["phase"] == "pre-execution"
        assert "Hypothesis not found" in result["reason"]

    @pytest.mark.asyncio
    async def test_phase_2_execution_success(self, orchestrator, sample_state):
        """Test Phase 2: Successful execution"""
        result = await orchestrator.execute(sample_state)

        assert result["status"] == "completed"
        assert "execution_result" in result
        assert "metrics" in result
        assert result["duration_ms"] >= 0

    @pytest.mark.asyncio
    async def test_phase_2_execution_failure(self, orchestrator, sample_state):
        """Test Phase 2 handles execution failures"""
        # Mock execution failure
        orchestrator.supervisor_agent.execute = AsyncMock(
            side_effect=Exception("Execution failed")
        )

        result = await orchestrator.execute(sample_state)

        assert result["status"] == "failed"
        assert "error" in result

    @pytest.mark.asyncio
    async def test_phase_3_guardrails_validation(self, orchestrator, sample_state):
        """Test Phase 3: Post-execution guardrails validation"""
        result = await orchestrator.execute(sample_state)

        assert result["status"] == "completed"
        assert "validation_result" in result
        assert "guardrails_passed" in result

    @pytest.mark.asyncio
    async def test_phase_3_detects_regression(self, orchestrator, sample_state):
        """Test Phase 3 detects performance regression"""
        # Mock regression result
        orchestrator.supervisor_agent.execute = AsyncMock(
            return_value={
                "success": True,
                "metrics": {
                    "error_rate_percent": 3.0,  # Violates guardrail (1.5% max)
                    "latency_p95_ms": 8000,     # Violates guardrail (6s max)
                    "success_rate_percent": 90  # Violates guardrail (94% min)
                }
            }
        )

        result = await orchestrator.execute(sample_state)

        # Should still complete but with violations
        assert result["status"] == "completed"
        assert result["validation_result"]["guardrails_safe"] is False

    @pytest.mark.asyncio
    async def test_full_execution_flow(self, orchestrator, sample_state):
        """Test complete three-phase execution flow"""
        # Create hypothesis
        await orchestrator.middleware.validate_hypothesis(
            hypothesis_id="h_flow_test",
            title="Full Flow Test",
            description="Test full execution",
            hypothesis_statement="If we execute, metrics stay good",
            success_criteria="Guardrails pass",
            sample_size=10
        )

        # Execute full flow
        result = await orchestrator.execute(
            sample_state,
            hypothesis_id="h_flow_test",
            task_name="flow_test_task"
        )

        # Verify all phases completed
        assert result["status"] == "completed"
        assert result["phase"] == "post-execution"
        assert "execution_id" in result
        assert "hypothesis_id" in result
        assert "validation_result" in result
        assert len(orchestrator.execution_history) == 1


class TestMetricsExtraction:
    """Test metrics extraction from state and results"""

    @pytest.mark.asyncio
    async def test_extract_metrics_from_state(self, orchestrator, sample_state):
        """Test extracting metrics from state"""
        metrics = orchestrator._extract_metrics_from_state(sample_state)

        assert isinstance(metrics, dict)
        assert "error_rate_percent" in metrics
        assert "latency_p95_ms" in metrics

    @pytest.mark.asyncio
    async def test_extract_metrics_from_result(self, orchestrator):
        """Test extracting metrics from result"""
        result = {
            "metrics": {
                "error_rate_percent": 0.5,
                "latency_p95_ms": 4000
            },
            "success_rate_percent": 99
        }

        metrics = orchestrator._extract_metrics_from_result(result)

        assert "error_rate_percent" in metrics
        assert "latency_p95_ms" in metrics
        assert "success_rate_percent" in metrics

    @pytest.mark.asyncio
    async def test_extract_metrics_from_empty_state(self, orchestrator):
        """Test extracting metrics handles empty state"""
        empty_state = AiCanAgentState(tasks=[])
        metrics = orchestrator._extract_metrics_from_state(empty_state)

        assert isinstance(metrics, dict)
        # Should gracefully handle empty state


class TestHypothesisTracking:
    """Test hypothesis registration and tracking"""

    @pytest.mark.asyncio
    async def test_hypothesis_state_transition_to_testing(self, orchestrator, sample_state):
        """Test hypothesis transitions to TESTING state during execution"""
        await orchestrator.middleware.validate_hypothesis(
            hypothesis_id="h_state_test",
            title="State Test",
            description="Test state transitions",
            hypothesis_statement="State transitions work",
            success_criteria="States are correct",
            sample_size=10
        )

        # Get initial state
        hypothesis = orchestrator.middleware.hypothesis_system.get_hypothesis("h_state_test")
        assert hypothesis.state == HypothesisState.DRAFT

        # Execute (should transition to TESTING)
        await orchestrator.execute(
            sample_state,
            hypothesis_id="h_state_test"
        )

        # Verify state changed
        hypothesis = orchestrator.middleware.hypothesis_system.get_hypothesis("h_state_test")
        assert hypothesis.state == HypothesisState.TESTING

    @pytest.mark.asyncio
    async def test_hypothesis_measurements_recorded(self, orchestrator, sample_state):
        """Test metrics are recorded on hypothesis"""
        await orchestrator.middleware.validate_hypothesis(
            hypothesis_id="h_measure_test",
            title="Measurement Test",
            description="Test measurement recording",
            hypothesis_statement="Metrics are recorded",
            success_criteria="Measurements exist",
            sample_size=10
        )

        await orchestrator.execute(
            sample_state,
            hypothesis_id="h_measure_test"
        )

        hypothesis = orchestrator.middleware.hypothesis_system.get_hypothesis("h_measure_test")
        assert len(hypothesis.measurements) > 0


class TestExecutionHistory:
    """Test execution history tracking"""

    @pytest.mark.asyncio
    async def test_execution_recorded_in_history(self, orchestrator, sample_state):
        """Test executions are recorded"""
        assert len(orchestrator.execution_history) == 0

        await orchestrator.execute(sample_state)

        assert len(orchestrator.execution_history) == 1

    @pytest.mark.asyncio
    async def test_multiple_executions_tracked(self, orchestrator, sample_state):
        """Test multiple executions tracked"""
        for i in range(3):
            await orchestrator.execute(sample_state)

        assert len(orchestrator.execution_history) == 3

    @pytest.mark.asyncio
    async def test_execution_record_contains_metadata(self, orchestrator, sample_state):
        """Test execution record has complete metadata"""
        result = await orchestrator.execute(
            sample_state,
            task_name="metadata_test"
        )

        # Check result contains expected fields
        assert "execution_id" in result
        assert "task_name" in result
        assert "status" in result
        assert "duration_ms" in result
        assert "validation_result" in result

        # Check it's in history
        assert result["execution_id"] == orchestrator.execution_history[0]["execution_id"]


class TestCanaryDeployment:
    """Test canary deployment through orchestrator"""

    @pytest.mark.asyncio
    async def test_canary_deploy_enabled(self, orchestrator):
        """Test canary deployment when framework enabled"""
        call_count = 0

        async def deploy_func():
            nonlocal call_count
            call_count += 1
            return {
                "pass_rate": 0.96,
                "error_rate": 0.01
            }

        result = await orchestrator.canary_deploy(
            change_id="change_test_001",
            deployment_function=deploy_func,
            phases=[5, 25, 100]
        )

        assert result["status"] == "completed"
        assert len(result["phases"]) == 3

    @pytest.mark.asyncio
    async def test_canary_deploy_disabled(self, mock_supervisor):
        """Test canary deployment skipped when framework disabled"""
        orchestrator = DevScienceOrchestrator(
            mock_supervisor,
            enable_framework=False
        )

        async def deploy_func():
            return {"result": "ok"}

        result = await orchestrator.canary_deploy(
            change_id="change_test_002",
            deployment_function=deploy_func
        )

        assert "result" in result


class TestSingletonPattern:
    """Test singleton factory function"""

    def test_get_dev_science_orchestrator_requires_agent(self):
        """Test get_dev_science_orchestrator requires supervisor agent"""
        # Note: Singleton pattern means we need to be careful with global state
        # Skip testing the global singleton in unit tests
        pass


class TestErrorHandling:
    """Test error handling in orchestrator"""

    @pytest.mark.asyncio
    async def test_handles_state_extraction_error(self, orchestrator, mock_supervisor):
        """Test gracefully handles metric extraction errors"""
        # Create invalid state that can't be processed
        invalid_state = None

        # Should handle gracefully
        try:
            orchestrator._extract_metrics_from_state(invalid_state)
        except Exception:
            pytest.fail("Should handle invalid state gracefully")

    @pytest.mark.asyncio
    async def test_handles_validation_error(self, orchestrator, mock_supervisor):
        """Test handles validation errors gracefully"""
        # Mock validation error in pre-execution phase (check_guardrails)
        orchestrator.middleware.check_guardrails = AsyncMock(
            side_effect=Exception("Validation error")
        )

        state = AiCanAgentState(tasks=[])
        result = await orchestrator.execute(state)

        # Error in pre-execution phase is caught and returned as unknown error
        assert result["status"] == "error"
        assert "error" in result


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
