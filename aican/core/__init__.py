"""
AiCan Core Module - SOLID Principles Implementation

This module provides the core components following SOLID principles:
- S: Single Responsibility Principle - Each class has one clear purpose
- O: Open/Closed Principle - Extensible through interfaces and strategies
- L: Liskov Substitution Principle - Consistent behavior through proper contracts
- I: Interface Segregation Principle - Focused, minimal interfaces
- D: Dependency Inversion Principle - Dependency injection throughout
"""

# Core interfaces (contracts)
from aican.core.interfaces import (
    IAgent,
    IAgentFactory,
    IAgentRegistry,
    IConfigProvider,
    IErrorHandler,
    IEventBus,
    IEventHandler,
    IExecutionStrategy,
    IHealthCheckable,
    IInitializable,
    ILifecycleManager,
    IMetricsCollector,
    IMonitor,
    IObservable,
    IObserver,
    IOrchestrator,
    IShutdownable,
    IStateManager,
    IStrategySelector,
    ITask,
    ITaskManager,
    IValidator,
    IWorkflowExecutor,
)

# Base implementations
from aican.core.base_components import (
    BaseComponent,
    ObservableComponent,
    BaseTask,
    InMemoryTaskManager,
    InMemoryStateManager,
    SimpleAgentRegistry,
    SimpleEventBus,
    InMemoryMetricsCollector,
    SimpleConfigProvider,
    AdaptiveStrategySelector,
    ComponentRegistry,
    component_registry,
    inject,
)

# Execution strategies
from aican.core.strategies import (
    BaseExecutionStrategy,
    SequentialStrategy,
    ParallelStrategy,
    ConditionalStrategy,
    PipelineStrategy,
    AdaptiveStrategy,
    StrategyFactory,
)

# Workflow execution
from aican.core.workflow_executor import (
    WorkflowExecutor,
    WorkflowValidator,
    WorkflowExecutorFactory,
)

# Main orchestrator
from aican.core.solid_orchestrator import (
    SOLIDOrchestrator,
    OrchestratorFactory,
)

# Legacy compatibility imports (deprecated)
try:
    from aican.orchestrator.core import (
        AiCanOrchestrator as LegacyOrchestrator,
        BaseOrchestrator as LegacyBaseOrchestrator,
        BaseAgent as LegacyBaseAgent,
    )
    
    # Mark as deprecated
    import warnings
    warnings.warn(
        "Legacy orchestrator classes are deprecated. Use SOLID-compliant versions from aican.core instead.",
        DeprecationWarning,
        stacklevel=2
    )
except ImportError:
    # Legacy components may not be available
    pass

__all__ = [
    # Interfaces
    "IAgent",
    "IAgentFactory", 
    "IAgentRegistry",
    "IConfigProvider",
    "IErrorHandler",
    "IEventBus",
    "IEventHandler",
    "IExecutionStrategy",
    "IHealthCheckable",
    "IInitializable",
    "ILifecycleManager",
    "IMetricsCollector",
    "IMonitor",
    "IObservable",
    "IObserver",
    "IOrchestrator",
    "IShutdownable",
    "IStateManager",
    "IStrategySelector",
    "ITask",
    "ITaskManager",
    "IValidator",
    "IWorkflowExecutor",
    
    # Base components
    "BaseComponent",
    "ObservableComponent",
    "BaseTask",
    "InMemoryTaskManager",
    "InMemoryStateManager",
    "SimpleAgentRegistry",
    "SimpleEventBus", 
    "InMemoryMetricsCollector",
    "SimpleConfigProvider",
    "AdaptiveStrategySelector",
    "ComponentRegistry",
    "component_registry",
    "inject",
    
    # Strategies
    "BaseExecutionStrategy",
    "SequentialStrategy",
    "ParallelStrategy",
    "ConditionalStrategy",
    "PipelineStrategy",
    "AdaptiveStrategy",
    "StrategyFactory",
    
    # Workflow execution
    "WorkflowExecutor",
    "WorkflowValidator",
    "WorkflowExecutorFactory",
    
    # Orchestrator
    "SOLIDOrchestrator",
    "OrchestratorFactory",
]