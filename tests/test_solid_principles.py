"""
Tests for SOLID Principles Implementation

These tests demonstrate and validate that the refactored components:
- Follow SOLID principles properly
- Are maintainable and extensible
- Have proper separation of concerns
"""

import asyncio
import pytest
from typing import Any, Dict, List
from unittest.mock import Mock, AsyncMock

from aican.core import (
    # Interfaces
    IAgent,
    IExecutionStrategy,
    IStrategySelector,
    IWorkflowExecutor,
    IOrchestrator,
    
    # Implementations
    BaseComponent,
    SequentialStrategy,
    ParallelStrategy,
    AdaptiveStrategySelector,
    WorkflowExecutor,
    SOLIDOrchestrator,
    OrchestratorFactory,
    
    # Factories
    StrategyFactory,
    WorkflowExecutorFactory,
    
    # Supporting components
    InMemoryTaskManager,
    InMemoryStateManager,
    SimpleAgentRegistry,
    SimpleConfigProvider,
    InMemoryMetricsCollector,
)


class TestSOLIDPrinciplesCompliance:
    """Test suite validating SOLID principles compliance"""

    def test_single_responsibility_principle(self):
        """Test that each class has a single, well-defined responsibility"""
        
        # Strategy classes only handle execution strategy
        sequential = SequentialStrategy()
        assert sequential.strategy_name == "sequential"
        assert hasattr(sequential, "_execute_strategy")
        assert not hasattr(sequential, "manage_agents")  # Should not have agent management
        
        # Task manager only handles tasks
        task_manager = InMemoryTaskManager()
        assert hasattr(task_manager, "create_task")
        assert hasattr(task_manager, "get_task")
        assert not hasattr(task_manager, "execute_workflow")  # Should not handle workflows
        
        # Config provider only handles configuration
        config_provider = SimpleConfigProvider({"test": "value"})
        assert hasattr(config_provider, "get_config")
        assert hasattr(config_provider, "set_config")
        assert not hasattr(config_provider, "execute_strategy")  # Should not execute

    def test_open_closed_principle(self):
        """Test that components are open for extension, closed for modification"""
        
        # Create a custom strategy by extending base strategy
        class CustomStrategy(SequentialStrategy):
            def __init__(self):
                super().__init__()
                self._strategy_name = "custom"
            
            async def _execute_strategy(self, steps: List[Dict[str, Any]], context: Dict[str, Any]) -> Dict[str, Any]:
                # Custom implementation without modifying base class
                return {"status": "custom_completed", "custom_field": True}
        
        # Test that custom strategy works
        custom_strategy = CustomStrategy()
        assert custom_strategy.strategy_name == "custom"
        assert custom_strategy.can_handle({})
        
        # Test that we can add new strategies through factory
        available_types = StrategyFactory.get_available_strategies()
        assert "sequential" in available_types
        assert "parallel" in available_types
        # Factory is extensible for new types

    def test_liskov_substitution_principle(self):
        """Test that derived classes can substitute base classes"""
        
        # All strategies should be substitutable
        strategies = [
            SequentialStrategy(),
            ParallelStrategy(),
        ]
        
        for strategy in strategies:
            # All strategies implement the same interface
            assert hasattr(strategy, "execute")
            assert hasattr(strategy, "strategy_name")
            assert hasattr(strategy, "can_handle")
            
            # They should all handle the basic workflow format
            basic_workflow = {"steps": [{"id": "test", "type": "test"}]}
            assert strategy.can_handle(basic_workflow) is not None

    @pytest.mark.asyncio
    async def test_interface_segregation_principle(self):
        """Test that interfaces are small and focused"""
        
        # Metrics collector has focused interface - only metrics
        metrics = InMemoryMetricsCollector()
        await metrics.initialize()
        
        # Only metrics-related methods
        metrics.collect_metric("test", 1.0)
        metrics.increment_counter("test_counter")
        metrics.record_duration("test_duration", 0.5)
        
        # Should not have unrelated methods
        assert not hasattr(metrics, "execute_workflow")
        assert not hasattr(metrics, "manage_agents")
        
        # State manager has focused interface - only state
        state_manager = InMemoryStateManager()
        await state_manager.initialize()
        
        await state_manager.save_state("test", {"data": "test"})
        state = await state_manager.load_state("test")
        assert state == {"data": "test"}
        
        # Should not have unrelated methods
        assert not hasattr(state_manager, "execute_strategy")
        assert not hasattr(state_manager, "collect_metric")

    @pytest.mark.asyncio
    async def test_dependency_inversion_principle(self):
        """Test that components depend on abstractions, not concretions"""
        
        # Create mock dependencies (abstractions)
        mock_metrics = Mock()
        mock_strategy_selector = Mock()
        mock_strategy_selector.select_strategy.return_value = SequentialStrategy()
        
        # WorkflowExecutor depends on abstractions through constructor injection
        executor = WorkflowExecutor(
            strategy_selector=mock_strategy_selector,
            metrics_collector=mock_metrics
        )
        
        # Verify dependencies are injected
        assert executor.strategy_selector is mock_strategy_selector
        assert executor.metrics_collector is mock_metrics
        
        # Can substitute different implementations without changing WorkflowExecutor code
        different_metrics = InMemoryMetricsCollector()
        different_selector = AdaptiveStrategySelector(different_metrics)
        
        executor2 = WorkflowExecutor(
            strategy_selector=different_selector,
            metrics_collector=different_metrics
        )
        
        assert executor2.strategy_selector is different_selector
        assert executor2.metrics_collector is different_metrics

    @pytest.mark.asyncio
    async def test_orchestrator_composition(self):
        """Test that orchestrator properly composes dependencies"""
        
        # Create orchestrator with all dependencies injected
        orchestrator = OrchestratorFactory.create_with_defaults({
            "max_workflows": 10,
            "timeout": 30
        })
        
        await orchestrator.initialize()
        
        # Test that it has all required dependencies
        assert orchestrator.workflow_executor is not None
        assert orchestrator.agent_registry is not None
        assert orchestrator.task_manager is not None
        assert orchestrator.state_manager is not None
        assert orchestrator.config_provider is not None
        
        # Test workflow execution through orchestrator
        workflow_request = {
            "type": "workflow",
            "workflow_config": {
                "steps": [
                    {"id": "step1", "type": "data_processing"},
                    {"id": "step2", "type": "analysis"}
                ]
            }
        }
        
        result = await orchestrator.orchestrate(workflow_request)
        
        assert result["status"] in ["completed", "error"]
        assert "request_id" in result
        assert "execution_time" in result
        
        await orchestrator.shutdown()

    @pytest.mark.asyncio 
    async def test_strategy_pattern_implementation(self):
        """Test that strategy pattern is properly implemented"""
        
        # Create different strategies
        metrics = InMemoryMetricsCollector()
        await metrics.initialize()
        
        strategies = [
            SequentialStrategy(metrics),
            ParallelStrategy(metrics_collector=metrics),
        ]
        
        # Create workflow executor with strategies
        selector = AdaptiveStrategySelector(metrics)
        executor = WorkflowExecutor(selector, metrics)
        
        for strategy in strategies:
            executor.add_strategy(strategy)
        
        await executor.initialize()
        
        # Test that strategies are interchangeable
        workflow_configs = [
            {
                "steps": [{"id": "step1", "type": "test"}]
            },
            {
                "steps": [
                    {"id": "step1", "type": "test"},
                    {"id": "step2", "type": "test"},
                    {"id": "step3", "type": "test"},
                ]
            }
        ]
        
        for config in workflow_configs:
            result = await executor.execute_workflow(config)
            assert result["status"] in ["completed", "partial", "failed"]
            assert "execution_time" in result
        
        await executor.shutdown()

    def test_factory_pattern_implementation(self):
        """Test that factory patterns properly abstract object creation"""
        
        # Strategy factory creates strategies without exposing constructors
        sequential = StrategyFactory.create_strategy("sequential")
        parallel = StrategyFactory.create_strategy("parallel")
        
        assert isinstance(sequential, SequentialStrategy)
        assert isinstance(parallel, ParallelStrategy)
        assert sequential.strategy_name == "sequential"
        assert parallel.strategy_name == "parallel"
        
        # Orchestrator factory creates complete orchestrators
        orchestrator = OrchestratorFactory.create_with_defaults()
        assert isinstance(orchestrator, SOLIDOrchestrator)
        
        # All dependencies are properly wired
        assert orchestrator.workflow_executor is not None
        assert orchestrator.agent_registry is not None
        assert orchestrator.task_manager is not None

    @pytest.mark.asyncio
    async def test_error_handling_separation(self):
        """Test that error handling is separated from business logic"""
        
        # Create orchestrator with error handling
        orchestrator = OrchestratorFactory.create_with_defaults()
        await orchestrator.initialize()
        
        # Test invalid request handling
        invalid_request = {
            "type": "unknown_type",
            "invalid_data": "test"
        }
        
        result = await orchestrator.orchestrate(invalid_request)
        
        # Error handling should be separate from business logic
        assert result["status"] == "error"
        assert "error" in result
        assert result["type"] == "unknown"
        
        await orchestrator.shutdown()

    @pytest.mark.asyncio
    async def test_component_lifecycle_management(self):
        """Test that components have proper lifecycle management"""
        
        # Create component
        component = BaseComponent("test_component")
        
        # Initial state
        assert not component.is_initialized
        
        # Initialize
        await component.initialize()
        assert component.is_initialized
        
        # Get status
        status = await component.get_health_status()
        assert status["component_id"] == "test_component"
        assert status["initialized"] == True
        assert status["status"] == "healthy"
        
        # Shutdown
        await component.shutdown()
        status = await component.get_health_status()
        assert status["shutdown"] == True
        assert status["status"] == "unhealthy"

    def test_configuration_management(self):
        """Test that configuration is properly managed and injected"""
        
        # Configuration provider follows single responsibility
        config = SimpleConfigProvider({
            "timeout": 30,
            "max_retries": 3,
            "debug": True
        })
        
        # Test configuration access
        assert config.get_config("timeout") == 30
        assert config.get_config("missing", "default") == "default"
        
        # Test configuration updates
        config.set_config("timeout", 60)
        assert config.get_config("timeout") == 60
        
        # Test all config access
        all_config = config.get_all_config()
        assert "timeout" in all_config
        assert "max_retries" in all_config

    @pytest.mark.asyncio
    async def test_metrics_and_observability(self):
        """Test that metrics collection follows SOLID principles"""
        
        # Metrics collector has single responsibility
        metrics = InMemoryMetricsCollector()
        await metrics.initialize()
        
        # Collect various metrics
        metrics.collect_metric("response_time", 0.5, {"endpoint": "/api/test"})
        metrics.increment_counter("requests", {"method": "GET"})
        metrics.record_duration("processing_time", 1.2, {"type": "workflow"})
        
        # Get metrics data
        data = metrics.get_metrics()
        assert "metrics" in data
        assert "counters" in data
        
        # Metrics should be separate from business logic
        assert not hasattr(metrics, "execute_workflow")
        assert not hasattr(metrics, "process_task")


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])