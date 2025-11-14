"""
Unit Tests for AiCan Core Orchestrator Components

Comprehensive unit tests covering all orchestration strategies, workflow execution,
task management, and error handling scenarios.
"""

import pytest
import asyncio
import time
from datetime import datetime, timedelta
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from typing import Dict, Any, List

from aican.orchestrator.core import (
    AiCanOrchestrator, WorkflowExecutor, TaskManager,
    BaseOrchestrator, BaseAgent, OrchestrationStrategy,
    SequentialStrategy, ParallelStrategy, ConditionalStrategy,
    PipelineStrategy, AdaptiveStrategy, create_orchestrator
)
from tests.conftest import (
    assert_workflow_result, assert_performance_metrics,
    PerformanceMetrics, wait_for_workflow_completion
)


class TestBaseOrchestrator:
    """Test base orchestrator functionality"""
    
    class ConcreteOrchestrator(BaseOrchestrator):
        """Concrete implementation for testing"""
        
        async def initialize(self):
            self.is_initialized = True
            self.start_time = datetime.now()
        
        async def execute(self, config: Dict[str, Any]) -> Dict[str, Any]:
            return {"status": "completed", "config": config}
        
        async def shutdown(self):
            self.is_initialized = False
    
    @pytest.fixture
    def base_orchestrator(self):
        return self.ConcreteOrchestrator()
    
    @pytest.mark.asyncio
    async def test_orchestrator_initialization(self, base_orchestrator):
        """Test orchestrator initialization"""
        assert not base_orchestrator.is_initialized
        assert base_orchestrator.start_time is None
        
        await base_orchestrator.initialize()
        
        assert base_orchestrator.is_initialized
        assert base_orchestrator.start_time is not None
        assert isinstance(base_orchestrator.start_time, datetime)
    
    @pytest.mark.asyncio
    async def test_orchestrator_execution(self, base_orchestrator):
        """Test orchestrator execution"""
        await base_orchestrator.initialize()
        
        config = {"test": "data", "type": "test_workflow"}
        result = await base_orchestrator.execute(config)
        
        assert result["status"] == "completed"
        assert result["config"] == config
    
    @pytest.mark.asyncio
    async def test_orchestrator_status(self, base_orchestrator):
        """Test orchestrator status reporting"""
        # Before initialization
        status = await base_orchestrator.get_status()
        assert not status["initialized"]
        assert status["start_time"] is None
        assert status["uptime_seconds"] == 0
        
        # After initialization
        await base_orchestrator.initialize()
        await asyncio.sleep(0.1)  # Small delay for uptime
        
        status = await base_orchestrator.get_status()
        assert status["initialized"]
        assert status["start_time"] is not None
        assert status["uptime_seconds"] > 0
    
    @pytest.mark.asyncio
    async def test_orchestrator_shutdown(self, base_orchestrator):
        """Test orchestrator shutdown"""
        await base_orchestrator.initialize()
        assert base_orchestrator.is_initialized
        
        await base_orchestrator.shutdown()
        assert not base_orchestrator.is_initialized


class TestBaseAgent:
    """Test base agent functionality"""
    
    class ConcreteAgent(BaseAgent):
        """Concrete implementation for testing"""
        
        async def initialize(self):
            self.is_active = True
        
        async def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
            return {
                "status": "completed",
                "task_id": task.get("id"),
                "result": f"Processed task: {task.get('description', 'Unknown')}"
            }
        
        async def get_capabilities(self) -> List[str]:
            return ["test_capability_1", "test_capability_2"]
    
    @pytest.fixture
    def base_agent(self):
        return self.ConcreteAgent("test_agent_001")
    
    @pytest.mark.asyncio
    async def test_agent_initialization(self, base_agent):
        """Test agent initialization"""
        assert not base_agent.is_active
        assert base_agent.agent_id == "test_agent_001"
        assert base_agent.creation_time is not None
        
        await base_agent.initialize()
        assert base_agent.is_active
    
    @pytest.mark.asyncio
    async def test_agent_task_processing(self, base_agent):
        """Test agent task processing"""
        await base_agent.initialize()
        
        task = {
            "id": "task_001",
            "description": "Test task processing",
            "priority": "normal"
        }
        
        result = await base_agent.process_task(task)
        
        assert result["status"] == "completed"
        assert result["task_id"] == "task_001"
        assert "Processed task: Test task processing" in result["result"]
    
    @pytest.mark.asyncio
    async def test_agent_capabilities(self, base_agent):
        """Test agent capabilities reporting"""
        capabilities = await base_agent.get_capabilities()
        
        assert isinstance(capabilities, list)
        assert len(capabilities) == 2
        assert "test_capability_1" in capabilities
        assert "test_capability_2" in capabilities
    
    @pytest.mark.asyncio
    async def test_agent_status(self, base_agent):
        """Test agent status reporting"""
        status = await base_agent.get_status()
        
        assert status["agent_id"] == "test_agent_001"
        assert not status["active"]  # Not initialized yet
        assert status["creation_time"] is not None
        assert status["uptime_seconds"] >= 0
        
        await base_agent.initialize()
        status = await base_agent.get_status()
        assert status["active"]


class TestTaskManager:
    """Test task management functionality"""
    
    @pytest.fixture
    def task_manager(self):
        return TaskManager()
    
    def test_task_creation(self, task_manager):
        """Test task creation"""
        task_data = {
            "description": "Test task",
            "priority": "high",
            "type": "analysis"
        }
        
        task_id = task_manager.create_task("task_001", task_data)
        
        assert task_id == "task_001"
        assert "task_001" in task_manager.tasks
        
        task = task_manager.tasks["task_001"]
        assert task["id"] == "task_001"
        assert task["data"] == task_data
        assert task["status"] == "created"
        assert task["created_at"] is not None
    
    def test_task_retrieval(self, task_manager):
        """Test task retrieval"""
        task_data = {"description": "Test task"}
        task_manager.create_task("task_002", task_data)
        
        # Retrieve existing task
        task = task_manager.get_task("task_002")
        assert task is not None
        assert task["id"] == "task_002"
        
        # Retrieve non-existent task
        task = task_manager.get_task("non_existent")
        assert task is None
    
    def test_task_status_update(self, task_manager):
        """Test task status updates"""
        task_data = {"description": "Test task"}
        task_manager.create_task("task_003", task_data)
        
        # Update status
        task_manager.update_task_status("task_003", "in_progress")
        
        task = task_manager.get_task("task_003")
        assert task["status"] == "in_progress"
        assert "updated_at" in task
        
        # Update status again
        task_manager.update_task_status("task_003", "completed")
        task = task_manager.get_task("task_003")
        assert task["status"] == "completed"
        
        # Update non-existent task (should not crash)
        task_manager.update_task_status("non_existent", "failed")


class TestWorkflowExecutor:
    """Test workflow execution functionality"""
    
    @pytest.fixture
    def workflow_executor(self):
        return WorkflowExecutor()
    
    @pytest.mark.asyncio
    async def test_simple_step_execution(self, workflow_executor):
        """Test simple step execution"""
        step_config = {
            "id": "test_step",
            "type": "data_processing",
            "timeout": 10
        }
        
        result = await workflow_executor.execute_step(step_config)
        
        assert result["status"] == "completed"
        assert result["step_id"] == "test_step"
        assert result["step_type"] == "data_processing"
        assert "result" in result
        assert "execution_time" in result
        assert result["execution_time"] > 0
    
    @pytest.mark.asyncio
    async def test_step_timeout(self, workflow_executor):
        """Test step timeout handling"""
        step_config = {
            "id": "timeout_step",
            "type": "slow_operation",
            "timeout": 0.01  # Very short timeout
        }
        
        # Mock the step logic to take longer than timeout
        async def slow_operation(step_config, context=None):
            await asyncio.sleep(0.1)  # Longer than timeout
            return "should_not_reach_here"
        
        with patch.object(workflow_executor, '_execute_step_logic', side_effect=slow_operation):
            result = await workflow_executor.execute_step(step_config)
            
            assert result["status"] == "timeout"
            assert result["timeout"] == 0.01
    
    @pytest.mark.asyncio
    async def test_step_retry_mechanism(self, workflow_executor):
        """Test step retry mechanism"""
        step_config = {
            "id": "retry_step",
            "type": "flaky_operation",
            "timeout": 10,
            "retry_count": 2
        }
        
        # Mock the step logic to fail first time, succeed second time
        call_count = 0
        def mock_step_logic(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise Exception("First attempt fails")
            return {"success": True, "attempt": call_count}
        
        with patch.object(workflow_executor, '_execute_step_logic', side_effect=mock_step_logic):
            result = await workflow_executor.execute_step(step_config)
            
            assert result["status"] == "completed"
            assert result["retry_attempts"] == 1  # One retry used
            assert result["result"]["attempt"] == 2
    
    @pytest.mark.asyncio
    async def test_step_dependency_checking(self, workflow_executor):
        """Test step dependency checking"""
        step_config = {
            "id": "dependent_step",
            "type": "dependent_operation",
            "dependencies": ["prerequisite_step"],
            "timeout": 10
        }
        
        # Test with missing dependency
        context = {"completed_steps": []}
        result = await workflow_executor.execute_step(step_config, context)
        
        assert result["status"] == "blocked"
        assert "prerequisite_step" in result["reason"]
        
        # Test with satisfied dependency
        context = {"completed_steps": ["prerequisite_step"]}
        result = await workflow_executor.execute_step(step_config, context)
        
        assert result["status"] == "completed"
    
    @pytest.mark.asyncio
    async def test_sequential_workflow_execution(self, workflow_executor, sample_workflow_config):
        """Test sequential workflow execution"""
        # Force sequential strategy
        sample_workflow_config["execution_strategy"] = "sequential"
        
        result = await workflow_executor.execute_workflow(sample_workflow_config)
        
        assert_workflow_result(result, "completed")
        assert result["execution_strategy"] == "sequential"
        assert len(result["step_results"]) == 3  # Three steps in sample config
        
        # Verify steps were executed in order
        step_results = result["step_results"]
        assert step_results[0]["step_id"] == "step_1"
        assert step_results[1]["step_id"] == "step_2"
        assert step_results[2]["step_id"] == "step_3"
    
    @pytest.mark.asyncio
    async def test_parallel_workflow_execution(self, workflow_executor, complex_workflow_config):
        """Test parallel workflow execution"""
        # Force parallel strategy
        complex_workflow_config["execution_strategy"] = "parallel"
        
        result = await workflow_executor.execute_workflow(complex_workflow_config)
        
        assert_workflow_result(result)
        assert result["execution_strategy"] == "parallel"
        assert "parallel_execution" in result
        assert result["parallel_execution"]
    
    @pytest.mark.asyncio
    async def test_conditional_workflow_execution(self, workflow_executor, complex_workflow_config):
        """Test conditional workflow execution"""
        # Force conditional strategy
        complex_workflow_config["execution_strategy"] = "conditional"
        
        result = await workflow_executor.execute_workflow(complex_workflow_config)
        
        assert_workflow_result(result)
        assert result["execution_strategy"] == "conditional"
        assert "executed_steps" in result
    
    @pytest.mark.asyncio
    async def test_pipeline_workflow_execution(self, workflow_executor, complex_workflow_config):
        """Test pipeline workflow execution"""
        # Force pipeline strategy
        complex_workflow_config["execution_strategy"] = "pipeline"
        
        result = await workflow_executor.execute_workflow(complex_workflow_config)
        
        assert_workflow_result(result)
        assert result["execution_strategy"] == "pipeline"
        assert "final_pipeline_data" in result
    
    @pytest.mark.asyncio
    async def test_adaptive_workflow_execution(self, workflow_executor, sample_workflow_config):
        """Test adaptive workflow execution"""
        # Force adaptive strategy
        sample_workflow_config["execution_strategy"] = "adaptive"
        
        result = await workflow_executor.execute_workflow(sample_workflow_config)
        
        assert_workflow_result(result)
        assert result["execution_strategy"] == "adaptive"
    
    @pytest.mark.asyncio
    async def test_workflow_error_handling(self, workflow_executor, error_scenarios):
        """Test workflow error handling scenarios"""
        for scenario in error_scenarios:
            step_config = scenario["step_config"]
            expected_status = scenario["expected_status"]
            
            # Mock error conditions based on scenario
            if scenario["name"] == "execution_error":
                with patch.object(workflow_executor, '_execute_step_logic') as mock_logic:
                    mock_logic.side_effect = Exception("Simulated error")
                    
                    result = await workflow_executor.execute_step(step_config)
                    assert result["status"] == expected_status
            elif scenario["name"] == "timeout_error":
                # Mock slow operation for timeout test
                async def slow_operation(step_config, context=None):
                    await asyncio.sleep(0.2)  # Longer than timeout of 0.1
                    return "should_not_reach_here"
                
                with patch.object(workflow_executor, '_execute_step_logic', side_effect=slow_operation):
                    result = await workflow_executor.execute_step(step_config)
                    assert result["status"] == expected_status
            elif scenario["name"] == "dependency_error":
                # Provide context without the missing dependency
                context = {"completed_steps": []}  # Missing "missing_step" dependency
                result = await workflow_executor.execute_step(step_config, context)
                assert result["status"] == expected_status
            else:
                result = await workflow_executor.execute_step(step_config)
                assert result["status"] == expected_status
    
    def test_performance_metrics_tracking(self, workflow_executor):
        """Test performance metrics tracking"""
        initial_metrics = workflow_executor.get_performance_metrics()
        
        assert "total_workflows" in initial_metrics
        assert "successful_workflows" in initial_metrics
        assert "average_execution_time" in initial_metrics
        assert "strategy_performance" in initial_metrics
        
        # Simulate updating metrics
        workflow_executor._update_performance_metrics("sequential", 1.5, True)
        workflow_executor._update_performance_metrics("parallel", 2.0, False)
        
        updated_metrics = workflow_executor.get_performance_metrics()
        
        assert updated_metrics["total_workflows"] == 2
        assert updated_metrics["successful_workflows"] == 1
        assert "sequential" in updated_metrics["strategy_performance"]
        assert "parallel" in updated_metrics["strategy_performance"]
    
    def test_execution_history_tracking(self, workflow_executor):
        """Test execution history tracking"""
        initial_history = workflow_executor.get_execution_history()
        assert len(initial_history) == 0
        
        # Simulate adding to history (normally done during workflow execution)
        test_execution = {
            "workflow_id": "test_workflow",
            "strategy": "sequential",
            "execution_time": 1.0,
            "result": {"status": "completed"},
            "timestamp": datetime.now()
        }
        
        with workflow_executor._history_lock:
            workflow_executor.execution_history.append(test_execution)
        
        history = workflow_executor.get_execution_history()
        assert len(history) == 1
        assert history[0]["workflow_id"] == "test_workflow"


class TestOrchestrationStrategies:
    """Test individual orchestration strategies"""
    
    @pytest.mark.asyncio
    async def test_sequential_strategy(self):
        """Test sequential strategy"""
        strategy = SequentialStrategy()
        
        assert strategy.get_strategy_name() == "sequential"
        
        config = {"workflow_id": "test_seq"}
        result = await strategy.execute(config)
        
        assert result["strategy"] == "sequential"
        assert result["status"] == "completed"
        assert result["workflow_id"] == "test_seq"
    
    @pytest.mark.asyncio
    async def test_parallel_strategy(self):
        """Test parallel strategy"""
        strategy = ParallelStrategy()
        
        assert strategy.get_strategy_name() == "parallel"
        
        config = {"workflow_id": "test_par"}
        result = await strategy.execute(config)
        
        assert result["strategy"] == "parallel"
        assert result["status"] == "completed"
    
    @pytest.mark.asyncio
    async def test_conditional_strategy(self):
        """Test conditional strategy"""
        strategy = ConditionalStrategy()
        
        assert strategy.get_strategy_name() == "conditional"
        
        config = {"workflow_id": "test_cond"}
        result = await strategy.execute(config)
        
        assert result["strategy"] == "conditional"
        assert result["status"] == "completed"
    
    @pytest.mark.asyncio
    async def test_pipeline_strategy(self):
        """Test pipeline strategy"""
        strategy = PipelineStrategy()
        
        assert strategy.get_strategy_name() == "pipeline"
        
        config = {"workflow_id": "test_pipe"}
        result = await strategy.execute(config)
        
        assert result["strategy"] == "pipeline"
        assert result["status"] == "completed"
    
    @pytest.mark.asyncio
    async def test_adaptive_strategy(self):
        """Test adaptive strategy"""
        strategy = AdaptiveStrategy()
        
        assert strategy.get_strategy_name() == "adaptive"
        
        config = {"workflow_id": "test_adapt"}
        result = await strategy.execute(config)
        
        assert result["strategy"] == "adaptive"
        assert result["status"] == "completed"


class TestAiCanOrchestrator:
    """Test main AiCan orchestrator"""
    
    @pytest.mark.asyncio
    async def test_orchestrator_initialization(self, orchestrator):
        """Test orchestrator initialization"""
        assert orchestrator.is_initialized
        assert orchestrator.start_time is not None
        assert len(orchestrator.strategies) == 5
        assert orchestrator.workflow_executor is not None
        assert orchestrator.task_manager is not None
    
    @pytest.mark.asyncio
    async def test_workflow_execution(self, orchestrator, sample_workflow_config):
        """Test workflow execution through orchestrator"""
        result = await orchestrator.execute(sample_workflow_config)
        
        assert "status" in result
        assert "workflow_id" in result
    
    @pytest.mark.asyncio
    async def test_task_execution(self, orchestrator):
        """Test task execution through orchestrator"""
        config = {
            "type": "task",
            "task_id": "test_task_001",
            "description": "Test task execution"
        }
        
        result = await orchestrator.execute(config)
        
        assert result["task_id"] == "test_task_001"
        assert result["status"] == "created"
    
    @pytest.mark.asyncio
    async def test_agent_registration(self, orchestrator):
        """Test agent registration"""
        class TestAgent(BaseAgent):
            async def initialize(self): pass
            async def process_task(self, task): return {"status": "completed"}
            async def get_capabilities(self): return ["test"]
        
        agent = TestAgent("test_agent")
        orchestrator.register_agent("test_agent", agent)
        
        retrieved_agent = orchestrator.get_agent("test_agent")
        assert retrieved_agent is agent
        assert "test_agent" in orchestrator.agents
    
    def test_available_strategies(self, orchestrator):
        """Test available strategies listing"""
        strategies = orchestrator.get_available_strategies()
        
        expected_strategies = ["sequential", "parallel", "conditional", "pipeline", "adaptive"]
        for strategy in expected_strategies:
            assert strategy in strategies
    
    @pytest.mark.asyncio
    async def test_system_health(self, orchestrator):
        """Test system health reporting"""
        health = await orchestrator.get_system_health()
        
        assert "initialized" in health
        assert "start_time" in health
        assert "uptime_seconds" in health
        assert health["initialized"]
    
    @pytest.mark.asyncio
    async def test_error_handling_integration(self, orchestrator):
        """Test error handling integration"""
        # Test with invalid execution type
        config = {"type": "unknown_type"}
        result = await orchestrator.execute(config)
        
        assert result["status"] == "error"
        assert "Unknown execution type" in result["message"]
    
    @pytest.mark.asyncio
    async def test_orchestrator_shutdown(self, orchestrator):
        """Test orchestrator shutdown"""
        assert orchestrator.is_initialized
        
        await orchestrator.shutdown()
        assert not orchestrator.is_initialized


class TestFactoryFunctions:
    """Test factory functions"""
    
    def test_create_orchestrator(self):
        """Test orchestrator factory function"""
        orchestrator = create_orchestrator()
        
        assert isinstance(orchestrator, AiCanOrchestrator)
        assert orchestrator.strategies is not None
        assert orchestrator.workflow_executor is not None
        assert orchestrator.task_manager is not None


@pytest.mark.performance
class TestPerformanceMetrics:
    """Test performance-related functionality"""
    
    @pytest.mark.asyncio
    async def test_workflow_execution_performance(self, workflow_executor, performance_test_data):
        """Test workflow execution performance"""
        start_time = time.time()
        
        # Execute multiple workflows concurrently
        tasks = []
        for i in range(performance_test_data["concurrent_workflows"]):
            workflow_config = {
                "workflow_id": f"perf_test_{i}",
                "execution_strategy": "sequential",
                "steps": [
                    {
                        "id": f"step_{j}",
                        "type": "data_processing",
                        "timeout": 1
                    }
                    for j in range(performance_test_data["steps_per_workflow"])
                ]
            }
            tasks.append(workflow_executor.execute_workflow(workflow_config))
        
        results = await asyncio.gather(*tasks)
        execution_time = time.time() - start_time
        
        # Verify all workflows completed
        assert len(results) == performance_test_data["concurrent_workflows"]
        for result in results:
            assert_workflow_result(result)
        
        # Performance assertions
        metrics = PerformanceMetrics(
            execution_time=execution_time,
            memory_usage=0,  # Would need actual memory monitoring
            cpu_usage=0.0,  # Would need actual CPU monitoring
            concurrent_operations=performance_test_data["concurrent_workflows"]
        )
        
        assert_performance_metrics(
            metrics, 
            performance_test_data["max_execution_time"], 
            performance_test_data["memory_limit_mb"]
        )
    
    @pytest.mark.asyncio
    async def test_orchestrator_throughput(self, orchestrator, performance_test_data):
        """Test orchestrator throughput"""
        start_time = time.time()
        completed_operations = 0
        
        # Execute operations for a fixed duration
        duration = 10  # seconds
        end_time = start_time + duration
        
        while time.time() < end_time:
            config = {
                "workflow_id": f"throughput_test_{completed_operations}",
                "execution_strategy": "sequential",
                "steps": [
                    {
                        "id": "quick_step",
                        "type": "data_processing",
                        "timeout": 1
                    }
                ]
            }
            
            await orchestrator.execute(config)
            completed_operations += 1
        
        actual_duration = time.time() - start_time
        throughput = completed_operations / actual_duration
        
        # Basic throughput assertion (adjust based on requirements)
        assert throughput > 1.0, f"Throughput {throughput} ops/sec is too low"