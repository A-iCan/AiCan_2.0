"""
Comprehensive unit tests for Tu Agent core module.

This module provides extensive testing coverage for the TuAgent class,
including initialization, workflow execution, error handling, and performance validation.
Tests target >90% code coverage with real-world scenarios.
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, List
from unittest.mock import Mock, AsyncMock, patch, MagicMock

from aican.agents.tu_agent.core import TuAgent, create_tu_agent
from aican.agents.tu_agent.config import TuAgentError, ValidationError, WorkflowError
from aican.agents.tu_agent.workflow import WorkflowStatus, WorkflowExecution
from aican.state.models import AiCanAgentState, Artifact, ArtifactType


class TestTuAgentInitialization:
    """Test Tu Agent initialization and setup."""
    
    @pytest.mark.unit
    async def test_tu_agent_initialization_default(self):
        """Test Tu Agent initialization with default parameters."""
        with patch('aican.agents.tu_agent.core.AiCanOrchestrator') as mock_orchestrator:
            mock_orchestrator.return_value = Mock()
            
            agent = TuAgent()
            
            assert agent.agent_id == "tu_master_orchestrator"
            assert agent.orchestrator is not None
            assert agent.workflow_orchestrator is not None
            assert agent.credential_manager is not None
            assert agent.cache_manager is not None
            assert isinstance(agent.active_workflows, dict)
            assert isinstance(agent.metrics, dict)
    
    @pytest.mark.unit
    async def test_tu_agent_initialization_custom(self):
        """Test Tu Agent initialization with custom parameters."""
        custom_id = "custom_tu_agent"
        mock_llm = Mock()
        
        with patch('aican.agents.tu_agent.core.AiCanOrchestrator') as mock_orchestrator:
            mock_orchestrator.return_value = Mock()
            
            agent = TuAgent(agent_id=custom_id, llm_model=mock_llm)
            
            assert agent.agent_id == custom_id
            assert agent.orchestrator is not None
    
    @pytest.mark.unit
    async def test_create_tu_agent_factory(self):
        """Test Tu Agent creation via factory function."""
        with patch('aican.agents.tu_agent.core.TuAgent') as mock_tu_agent:
            mock_instance = Mock()
            mock_tu_agent.return_value = mock_instance
            
            agent = create_tu_agent("test_agent")
            
            mock_tu_agent.assert_called_once_with("test_agent", None)
            assert agent == mock_instance
    
    @pytest.mark.unit
    def test_metrics_initialization(self):
        """Test performance metrics initialization."""
        with patch('aican.agents.tu_agent.core.AiCanOrchestrator'):
            agent = TuAgent()
            
            expected_metrics = [
                "workflows_executed", "successful_workflows", "failed_workflows",
                "average_execution_time", "error_count", "cache_hit_rate",
                "notion_syncs", "n8n_triggers"
            ]
            
            for metric in expected_metrics:
                assert metric in agent.metrics
                assert isinstance(agent.metrics[metric], (int, float))
    
    @pytest.mark.unit
    def test_capabilities_definition(self):
        """Test capabilities definition and confidence scores."""
        with patch('aican.agents.tu_agent.core.AiCanOrchestrator'):
            agent = TuAgent()
            capabilities = agent._define_capabilities()
            
            # Check core capabilities exist
            assert "multi_agent_coordination" in capabilities
            assert "workflow_management" in capabilities
            assert "notion_api" in capabilities
            assert "security_compliance" in capabilities
            
            # Check confidence scores are reasonable (0.0 to 1.0)
            for capability, score in capabilities.items():
                assert 0.0 <= score <= 1.0
                assert isinstance(score, float)


class TestTuAgentWorkflowExecution:
    """Test Tu Agent workflow execution capabilities."""
    
    @pytest.fixture
    def mock_tu_agent(self):
        """Create mock Tu Agent for testing."""
        with patch('aican.agents.tu_agent.core.AiCanOrchestrator'):
            agent = TuAgent("test_agent")
            
            # Mock dependencies
            agent.workflow_orchestrator = Mock()
            agent.credential_manager = Mock()
            agent.cache_manager = Mock()
            
            return agent
    
    @pytest.mark.unit
    async def test_execute_workflow_success(self, mock_tu_agent):
        """Test successful workflow execution."""
        # Setup mock workflow execution
        mock_execution = Mock()
        mock_execution.workflow_id = "test_workflow"
        mock_execution.execution_id = "exec_123"
        mock_execution.status = WorkflowStatus.COMPLETED
        
        mock_tu_agent.workflow_orchestrator.execute_workflow = AsyncMock(
            return_value=mock_execution
        )
        
        # Execute workflow
        workflow_config = {
            "workflow_id": "test_workflow",
            "phases": ["init", "process", "complete"]
        }
        
        result = await mock_tu_agent.execute_workflow(workflow_config)
        
        # Verify execution
        mock_tu_agent.workflow_orchestrator.execute_workflow.assert_called_once()
        assert result is not None
        assert mock_tu_agent.metrics["workflows_executed"] > 0
    
    @pytest.mark.unit
    async def test_execute_workflow_failure(self, mock_tu_agent):
        """Test workflow execution with failure."""
        # Setup mock failure
        mock_tu_agent.workflow_orchestrator.execute_workflow = AsyncMock(
            side_effect=WorkflowError("Test workflow failure")
        )
        
        workflow_config = {"workflow_id": "failing_workflow"}
        
        with pytest.raises(WorkflowError):
            await mock_tu_agent.execute_workflow(workflow_config)
        
        assert mock_tu_agent.metrics["failed_workflows"] > 0
        assert mock_tu_agent.metrics["error_count"] > 0
    
    @pytest.mark.unit
    async def test_execute_workflow_timeout(self, mock_tu_agent):
        """Test workflow execution with timeout."""
        # Setup mock timeout
        mock_tu_agent.workflow_orchestrator.execute_workflow = AsyncMock(
            side_effect=asyncio.TimeoutError("Workflow timeout")
        )
        
        workflow_config = {"workflow_id": "timeout_workflow"}
        
        with pytest.raises(asyncio.TimeoutError):
            await mock_tu_agent.execute_workflow(workflow_config)
    
    @pytest.mark.unit
    async def test_parallel_workflow_execution(self, mock_tu_agent):
        """Test parallel execution of multiple workflows."""
        # Setup multiple mock executions
        mock_executions = []
        for i in range(3):
            mock_exec = Mock()
            mock_exec.workflow_id = f"workflow_{i}"
            mock_exec.execution_id = f"exec_{i}"
            mock_exec.status = WorkflowStatus.COMPLETED
            mock_executions.append(mock_exec)
        
        mock_tu_agent.workflow_orchestrator.execute_workflow = AsyncMock(
            side_effect=mock_executions
        )
        
        # Execute workflows in parallel
        workflows = [
            {"workflow_id": f"workflow_{i}"} for i in range(3)
        ]
        
        tasks = [
            mock_tu_agent.execute_workflow(config) 
            for config in workflows
        ]
        results = await asyncio.gather(*tasks)
        
        assert len(results) == 3
        assert mock_tu_agent.metrics["workflows_executed"] >= 3
    
    @pytest.mark.unit
    async def test_workflow_monitoring(self, mock_tu_agent):
        """Test workflow execution monitoring and tracking."""
        workflow_id = "monitored_workflow"
        execution_id = "exec_monitor_123"
        
        # Mock workflow execution with tracking
        mock_execution = Mock()
        mock_execution.workflow_id = workflow_id
        mock_execution.execution_id = execution_id
        mock_execution.status = WorkflowStatus.IN_PROGRESS
        
        mock_tu_agent.workflow_orchestrator.execute_workflow = AsyncMock(
            return_value=mock_execution
        )
        mock_tu_agent.workflow_orchestrator.get_execution_status = AsyncMock(
            return_value=WorkflowStatus.COMPLETED
        )
        
        # Execute and monitor
        config = {"workflow_id": workflow_id}
        result = await mock_tu_agent.execute_workflow(config)
        
        # Check tracking
        assert execution_id in mock_tu_agent.active_workflows.values()
        
        # Test status monitoring
        status = await mock_tu_agent.get_workflow_status(execution_id)
        assert status == WorkflowStatus.COMPLETED


class TestTuAgentErrorHandling:
    """Test Tu Agent error handling and recovery."""
    
    @pytest.fixture
    def mock_tu_agent(self):
        """Create mock Tu Agent for error testing."""
        with patch('aican.agents.tu_agent.core.AiCanOrchestrator'):
            agent = TuAgent("error_test_agent")
            agent.workflow_orchestrator = Mock()
            agent.credential_manager = Mock()
            agent.cache_manager = Mock()
            return agent
    
    @pytest.mark.unit
    async def test_validation_error_handling(self, mock_tu_agent):
        """Test handling of validation errors."""
        # Setup validation error
        mock_tu_agent.workflow_orchestrator.validate_workflow = Mock(
            side_effect=ValidationError("Invalid workflow configuration")
        )
        
        invalid_config = {"invalid": "config"}
        
        with pytest.raises(ValidationError) as exc_info:
            await mock_tu_agent.validate_workflow_config(invalid_config)
        
        assert "Invalid workflow configuration" in str(exc_info.value)
        assert mock_tu_agent.metrics["error_count"] > 0
    
    @pytest.mark.unit
    async def test_credential_error_recovery(self, mock_tu_agent):
        """Test credential error recovery mechanisms."""
        # Setup credential error
        mock_tu_agent.credential_manager.get_credentials = Mock(
            side_effect=Exception("Credential access failed")
        )
        
        with pytest.raises(TuAgentError):
            await mock_tu_agent.get_secure_credentials("notion")
    
    @pytest.mark.unit
    async def test_cache_error_fallback(self, mock_tu_agent):
        """Test cache error fallback behavior."""
        # Setup cache error
        mock_tu_agent.cache_manager.get = Mock(
            side_effect=Exception("Cache access failed")
        )
        mock_tu_agent.cache_manager.set = Mock(
            side_effect=Exception("Cache write failed")
        )
        
        # Should handle cache errors gracefully
        result = await mock_tu_agent.get_cached_data("test_key")
        assert result is None  # Fallback behavior
    
    @pytest.mark.unit
    async def test_retry_mechanism(self, mock_tu_agent):
        """Test retry mechanism for transient failures."""
        call_count = 0
        
        def mock_operation():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise Exception("Transient failure")
            return "success"
        
        mock_tu_agent.workflow_orchestrator.execute_step = Mock(
            side_effect=mock_operation
        )
        
        # Should retry and eventually succeed
        result = await mock_tu_agent.execute_with_retry(
            mock_tu_agent.workflow_orchestrator.execute_step,
            max_retries=3
        )
        
        assert result == "success"
        assert call_count == 3
    
    @pytest.mark.unit
    async def test_circuit_breaker_behavior(self, mock_tu_agent):
        """Test circuit breaker pattern for repeated failures."""
        # Simulate repeated failures
        failure_count = 0
        
        def failing_operation():
            nonlocal failure_count
            failure_count += 1
            raise Exception(f"Failure {failure_count}")
        
        mock_tu_agent.workflow_orchestrator.execute_workflow = AsyncMock(
            side_effect=failing_operation
        )
        
        # After multiple failures, circuit should open
        for i in range(5):
            with pytest.raises(Exception):
                await mock_tu_agent.execute_workflow({"workflow_id": f"fail_{i}"})
        
        # Check that circuit breaker logic would activate
        assert failure_count == 5
        assert mock_tu_agent.metrics["failed_workflows"] == 5


class TestTuAgentPerformance:
    """Test Tu Agent performance characteristics."""
    
    @pytest.fixture
    def mock_tu_agent(self):
        """Create mock Tu Agent for performance testing."""
        with patch('aican.agents.tu_agent.core.AiCanOrchestrator'):
            agent = TuAgent("perf_test_agent")
            agent.workflow_orchestrator = Mock()
            agent.credential_manager = Mock()
            agent.cache_manager = Mock()
            return agent
    
    @pytest.mark.performance
    async def test_workflow_execution_performance(self, mock_tu_agent, performance_meter):
        """Test workflow execution performance benchmarks."""
        # Mock fast workflow execution
        mock_tu_agent.workflow_orchestrator.execute_workflow = AsyncMock(
            return_value=Mock(status=WorkflowStatus.COMPLETED)
        )
        
        performance_meter.start()
        
        # Execute workflow
        config = {"workflow_id": "perf_test"}
        await mock_tu_agent.execute_workflow(config)
        
        duration = performance_meter.stop()
        
        # Performance assertions
        assert duration < 1.0  # Should complete in under 1 second
        
        # Test multiple executions for consistency
        for _ in range(10):
            performance_meter.start()
            await mock_tu_agent.execute_workflow(config)
            duration = performance_meter.stop()
            
            assert duration < 1.0
        
        stats = performance_meter.get_stats()
        assert stats["average"] < 1.0
        assert stats["max"] < 2.0
    
    @pytest.mark.performance
    async def test_concurrent_workflow_performance(self, mock_tu_agent):
        """Test performance under concurrent load."""
        # Mock concurrent executions
        mock_tu_agent.workflow_orchestrator.execute_workflow = AsyncMock(
            return_value=Mock(status=WorkflowStatus.COMPLETED)
        )
        
        start_time = datetime.now()
        
        # Execute 20 concurrent workflows
        tasks = []
        for i in range(20):
            config = {"workflow_id": f"concurrent_{i}"}
            task = mock_tu_agent.execute_workflow(config)
            tasks.append(task)
        
        results = await asyncio.gather(*tasks)
        
        end_time = datetime.now()
        total_duration = (end_time - start_time).total_seconds()
        
        # Performance assertions
        assert len(results) == 20
        assert total_duration < 5.0  # Should complete all in under 5 seconds
        assert mock_tu_agent.metrics["workflows_executed"] >= 20
    
    @pytest.mark.performance
    async def test_memory_efficiency(self, mock_tu_agent):
        """Test memory efficiency under load."""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Execute many workflows to test memory usage
        mock_tu_agent.workflow_orchestrator.execute_workflow = AsyncMock(
            return_value=Mock(status=WorkflowStatus.COMPLETED)
        )
        
        for i in range(100):
            config = {"workflow_id": f"memory_test_{i}"}
            await mock_tu_agent.execute_workflow(config)
        
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        # Memory should not increase significantly
        assert memory_increase < 50  # Less than 50MB increase
    
    @pytest.mark.performance
    async def test_cache_performance(self, mock_tu_agent):
        """Test cache performance characteristics."""
        # Setup cache with performance tracking
        cache_hits = 0
        cache_misses = 0
        
        def mock_cache_get(key):
            nonlocal cache_hits, cache_misses
            if key.startswith("cached_"):
                cache_hits += 1
                return {"cached": "data"}
            else:
                cache_misses += 1
                return None
        
        mock_tu_agent.cache_manager.get = Mock(side_effect=mock_cache_get)
        mock_tu_agent.cache_manager.set = Mock(return_value=True)
        
        # Test cache performance
        start_time = datetime.now()
        
        for i in range(100):
            key = f"cached_key_{i % 10}"  # 10 unique keys, repeated
            await mock_tu_agent.get_cached_data(key)
        
        end_time = datetime.now()
        cache_duration = (end_time - start_time).total_seconds()
        
        # Cache should be fast
        assert cache_duration < 1.0
        assert cache_hits > cache_misses  # Should have cache hits
        
        # Update metrics
        if cache_hits + cache_misses > 0:
            hit_rate = cache_hits / (cache_hits + cache_misses)
            mock_tu_agent.metrics["cache_hit_rate"] = hit_rate
            assert hit_rate > 0.5  # Should have >50% hit rate


class TestTuAgentIntegration:
    """Test Tu Agent integration with other components."""
    
    @pytest.fixture
    def mock_tu_agent(self):
        """Create mock Tu Agent for integration testing."""
        with patch('aican.agents.tu_agent.core.AiCanOrchestrator'):
            agent = TuAgent("integration_test_agent")
            
            # Setup mocks for all components
            agent.workflow_orchestrator = Mock()
            agent.credential_manager = Mock()
            agent.cache_manager = Mock()
            agent.notion_integration = Mock()
            
            return agent
    
    @pytest.mark.integration
    async def test_notion_workflow_integration(self, mock_tu_agent):
        """Test integration between workflow execution and Notion sync."""
        # Setup mocks
        mock_workflow = Mock()
        mock_workflow.workflow_id = "notion_sync_workflow"
        mock_workflow.status = WorkflowStatus.COMPLETED
        
        mock_tu_agent.workflow_orchestrator.execute_workflow = AsyncMock(
            return_value=mock_workflow
        )
        mock_tu_agent.notion_integration.sync_workflow_status = AsyncMock(
            return_value=True
        )
        
        # Execute workflow with Notion sync
        config = {
            "workflow_id": "notion_sync_workflow",
            "sync_to_notion": True
        }
        
        result = await mock_tu_agent.execute_workflow_with_notion_sync(config)
        
        # Verify integration
        mock_tu_agent.workflow_orchestrator.execute_workflow.assert_called_once()
        mock_tu_agent.notion_integration.sync_workflow_status.assert_called_once()
        assert result.status == WorkflowStatus.COMPLETED
    
    @pytest.mark.integration
    async def test_credential_workflow_integration(self, mock_tu_agent):
        """Test integration between credential management and workflow execution."""
        # Setup credential mocks
        mock_credentials = {
            "notion_token": "test_token",
            "api_key": "test_api_key"
        }
        mock_tu_agent.credential_manager.get_credentials = AsyncMock(
            return_value=mock_credentials
        )
        
        # Setup workflow requiring credentials
        mock_tu_agent.workflow_orchestrator.execute_workflow = AsyncMock()
        
        config = {
            "workflow_id": "credential_workflow",
            "requires_credentials": ["notion_token", "api_key"]
        }
        
        await mock_tu_agent.execute_secure_workflow(config)
        
        # Verify credential integration
        mock_tu_agent.credential_manager.get_credentials.assert_called()
        mock_tu_agent.workflow_orchestrator.execute_workflow.assert_called()
    
    @pytest.mark.integration
    async def test_cache_workflow_integration(self, mock_tu_agent):
        """Test integration between cache and workflow execution."""
        # Setup cache mocks
        cached_result = {
            "workflow_id": "cached_workflow",
            "status": "completed",
            "cached": True
        }
        
        mock_tu_agent.cache_manager.get = Mock(return_value=cached_result)
        mock_tu_agent.cache_manager.set = Mock(return_value=True)
        
        config = {"workflow_id": "cached_workflow"}
        
        # First execution should use cache
        result = await mock_tu_agent.execute_cached_workflow(config)
        
        assert result["cached"] is True
        mock_tu_agent.cache_manager.get.assert_called()
        
        # Workflow orchestrator should not be called for cached result
        mock_tu_agent.workflow_orchestrator.execute_workflow.assert_not_called()


class TestTuAgentEdgeCases:
    """Test Tu Agent edge cases and boundary conditions."""
    
    @pytest.fixture
    def mock_tu_agent(self):
        """Create mock Tu Agent for edge case testing."""
        with patch('aican.agents.tu_agent.core.AiCanOrchestrator'):
            agent = TuAgent("edge_case_agent")
            agent.workflow_orchestrator = Mock()
            agent.credential_manager = Mock()
            agent.cache_manager = Mock()
            return agent
    
    @pytest.mark.unit
    async def test_empty_workflow_config(self, mock_tu_agent):
        """Test handling of empty workflow configuration."""
        with pytest.raises(ValidationError):
            await mock_tu_agent.execute_workflow({})
    
    @pytest.mark.unit
    async def test_malformed_workflow_config(self, mock_tu_agent):
        """Test handling of malformed workflow configuration."""
        malformed_configs = [
            None,
            "not_a_dict",
            {"workflow_id": None},
            {"workflow_id": ""},
            {"workflow_id": 123},  # Wrong type
        ]
        
        for config in malformed_configs:
            with pytest.raises((ValidationError, TypeError)):
                await mock_tu_agent.execute_workflow(config)
    
    @pytest.mark.unit
    async def test_extremely_large_workflow(self, mock_tu_agent):
        """Test handling of extremely large workflow configurations."""
        # Create large workflow config
        large_config = {
            "workflow_id": "large_workflow",
            "phases": [f"phase_{i}" for i in range(1000)],  # 1000 phases
            "data": "x" * 10000  # Large data payload
        }
        
        mock_tu_agent.workflow_orchestrator.execute_workflow = AsyncMock(
            return_value=Mock(status=WorkflowStatus.COMPLETED)
        )
        
        # Should handle large configs gracefully
        result = await mock_tu_agent.execute_workflow(large_config)
        assert result is not None
    
    @pytest.mark.unit
    async def test_concurrent_workflow_limits(self, mock_tu_agent):
        """Test behavior at concurrent workflow limits."""
        # Mock workflow orchestrator to track concurrent executions
        executing_workflows = set()
        
        async def mock_execute(config):
            workflow_id = config["workflow_id"]
            executing_workflows.add(workflow_id)
            
            # Simulate execution time
            await asyncio.sleep(0.1)
            
            executing_workflows.remove(workflow_id)
            return Mock(status=WorkflowStatus.COMPLETED)
        
        mock_tu_agent.workflow_orchestrator.execute_workflow = mock_execute
        
        # Execute many concurrent workflows
        tasks = []
        for i in range(50):
            config = {"workflow_id": f"concurrent_{i}"}
            task = mock_tu_agent.execute_workflow(config)
            tasks.append(task)
        
        results = await asyncio.gather(*tasks)
        
        # All should complete successfully
        assert len(results) == 50
        assert len(executing_workflows) == 0  # All should be finished
    
    @pytest.mark.unit
    async def test_unicode_workflow_handling(self, mock_tu_agent):
        """Test handling of Unicode characters in workflow data."""
        unicode_config = {
            "workflow_id": "unicode_workflow_测试",
            "description": "Workflow with émojis 🚀 and spéciäl characters",
            "data": {
                "message": "Hello 世界! 🌍",
                "path": "/tëst/ρᾱτh",
                "content": "Multi-line\nwith\ttabs and ñoñ-ASCII: αβγδε"
            }
        }
        
        mock_tu_agent.workflow_orchestrator.execute_workflow = AsyncMock(
            return_value=Mock(status=WorkflowStatus.COMPLETED)
        )
        
        # Should handle Unicode gracefully
        result = await mock_tu_agent.execute_workflow(unicode_config)
        assert result is not None
    
    @pytest.mark.unit
    async def test_resource_cleanup_on_failure(self, mock_tu_agent):
        """Test proper resource cleanup when workflow fails."""
        # Track resource allocation
        allocated_resources = []
        
        def mock_allocate_resource():
            resource_id = f"resource_{len(allocated_resources)}"
            allocated_resources.append(resource_id)
            return resource_id
        
        def mock_cleanup_resource(resource_id):
            if resource_id in allocated_resources:
                allocated_resources.remove(resource_id)
        
        mock_tu_agent.allocate_resource = Mock(side_effect=mock_allocate_resource)
        mock_tu_agent.cleanup_resource = Mock(side_effect=mock_cleanup_resource)
        
        # Mock workflow that fails after allocating resources
        mock_tu_agent.workflow_orchestrator.execute_workflow = AsyncMock(
            side_effect=WorkflowError("Intentional failure")
        )
        
        config = {"workflow_id": "cleanup_test"}
        
        with pytest.raises(WorkflowError):
            await mock_tu_agent.execute_workflow_with_resources(config)
        
        # Resources should be cleaned up even after failure
        assert len(allocated_resources) == 0