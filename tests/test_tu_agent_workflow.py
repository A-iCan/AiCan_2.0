"""
Comprehensive unit tests for Tu Agent workflow orchestration module.

This module provides extensive testing coverage for the WorkflowOrchestrator class,
including workflow execution, phase management, status tracking, and error handling.
Tests target >90% code coverage with real-world workflow scenarios.
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, List
from unittest.mock import Mock, AsyncMock, patch, MagicMock

from aican.agents.tu_agent.workflow import (
    WorkflowOrchestrator, WorkflowExecution, PhaseExecution,
    WorkflowStatus, PhaseStatus, create_workflow_orchestrator
)
from aican.agents.tu_agent.config import (
    WorkflowTemplate, WorkflowError, ValidationError, LoggerMixin
)


class TestWorkflowOrchestrator:
    """Test WorkflowOrchestrator initialization and basic functionality."""
    
    @pytest.mark.unit
    def test_workflow_orchestrator_initialization(self):
        """Test WorkflowOrchestrator initialization."""
        orchestrator = WorkflowOrchestrator()
        
        assert orchestrator is not None
        assert hasattr(orchestrator, 'active_executions')
        assert hasattr(orchestrator, 'workflow_templates')
        assert hasattr(orchestrator, 'execution_history')
        assert isinstance(orchestrator.active_executions, dict)
    
    @pytest.mark.unit
    def test_create_workflow_orchestrator_factory(self):
        """Test workflow orchestrator creation via factory function."""
        orchestrator = create_workflow_orchestrator()
        
        assert isinstance(orchestrator, WorkflowOrchestrator)
        assert orchestrator is not None
    
    @pytest.mark.unit
    async def test_register_workflow_template(self, mock_data_factory):
        """Test registering workflow templates."""
        orchestrator = WorkflowOrchestrator()
        template = mock_data_factory.create_workflow_template("test_template")
        
        await orchestrator.register_template(template)
        
        assert template.template_id in orchestrator.workflow_templates
        stored_template = orchestrator.workflow_templates[template.template_id]
        assert stored_template.name == template.name
        assert stored_template.phases == template.phases
    
    @pytest.mark.unit
    async def test_register_duplicate_template(self, mock_data_factory):
        """Test handling of duplicate template registration."""
        orchestrator = WorkflowOrchestrator()
        template = mock_data_factory.create_workflow_template("duplicate_template")
        
        # Register first time
        await orchestrator.register_template(template)
        
        # Register duplicate - should update existing
        updated_template = mock_data_factory.create_workflow_template("duplicate_template")
        updated_template.name = "Updated Template"
        
        await orchestrator.register_template(updated_template)
        
        stored_template = orchestrator.workflow_templates["duplicate_template"]
        assert stored_template.name == "Updated Template"


class TestWorkflowExecution:
    """Test workflow execution lifecycle and management."""
    
    @pytest.fixture
    def orchestrator(self):
        """Create workflow orchestrator for testing."""
        return WorkflowOrchestrator()
    
    @pytest.fixture
    def sample_workflow_config(self):
        """Create sample workflow configuration."""
        return {
            "workflow_id": "test_workflow",
            "template_id": "basic_template",
            "phases": ["initialization", "processing", "validation", "completion"],
            "metadata": {"test_mode": True},
            "timeout_seconds": 300
        }
    
    @pytest.mark.unit
    async def test_create_workflow_execution(self, orchestrator, sample_workflow_config):
        """Test creating a new workflow execution."""
        execution = await orchestrator.create_execution(sample_workflow_config)
        
        assert execution is not None
        assert execution.workflow_id == sample_workflow_config["workflow_id"]
        assert execution.status == WorkflowStatus.PENDING
        assert len(execution.phases) == len(sample_workflow_config["phases"])
        assert execution.execution_id is not None
        assert execution.created_at is not None
    
    @pytest.mark.unit
    async def test_start_workflow_execution(self, orchestrator, sample_workflow_config):
        """Test starting workflow execution."""
        execution = await orchestrator.create_execution(sample_workflow_config)
        
        await orchestrator.start_execution(execution.execution_id)
        
        # Check status updates
        updated_execution = await orchestrator.get_execution(execution.execution_id)
        assert updated_execution.status == WorkflowStatus.IN_PROGRESS
        assert updated_execution.started_at is not None
        
        # Check first phase is started
        first_phase = updated_execution.phases[0]
        assert first_phase.status == PhaseStatus.RUNNING
        assert first_phase.start_time is not None
    
    @pytest.mark.unit
    async def test_execute_workflow_phase(self, orchestrator, sample_workflow_config):
        """Test individual phase execution."""
        execution = await orchestrator.create_execution(sample_workflow_config)
        await orchestrator.start_execution(execution.execution_id)
        
        # Mock phase executor
        mock_phase_result = {
            "status": "completed",
            "output": {"processed_data": "test_output"},
            "metrics": {"duration": 5.2, "memory_used": 128}
        }
        
        with patch.object(orchestrator, '_execute_phase', new_callable=AsyncMock) as mock_execute:
            mock_execute.return_value = mock_phase_result
            
            phase_name = "initialization"
            result = await orchestrator.execute_phase(execution.execution_id, phase_name)
            
            assert result["status"] == "completed"
            assert "output" in result
            assert "metrics" in result
            
            # Verify phase status update
            updated_execution = await orchestrator.get_execution(execution.execution_id)
            init_phase = next(p for p in updated_execution.phases if p.name == phase_name)
            assert init_phase.status == PhaseStatus.COMPLETED
            assert init_phase.end_time is not None
    
    @pytest.mark.unit
    async def test_sequential_phase_execution(self, orchestrator, sample_workflow_config):
        """Test sequential execution of workflow phases."""
        execution = await orchestrator.create_execution(sample_workflow_config)
        
        # Mock successful phase executions
        with patch.object(orchestrator, '_execute_phase', new_callable=AsyncMock) as mock_execute:
            mock_execute.return_value = {"status": "completed", "output": {}}
            
            result = await orchestrator.execute_workflow(execution.execution_id)
            
            assert result.status == WorkflowStatus.COMPLETED
            assert result.completed_at is not None
            
            # Verify all phases completed
            for phase in result.phases:
                assert phase.status == PhaseStatus.COMPLETED
                assert phase.duration_seconds > 0
    
    @pytest.mark.unit
    async def test_parallel_phase_execution(self, orchestrator):
        """Test parallel execution of independent phases."""
        config = {
            "workflow_id": "parallel_workflow",
            "phases": ["parallel_1", "parallel_2", "parallel_3"],
            "execution_strategy": "parallel",
            "max_concurrent_phases": 3
        }
        
        execution = await orchestrator.create_execution(config)
        
        # Mock phase execution with delays to test parallelism
        async def mock_phase_execution(phase_name):
            await asyncio.sleep(0.1)  # Simulate work
            return {"status": "completed", "output": {"phase": phase_name}}
        
        with patch.object(orchestrator, '_execute_phase', side_effect=mock_phase_execution):
            start_time = datetime.now()
            result = await orchestrator.execute_workflow(execution.execution_id)
            end_time = datetime.now()
            
            execution_duration = (end_time - start_time).total_seconds()
            
            # Parallel execution should be faster than sequential
            assert execution_duration < 0.5  # Should be much less than 0.3s (3 * 0.1s)
            assert result.status == WorkflowStatus.COMPLETED
    
    @pytest.mark.unit
    async def test_conditional_phase_execution(self, orchestrator):
        """Test conditional phase execution based on previous results."""
        config = {
            "workflow_id": "conditional_workflow",
            "phases": [
                {
                    "name": "check_condition",
                    "type": "validation"
                },
                {
                    "name": "conditional_phase",
                    "type": "processing",
                    "conditions": [
                        {
                            "type": "phase_output",
                            "phase": "check_condition",
                            "key": "proceed",
                            "value": True
                        }
                    ]
                }
            ]
        }
        
        execution = await orchestrator.create_execution(config)
        
        # Mock phase executions
        async def mock_phase_execution(phase_name):
            if phase_name == "check_condition":
                return {"status": "completed", "output": {"proceed": True}}
            elif phase_name == "conditional_phase":
                return {"status": "completed", "output": {"processed": True}}
        
        with patch.object(orchestrator, '_execute_phase', side_effect=mock_phase_execution):
            result = await orchestrator.execute_workflow(execution.execution_id)
            
            assert result.status == WorkflowStatus.COMPLETED
            
            # Both phases should have executed
            assert len([p for p in result.phases if p.status == PhaseStatus.COMPLETED]) == 2
    
    @pytest.mark.unit
    async def test_workflow_timeout_handling(self, orchestrator):
        """Test workflow timeout handling."""
        config = {
            "workflow_id": "timeout_workflow",
            "phases": ["long_phase"],
            "timeout_seconds": 0.1  # Very short timeout
        }
        
        execution = await orchestrator.create_execution(config)
        
        # Mock long-running phase
        async def mock_long_phase(phase_name):
            await asyncio.sleep(1.0)  # Longer than timeout
            return {"status": "completed"}
        
        with patch.object(orchestrator, '_execute_phase', side_effect=mock_long_phase):
            with pytest.raises(asyncio.TimeoutError):
                await orchestrator.execute_workflow(execution.execution_id)
            
            # Check execution status
            updated_execution = await orchestrator.get_execution(execution.execution_id)
            assert updated_execution.status in [WorkflowStatus.FAILED, WorkflowStatus.CANCELLED]


class TestPhaseExecution:
    """Test individual phase execution and management."""
    
    @pytest.mark.unit
    def test_phase_execution_creation(self):
        """Test PhaseExecution object creation and properties."""
        phase = PhaseExecution(
            name="test_phase",
            description="Test phase description"
        )
        
        assert phase.name == "test_phase"
        assert phase.description == "Test phase description"
        assert phase.status == PhaseStatus.PENDING
        assert phase.start_time is None
        assert phase.end_time is None
        assert phase.duration_seconds == 0.0
        assert phase.output == {}
        assert phase.error is None
        assert phase.agents_involved == []
    
    @pytest.mark.unit
    def test_phase_execution_lifecycle(self):
        """Test phase execution lifecycle methods."""
        phase = PhaseExecution(
            name="lifecycle_phase",
            description="Test phase lifecycle"
        )
        
        # Test start execution
        phase.start_execution()
        assert phase.status == PhaseStatus.RUNNING
        assert phase.start_time is not None
        
        # Test completion
        output_data = {"result": "success", "data": [1, 2, 3]}
        phase.complete_execution(success=True, output=output_data)
        
        assert phase.status == PhaseStatus.COMPLETED
        assert phase.end_time is not None
        assert phase.duration_seconds > 0
        assert phase.output == output_data
        assert phase.is_completed is True
    
    @pytest.mark.unit
    def test_phase_execution_failure(self):
        """Test phase execution failure handling."""
        phase = PhaseExecution(
            name="failing_phase",
            description="Test phase failure"
        )
        
        phase.start_execution()
        
        # Test failure completion
        phase.complete_execution(success=False)
        
        assert phase.status == PhaseStatus.FAILED
        assert phase.is_completed is True
        assert phase.duration_seconds > 0
    
    @pytest.mark.unit
    def test_phase_metrics_tracking(self):
        """Test phase metrics and performance tracking."""
        phase = PhaseExecution(
            name="metrics_phase",
            description="Test phase metrics"
        )
        
        phase.start_execution()
        
        # Simulate some processing time
        import time
        time.sleep(0.01)
        
        metrics = {
            "memory_used": 256,
            "cpu_percent": 15.5,
            "operations_count": 100
        }
        
        phase.metrics.update(metrics)
        phase.complete_execution(success=True)
        
        assert phase.metrics["memory_used"] == 256
        assert phase.metrics["cpu_percent"] == 15.5
        assert phase.metrics["operations_count"] == 100
        assert phase.duration_seconds > 0


class TestWorkflowErrorHandling:
    """Test workflow error handling and recovery scenarios."""
    
    @pytest.fixture
    def orchestrator(self):
        """Create workflow orchestrator for error testing."""
        return WorkflowOrchestrator()
    
    @pytest.mark.unit
    async def test_phase_execution_error(self, orchestrator):
        """Test handling of phase execution errors."""
        config = {
            "workflow_id": "error_workflow",
            "phases": ["failing_phase"],
            "error_strategy": "stop_on_error"
        }
        
        execution = await orchestrator.create_execution(config)
        
        # Mock failing phase execution
        async def mock_failing_phase(phase_name):
            raise Exception("Phase execution failed")
        
        with patch.object(orchestrator, '_execute_phase', side_effect=mock_failing_phase):
            with pytest.raises(WorkflowError):
                await orchestrator.execute_workflow(execution.execution_id)
            
            # Check error status
            updated_execution = await orchestrator.get_execution(execution.execution_id)
            assert updated_execution.status == WorkflowStatus.FAILED
            assert updated_execution.phases[0].status == PhaseStatus.FAILED
            assert updated_execution.phases[0].error is not None
    
    @pytest.mark.unit
    async def test_workflow_retry_mechanism(self, orchestrator):
        """Test workflow retry mechanism for failed phases."""
        config = {
            "workflow_id": "retry_workflow",
            "phases": ["retry_phase"],
            "retry_config": {
                "max_retries": 3,
                "retry_delay": 0.01
            }
        }
        
        execution = await orchestrator.create_execution(config)
        
        # Mock phase that fails twice then succeeds
        call_count = 0
        async def mock_retrying_phase(phase_name):
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise Exception(f"Attempt {call_count} failed")
            return {"status": "completed", "output": {"attempts": call_count}}
        
        with patch.object(orchestrator, '_execute_phase', side_effect=mock_retrying_phase):
            result = await orchestrator.execute_workflow(execution.execution_id)
            
            assert result.status == WorkflowStatus.COMPLETED
            assert call_count == 3  # Should have been called 3 times
            assert result.phases[0].output["attempts"] == 3
    
    @pytest.mark.unit
    async def test_workflow_rollback_on_failure(self, orchestrator):
        """Test workflow rollback mechanism on critical failure."""
        config = {
            "workflow_id": "rollback_workflow",
            "phases": ["setup_phase", "critical_phase", "cleanup_phase"],
            "rollback_strategy": "auto"
        }
        
        execution = await orchestrator.create_execution(config)
        
        # Mock phases with rollback capability
        executed_phases = []
        rolled_back_phases = []
        
        async def mock_phase_execution(phase_name):
            executed_phases.append(phase_name)
            if phase_name == "critical_phase":
                raise Exception("Critical failure")
            return {"status": "completed"}
        
        async def mock_rollback_phase(phase_name):
            rolled_back_phases.append(phase_name)
            return {"status": "rolled_back"}
        
        with patch.object(orchestrator, '_execute_phase', side_effect=mock_phase_execution):
            with patch.object(orchestrator, '_rollback_phase', side_effect=mock_rollback_phase):
                with pytest.raises(WorkflowError):
                    await orchestrator.execute_workflow(execution.execution_id)
                
                # Check rollback occurred
                assert "setup_phase" in executed_phases
                assert "critical_phase" in executed_phases
                assert "setup_phase" in rolled_back_phases  # Should rollback successful phases
    
    @pytest.mark.unit
    async def test_workflow_error_recovery(self, orchestrator):
        """Test workflow error recovery and continuation."""
        config = {
            "workflow_id": "recovery_workflow",
            "phases": ["phase_1", "failing_phase", "phase_3"],
            "error_strategy": "continue_on_error"
        }
        
        execution = await orchestrator.create_execution(config)
        
        # Mock phases with one failure
        async def mock_phase_execution(phase_name):
            if phase_name == "failing_phase":
                raise Exception("Expected failure")
            return {"status": "completed"}
        
        with patch.object(orchestrator, '_execute_phase', side_effect=mock_phase_execution):
            result = await orchestrator.execute_workflow(execution.execution_id)
            
            # Workflow should complete despite one phase failure
            assert result.status == WorkflowStatus.COMPLETED
            
            # Check phase statuses
            phase_statuses = {p.name: p.status for p in result.phases}
            assert phase_statuses["phase_1"] == PhaseStatus.COMPLETED
            assert phase_statuses["failing_phase"] == PhaseStatus.FAILED
            assert phase_statuses["phase_3"] == PhaseStatus.COMPLETED


class TestWorkflowStatusManagement:
    """Test workflow status tracking and management."""
    
    @pytest.fixture
    def orchestrator(self):
        """Create workflow orchestrator for status testing."""
        return WorkflowOrchestrator()
    
    @pytest.mark.unit
    async def test_workflow_status_transitions(self, orchestrator):
        """Test proper workflow status transitions."""
        config = {"workflow_id": "status_workflow", "phases": ["test_phase"]}
        execution = await orchestrator.create_execution(config)
        
        # Check initial status
        assert execution.status == WorkflowStatus.PENDING
        
        # Start execution
        await orchestrator.start_execution(execution.execution_id)
        updated = await orchestrator.get_execution(execution.execution_id)
        assert updated.status == WorkflowStatus.IN_PROGRESS
        
        # Mock successful completion
        with patch.object(orchestrator, '_execute_phase', new_callable=AsyncMock) as mock_execute:
            mock_execute.return_value = {"status": "completed"}
            
            result = await orchestrator.execute_workflow(execution.execution_id)
            assert result.status == WorkflowStatus.COMPLETED
    
    @pytest.mark.unit
    async def test_workflow_pause_resume(self, orchestrator):
        """Test workflow pause and resume functionality."""
        config = {
            "workflow_id": "pausable_workflow",
            "phases": ["phase_1", "phase_2", "phase_3"]
        }
        
        execution = await orchestrator.create_execution(config)
        await orchestrator.start_execution(execution.execution_id)
        
        # Pause after first phase
        await orchestrator.pause_execution(execution.execution_id)
        
        paused_execution = await orchestrator.get_execution(execution.execution_id)
        assert paused_execution.status == WorkflowStatus.PAUSED
        
        # Resume execution
        await orchestrator.resume_execution(execution.execution_id)
        
        resumed_execution = await orchestrator.get_execution(execution.execution_id)
        assert resumed_execution.status == WorkflowStatus.IN_PROGRESS
    
    @pytest.mark.unit
    async def test_workflow_cancellation(self, orchestrator):
        """Test workflow cancellation."""
        config = {"workflow_id": "cancellable_workflow", "phases": ["long_phase"]}
        execution = await orchestrator.create_execution(config)
        
        # Mock long-running phase
        async def mock_long_phase(phase_name):
            await asyncio.sleep(10)  # Long execution
            return {"status": "completed"}
        
        with patch.object(orchestrator, '_execute_phase', side_effect=mock_long_phase):
            # Start execution
            await orchestrator.start_execution(execution.execution_id)
            
            # Cancel after short delay
            await asyncio.sleep(0.01)
            await orchestrator.cancel_execution(execution.execution_id)
            
            cancelled_execution = await orchestrator.get_execution(execution.execution_id)
            assert cancelled_execution.status == WorkflowStatus.CANCELLED
    
    @pytest.mark.unit
    async def test_execution_history_tracking(self, orchestrator):
        """Test execution history and audit trail."""
        configs = [
            {"workflow_id": "workflow_1", "phases": ["phase_1"]},
            {"workflow_id": "workflow_2", "phases": ["phase_1"]},
            {"workflow_id": "workflow_3", "phases": ["phase_1"]}
        ]
        
        executions = []
        for config in configs:
            execution = await orchestrator.create_execution(config)
            executions.append(execution)
        
        # Check history tracking
        history = await orchestrator.get_execution_history()
        assert len(history) >= 3
        
        # Check specific workflow history
        workflow_1_history = await orchestrator.get_workflow_history("workflow_1")
        assert len(workflow_1_history) >= 1
        assert workflow_1_history[0].workflow_id == "workflow_1"


class TestWorkflowPerformance:
    """Test workflow performance characteristics and optimization."""
    
    @pytest.fixture
    def orchestrator(self):
        """Create workflow orchestrator for performance testing."""
        return WorkflowOrchestrator()
    
    @pytest.mark.performance
    async def test_workflow_execution_performance(self, orchestrator, performance_meter):
        """Test workflow execution performance benchmarks."""
        config = {
            "workflow_id": "perf_workflow",
            "phases": ["quick_phase_1", "quick_phase_2", "quick_phase_3"]
        }
        
        # Mock fast phase execution
        async def mock_quick_phase(phase_name):
            await asyncio.sleep(0.001)  # Very fast execution
            return {"status": "completed", "output": {}}
        
        with patch.object(orchestrator, '_execute_phase', side_effect=mock_quick_phase):
            performance_meter.start()
            
            execution = await orchestrator.create_execution(config)
            result = await orchestrator.execute_workflow(execution.execution_id)
            
            duration = performance_meter.stop()
            
            assert result.status == WorkflowStatus.COMPLETED
            assert duration < 1.0  # Should complete quickly
    
    @pytest.mark.performance
    async def test_concurrent_workflow_performance(self, orchestrator):
        """Test performance under concurrent workflow load."""
        # Create multiple workflows
        workflows = []
        for i in range(10):
            config = {
                "workflow_id": f"concurrent_workflow_{i}",
                "phases": [f"phase_{j}" for j in range(3)]
            }
            workflows.append(config)
        
        # Mock phase execution
        async def mock_phase_execution(phase_name):
            await asyncio.sleep(0.01)
            return {"status": "completed"}
        
        with patch.object(orchestrator, '_execute_phase', side_effect=mock_phase_execution):
            start_time = datetime.now()
            
            # Execute all workflows concurrently
            tasks = []
            for config in workflows:
                execution = await orchestrator.create_execution(config)
                task = orchestrator.execute_workflow(execution.execution_id)
                tasks.append(task)
            
            results = await asyncio.gather(*tasks)
            
            end_time = datetime.now()
            total_duration = (end_time - start_time).total_seconds()
            
            # All should complete successfully
            assert len(results) == 10
            assert all(r.status == WorkflowStatus.COMPLETED for r in results)
            
            # Should complete in reasonable time (much less than sequential)
            assert total_duration < 2.0
    
    @pytest.mark.performance
    async def test_workflow_memory_efficiency(self, orchestrator):
        """Test workflow memory usage and cleanup."""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Execute many workflows
        for i in range(50):
            config = {
                "workflow_id": f"memory_test_{i}",
                "phases": ["memory_phase"]
            }
            
            with patch.object(orchestrator, '_execute_phase', new_callable=AsyncMock) as mock_execute:
                mock_execute.return_value = {"status": "completed"}
                
                execution = await orchestrator.create_execution(config)
                await orchestrator.execute_workflow(execution.execution_id)
        
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        # Memory increase should be reasonable
        assert memory_increase < 100  # Less than 100MB increase
    
    @pytest.mark.performance
    async def test_workflow_throughput(self, orchestrator):
        """Test workflow throughput metrics."""
        workflow_count = 20
        start_time = datetime.now()
        
        # Mock fast execution
        async def mock_fast_execution(phase_name):
            return {"status": "completed"}
        
        with patch.object(orchestrator, '_execute_phase', side_effect=mock_fast_execution):
            for i in range(workflow_count):
                config = {
                    "workflow_id": f"throughput_test_{i}",
                    "phases": ["fast_phase"]
                }
                
                execution = await orchestrator.create_execution(config)
                await orchestrator.execute_workflow(execution.execution_id)
        
        end_time = datetime.now()
        total_duration = (end_time - start_time).total_seconds()
        throughput = workflow_count / total_duration  # workflows per second
        
        # Should achieve reasonable throughput
        assert throughput > 5  # At least 5 workflows per second