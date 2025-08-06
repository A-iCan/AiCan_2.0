#!/usr/bin/env python3
"""
SOLID Principles Demo Script

This script demonstrates the improved AiCan system following SOLID principles:
- Single Responsibility: Each component has one clear purpose
- Open/Closed: System is extensible without modifying existing code
- Liskov Substitution: Components are properly interchangeable
- Interface Segregation: Focused, minimal interfaces
- Dependency Inversion: Dependencies are injected, not hard-coded

Run this script to see the SOLID-compliant system in action.
"""

import asyncio
import logging
import time
from typing import Any, Dict, List

# Import SOLID-compliant components
from aican.core import (
    # Main orchestrator
    OrchestratorFactory,
    
    # Strategies (demonstrates Strategy pattern + OCP)
    StrategyFactory,
    SequentialStrategy,
    ParallelStrategy,
    AdaptiveStrategy,
    
    # Components (demonstrates SRP + DIP)
    InMemoryMetricsCollector,
    SimpleEventBus,
    AdaptiveStrategySelector,
    WorkflowExecutorFactory,
    
    # Interfaces (demonstrates ISP)
    IEventHandler,
    
    # Base components
    BaseComponent,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DemoEventHandler(IEventHandler):
    """
    Demo event handler implementing ISP - focused interface
    Demonstrates: Interface Segregation Principle
    """
    
    def __init__(self, name: str):
        self.name = name
        self.events_handled = []
    
    async def handle_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """Handle an event"""
        self.events_handled.append({
            "type": event_type,
            "data": data,
            "timestamp": time.time()
        })
        logger.info(f"[{self.name}] Handled event: {event_type}")
    
    def can_handle(self, event_type: str) -> bool:
        """Check if handler can handle event type"""
        return event_type.startswith(('workflow', 'orchestration'))


class CustomExecutionStrategy(SequentialStrategy):
    """
    Custom strategy extending base strategy
    Demonstrates: Open/Closed Principle - extension without modification
    """
    
    def __init__(self, metrics_collector=None):
        super().__init__(metrics_collector)
        self._strategy_name = "custom_demo"
    
    async def _execute_strategy(self, steps: List[Dict[str, Any]], context: Dict[str, Any]) -> Dict[str, Any]:
        """Custom execution logic"""
        logger.info("Executing custom demo strategy with enhanced logging")
        
        # Call parent implementation
        result = await super()._execute_strategy(steps, context)
        
        # Add custom enhancements
        result["custom_enhancement"] = "Demo strategy executed successfully"
        result["total_processing_time"] = sum(
            step_result.get("execution_time", 0) 
            for step_result in result.get("step_results", [])
        )
        
        return result
    
    def can_handle(self, workflow_config: Dict[str, Any]) -> bool:
        """Custom strategy can handle demo workflows"""
        return workflow_config.get("demo_mode", False)


async def demonstrate_single_responsibility():
    """Demonstrate Single Responsibility Principle"""
    logger.info("=== Demonstrating Single Responsibility Principle ===")
    
    # Each component has one clear responsibility
    
    # Metrics collector - only handles metrics
    metrics = InMemoryMetricsCollector()
    await metrics.initialize()
    metrics.collect_metric("demo_metric", 42.0, {"component": "demo"})
    metrics.increment_counter("demo_counter")
    
    # Event bus - only handles events
    event_bus = SimpleEventBus()
    await event_bus.initialize()
    handler = DemoEventHandler("demo_handler")
    event_bus.subscribe("demo_event", handler)
    await event_bus.publish("demo_event", {"message": "SRP demonstration"})
    
    # Strategy selector - only selects strategies
    selector = AdaptiveStrategySelector(metrics)
    
    logger.info("✓ Each component has a single, well-defined responsibility")
    
    await metrics.shutdown()
    await event_bus.shutdown()


async def demonstrate_open_closed():
    """Demonstrate Open/Closed Principle"""
    logger.info("=== Demonstrating Open/Closed Principle ===")
    
    # Create metrics collector
    metrics = InMemoryMetricsCollector()
    await metrics.initialize()
    
    # Original strategies (closed for modification)
    original_strategies = [
        StrategyFactory.create_strategy("sequential", metrics_collector=metrics),
        StrategyFactory.create_strategy("parallel", metrics_collector=metrics),
    ]
    
    # New custom strategy (extension without modification)
    custom_strategy = CustomExecutionStrategy(metrics)
    
    # All strategies work through the same interface
    workflow_config = {
        "demo_mode": True,
        "steps": [
            {"id": "step1", "type": "demo", "estimated_time": 1},
            {"id": "step2", "type": "demo", "estimated_time": 2}
        ]
    }
    
    # Test all strategies
    for strategy in original_strategies + [custom_strategy]:
        if strategy.can_handle(workflow_config):
            logger.info(f"Strategy '{strategy.strategy_name}' can handle the workflow")
    
    # Execute custom strategy
    result = await custom_strategy.execute(workflow_config["steps"], {})
    logger.info(f"Custom strategy result: {result.get('custom_enhancement', 'N/A')}")
    
    logger.info("✓ System is extensible without modifying existing code")
    
    await metrics.shutdown()


async def demonstrate_liskov_substitution():
    """Demonstrate Liskov Substitution Principle"""
    logger.info("=== Demonstrating Liskov Substitution Principle ===")
    
    metrics = InMemoryMetricsCollector()
    await metrics.initialize()
    
    # All strategies are substitutable
    strategies = [
        SequentialStrategy(metrics),
        ParallelStrategy(metrics_collector=metrics),
        CustomExecutionStrategy(metrics),
    ]
    
    workflow = {
        "steps": [
            {"id": "test1", "type": "analysis"},
            {"id": "test2", "type": "processing"}
        ]
    }
    
    # All strategies implement the same contract
    for strategy in strategies:
        # Same interface for all
        assert hasattr(strategy, 'execute')
        assert hasattr(strategy, 'strategy_name')
        assert hasattr(strategy, 'can_handle')
        
        # Same behavior contract
        can_handle = strategy.can_handle(workflow)
        logger.info(f"Strategy '{strategy.strategy_name}' can handle workflow: {can_handle}")
        
        if can_handle:
            result = await strategy.execute(workflow["steps"], {})
            assert "status" in result  # Contract guarantee
            logger.info(f"Strategy '{strategy.strategy_name}' executed with status: {result['status']}")
    
    logger.info("✓ All strategy implementations are properly substitutable")
    
    await metrics.shutdown()


async def demonstrate_interface_segregation():
    """Demonstrate Interface Segregation Principle"""
    logger.info("=== Demonstrating Interface Segregation Principle ===")
    
    # Components implement only the interfaces they need
    
    # Metrics collector - only metrics interface
    metrics = InMemoryMetricsCollector()
    await metrics.initialize()
    
    # Has only metrics-related methods
    assert hasattr(metrics, 'collect_metric')
    assert hasattr(metrics, 'increment_counter')
    assert not hasattr(metrics, 'execute_workflow')  # Not part of metrics interface
    
    # Event handler - only event handling interface
    handler = DemoEventHandler("isp_demo")
    
    # Has only event-related methods
    assert hasattr(handler, 'handle_event')
    assert hasattr(handler, 'can_handle')
    assert not hasattr(handler, 'collect_metric')  # Not part of event interface
    
    # Base component - only lifecycle interface
    component = BaseComponent("isp_component")
    await component.initialize()
    
    # Has only lifecycle methods
    assert hasattr(component, 'initialize')
    assert hasattr(component, 'shutdown')
    assert hasattr(component, 'get_health_status')
    assert not hasattr(component, 'execute_workflow')  # Not part of lifecycle interface
    
    logger.info("✓ Interfaces are focused and segregated by responsibility")
    
    await metrics.shutdown()
    await component.shutdown()


async def demonstrate_dependency_inversion():
    """Demonstrate Dependency Inversion Principle"""
    logger.info("=== Demonstrating Dependency Inversion Principle ===")
    
    # High-level orchestrator depends on abstractions, not concretions
    
    # Create orchestrator with dependency injection
    orchestrator = OrchestratorFactory.create_with_defaults({
        "demo_mode": True,
        "max_concurrent": 5
    })
    
    await orchestrator.initialize()
    
    # Orchestrator doesn't know about concrete implementations
    # It only depends on interfaces (abstractions)
    assert orchestrator.workflow_executor is not None  # IWorkflowExecutor interface
    assert orchestrator.agent_registry is not None     # IAgentRegistry interface
    assert orchestrator.task_manager is not None       # ITaskManager interface
    assert orchestrator.state_manager is not None      # IStateManager interface
    
    # Can substitute implementations without changing orchestrator
    logger.info("Dependencies are injected through constructor (DI)")
    logger.info("Orchestrator depends on abstractions, not concrete classes")
    
    # Test orchestration
    request = {
        "type": "workflow",
        "workflow_config": {
            "steps": [
                {"id": "step1", "type": "data_processing"},
                {"id": "step2", "type": "analysis", "dependencies": ["step1"]}
            ]
        }
    }
    
    result = await orchestrator.orchestrate(request)
    logger.info(f"Orchestration result: {result['status']}")
    
    logger.info("✓ High-level modules depend on abstractions, not concretions")
    
    await orchestrator.shutdown()


async def demonstrate_complete_system():
    """Demonstrate the complete SOLID-compliant system"""
    logger.info("=== Demonstrating Complete SOLID System ===")
    
    # Create orchestrator with all SOLID principles applied
    orchestrator = OrchestratorFactory.create_with_defaults({
        "system_name": "SOLID AiCan Demo",
        "version": "2.0.0"
    })
    
    await orchestrator.initialize()
    
    # Add custom strategy to demonstrate extensibility
    metrics = InMemoryMetricsCollector()
    await metrics.initialize()
    custom_strategy = CustomExecutionStrategy(metrics)
    orchestrator.workflow_executor.add_strategy(custom_strategy)
    
    # Set up event monitoring
    event_handler = DemoEventHandler("system_monitor")
    if orchestrator.event_bus:
        orchestrator.event_bus.subscribe("workflow_started", event_handler)
        orchestrator.event_bus.subscribe("workflow_completed", event_handler)
    
    # Execute various types of requests
    requests = [
        {
            "type": "workflow",
            "workflow_config": {
                "demo_mode": True,  # Will use custom strategy
                "steps": [
                    {"id": "data_load", "type": "data_processing", "estimated_time": 1},
                    {"id": "analysis", "type": "analysis", "dependencies": ["data_load"]},
                    {"id": "report", "type": "reporting", "dependencies": ["analysis"]}
                ]
            }
        },
        {
            "type": "task",
            "action": "create",
            "task_data": {
                "name": "Demo Task",
                "priority": "high",
                "description": "Demonstrate SOLID task management"
            }
        },
        {
            "type": "state",
            "action": "save",
            "state_id": "demo_state",
            "state_data": {
                "demo_key": "demo_value",
                "timestamp": time.time()
            }
        }
    ]
    
    # Execute requests
    results = []
    for i, request in enumerate(requests, 1):
        logger.info(f"Executing request {i}/{len(requests)}: {request['type']}")
        result = await orchestrator.orchestrate(request)
        results.append(result)
        logger.info(f"Request {i} completed with status: {result['status']}")
    
    # Show system status
    status = await orchestrator.get_status()
    logger.info(f"System status: {status['status']}")
    logger.info(f"Components initialized: {len([c for c in status['components'].values() if c.get('status') == 'healthy'])}")
    
    # Show events handled
    if event_handler.events_handled:
        logger.info(f"Events monitored: {len(event_handler.events_handled)}")
    
    logger.info("✓ Complete SOLID system demonstrated successfully")
    
    await orchestrator.shutdown()
    await metrics.shutdown()
    
    return results


async def main():
    """Main demonstration function"""
    logger.info("🚀 Starting SOLID Principles Demonstration")
    logger.info("=" * 60)
    
    try:
        # Demonstrate each SOLID principle
        await demonstrate_single_responsibility()
        print()
        
        await demonstrate_open_closed()
        print()
        
        await demonstrate_liskov_substitution()
        print()
        
        await demonstrate_interface_segregation()
        print()
        
        await demonstrate_dependency_inversion()
        print()
        
        # Demonstrate complete system
        results = await demonstrate_complete_system()
        
        logger.info("=" * 60)
        logger.info("🎉 SOLID Principles Demonstration Completed Successfully!")
        logger.info(f"Executed {len(results)} different request types")
        logger.info("✅ All SOLID principles have been demonstrated and validated")
        
        # Summary of improvements
        print("\n" + "=" * 60)
        print("SUMMARY OF SOLID IMPROVEMENTS:")
        print("=" * 60)
        print("✓ Single Responsibility: Each class has one clear, focused purpose")
        print("✓ Open/Closed: System is extensible without modifying existing code")
        print("✓ Liskov Substitution: Components are properly interchangeable")
        print("✓ Interface Segregation: Focused, minimal interfaces")
        print("✓ Dependency Inversion: Dependencies injected, not hard-coded")
        print("✓ Improved maintainability, testability, and extensibility")
        print("✓ Better separation of concerns and code organization")
        
    except Exception as e:
        logger.error(f"Demonstration failed: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())