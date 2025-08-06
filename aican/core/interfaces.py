"""
Core Interfaces for AiCan System following SOLID principles

This module defines the fundamental interfaces that implement:
- Single Responsibility Principle: Each interface has one clear purpose
- Interface Segregation Principle: Small, focused interfaces
- Dependency Inversion Principle: Abstractions for implementation details
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Protocol, TypeVar, Generic
from datetime import datetime
import asyncio

# Type variables for generic interfaces
T = TypeVar("T")
ConfigType = TypeVar("ConfigType")
ResultType = TypeVar("ResultType")


class IExecutable(Protocol[ConfigType, ResultType]):
    """Generic interface for executable components"""

    async def execute(self, config: ConfigType) -> ResultType:
        """Execute the component with given configuration"""
        ...


class IInitializable(Protocol):
    """Interface for components that require initialization"""

    async def initialize(self) -> None:
        """Initialize the component"""
        ...

    @property
    def is_initialized(self) -> bool:
        """Check if component is initialized"""
        ...


class IShutdownable(Protocol):
    """Interface for components that require graceful shutdown"""

    async def shutdown(self) -> None:
        """Shutdown the component gracefully"""
        ...


class IHealthCheckable(Protocol):
    """Interface for components that provide health status"""

    async def get_health_status(self) -> Dict[str, Any]:
        """Get current health status"""
        ...


class IConfigurable(Protocol[ConfigType]):
    """Interface for configurable components"""

    def set_config(self, config: ConfigType) -> None:
        """Set component configuration"""
        ...

    def get_config(self) -> ConfigType:
        """Get current configuration"""
        ...


class IObservable(Protocol):
    """Interface for observable components"""

    def add_observer(self, observer: "IObserver") -> None:
        """Add an observer"""
        ...

    def remove_observer(self, observer: "IObserver") -> None:
        """Remove an observer"""
        ...

    async def notify_observers(self, event: Dict[str, Any]) -> None:
        """Notify all observers of an event"""
        ...


class IObserver(Protocol):
    """Interface for observer components"""

    async def on_event(self, event: Dict[str, Any]) -> None:
        """Handle an observed event"""
        ...


# Agent Interfaces
class IAgent(ABC):
    """Core agent interface following SRP - only agent-specific responsibilities"""

    def __init__(self, agent_id: str):
        self.agent_id = agent_id

    @abstractmethod
    async def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Process a task - core agent responsibility"""
        pass

    @abstractmethod
    async def get_capabilities(self) -> List[str]:
        """Get agent capabilities"""
        pass

    @property
    @abstractmethod
    def agent_type(self) -> str:
        """Get agent type"""
        pass


class IAgentFactory(ABC):
    """Factory interface for creating agents - SRP: only agent creation"""

    @abstractmethod
    def create_agent(self, agent_type: str, agent_id: str, **kwargs) -> IAgent:
        """Create an agent of specified type"""
        pass

    @abstractmethod
    def get_supported_types(self) -> List[str]:
        """Get list of supported agent types"""
        pass


class IAgentRegistry(ABC):
    """Registry interface for managing agents - SRP: only agent registration"""

    @abstractmethod
    def register_agent(self, agent: IAgent) -> None:
        """Register an agent"""
        pass

    @abstractmethod
    def unregister_agent(self, agent_id: str) -> None:
        """Unregister an agent"""
        pass

    @abstractmethod
    def get_agent(self, agent_id: str) -> Optional[IAgent]:
        """Get agent by ID"""
        pass

    @abstractmethod
    def get_agents_by_type(self, agent_type: str) -> List[IAgent]:
        """Get all agents of specified type"""
        pass


# Orchestration Interfaces
class IExecutionStrategy(ABC):
    """Interface for execution strategies - OCP: open for extension"""

    @abstractmethod
    async def execute(
        self, steps: List[Dict[str, Any]], context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute steps using this strategy"""
        pass

    @property
    @abstractmethod
    def strategy_name(self) -> str:
        """Get strategy name"""
        pass

    @abstractmethod
    def can_handle(self, workflow_config: Dict[str, Any]) -> bool:
        """Check if strategy can handle the workflow"""
        pass


class IStrategySelector(ABC):
    """Interface for selecting execution strategies - SRP: only strategy selection"""

    @abstractmethod
    def select_strategy(
        self, workflow_config: Dict[str, Any], available_strategies: List[IExecutionStrategy]
    ) -> IExecutionStrategy:
        """Select best strategy for workflow"""
        pass


class IWorkflowExecutor(ABC):
    """Interface for workflow execution - SRP: only workflow execution"""

    @abstractmethod
    async def execute_workflow(self, workflow_config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a workflow"""
        pass

    @abstractmethod
    def add_strategy(self, strategy: IExecutionStrategy) -> None:
        """Add an execution strategy"""
        pass

    @abstractmethod
    def remove_strategy(self, strategy_name: str) -> None:
        """Remove an execution strategy"""
        pass


class IOrchestrator(ABC):
    """Main orchestrator interface - SRP: only high-level orchestration"""

    @abstractmethod
    async def orchestrate(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Orchestrate a request"""
        pass

    @abstractmethod
    def register_workflow_executor(self, executor: IWorkflowExecutor) -> None:
        """Register a workflow executor"""
        pass

    @abstractmethod
    def register_agent_registry(self, registry: IAgentRegistry) -> None:
        """Register an agent registry"""
        pass


# Task Management Interfaces
class ITask(ABC):
    """Interface for tasks - SRP: only task data and state"""

    @property
    @abstractmethod
    def task_id(self) -> str:
        """Get task ID"""
        pass

    @property
    @abstractmethod
    def status(self) -> str:
        """Get current task status"""
        pass

    @abstractmethod
    def set_status(self, status: str) -> None:
        """Set task status"""
        pass

    @abstractmethod
    def get_data(self) -> Dict[str, Any]:
        """Get task data"""
        pass


class ITaskManager(ABC):
    """Interface for task management - SRP: only task lifecycle management"""

    @abstractmethod
    async def create_task(self, task_data: Dict[str, Any]) -> ITask:
        """Create a new task"""
        pass

    @abstractmethod
    async def get_task(self, task_id: str) -> Optional[ITask]:
        """Get task by ID"""
        pass

    @abstractmethod
    async def update_task(self, task_id: str, updates: Dict[str, Any]) -> None:
        """Update task"""
        pass

    @abstractmethod
    async def delete_task(self, task_id: str) -> None:
        """Delete task"""
        pass


# State Management Interfaces
class IStateManager(ABC):
    """Interface for state management - SRP: only state persistence"""

    @abstractmethod
    async def save_state(self, state_id: str, state: Dict[str, Any]) -> None:
        """Save state"""
        pass

    @abstractmethod
    async def load_state(self, state_id: str) -> Optional[Dict[str, Any]]:
        """Load state"""
        pass

    @abstractmethod
    async def delete_state(self, state_id: str) -> None:
        """Delete state"""
        pass


# Error Handling Interfaces
class IErrorHandler(ABC):
    """Interface for error handling - SRP: only error handling logic"""

    @abstractmethod
    async def handle_error(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Handle an error"""
        pass

    @abstractmethod
    def can_handle(self, error: Exception) -> bool:
        """Check if this handler can handle the error"""
        pass


class IErrorRecovery(ABC):
    """Interface for error recovery - SRP: only recovery strategies"""

    @abstractmethod
    async def recover(self, error: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        """Attempt to recover from an error"""
        pass

    @abstractmethod
    def can_recover(self, error: Exception) -> bool:
        """Check if recovery is possible"""
        pass


# Monitoring and Metrics Interfaces
class IMetricsCollector(ABC):
    """Interface for metrics collection - SRP: only metrics collection"""

    @abstractmethod
    def collect_metric(self, name: str, value: float, tags: Dict[str, str] = None) -> None:
        """Collect a metric"""
        pass

    @abstractmethod
    def increment_counter(self, name: str, tags: Dict[str, str] = None) -> None:
        """Increment a counter"""
        pass

    @abstractmethod
    def record_duration(self, name: str, duration: float, tags: Dict[str, str] = None) -> None:
        """Record a duration metric"""
        pass


class IMonitor(ABC):
    """Interface for monitoring - SRP: only monitoring logic"""

    @abstractmethod
    async def start_monitoring(self) -> None:
        """Start monitoring"""
        pass

    @abstractmethod
    async def stop_monitoring(self) -> None:
        """Stop monitoring"""
        pass

    @abstractmethod
    async def get_monitoring_data(self) -> Dict[str, Any]:
        """Get current monitoring data"""
        pass


# Validation Interfaces
class IValidator(ABC, Generic[T]):
    """Generic interface for validation - SRP: only validation logic"""

    @abstractmethod
    def validate(self, data: T) -> Dict[str, Any]:
        """Validate data and return validation result"""
        pass

    @abstractmethod
    def is_valid(self, data: T) -> bool:
        """Check if data is valid"""
        pass


# Configuration Interfaces
class IConfigProvider(ABC):
    """Interface for configuration provision - SRP: only configuration access"""

    @abstractmethod
    def get_config(self, key: str, default: Any = None) -> Any:
        """Get configuration value"""
        pass

    @abstractmethod
    def set_config(self, key: str, value: Any) -> None:
        """Set configuration value"""
        pass

    @abstractmethod
    def get_all_config(self) -> Dict[str, Any]:
        """Get all configuration"""
        pass


# Lifecycle Management
class ILifecycleManager(ABC):
    """Interface for managing component lifecycles - SRP: only lifecycle management"""

    @abstractmethod
    async def start_component(self, component_id: str) -> None:
        """Start a component"""
        pass

    @abstractmethod
    async def stop_component(self, component_id: str) -> None:
        """Stop a component"""
        pass

    @abstractmethod
    async def restart_component(self, component_id: str) -> None:
        """Restart a component"""
        pass

    @abstractmethod
    def get_component_status(self, component_id: str) -> str:
        """Get component status"""
        pass


# Event System Interfaces
class IEventBus(ABC):
    """Interface for event bus - SRP: only event routing"""

    @abstractmethod
    async def publish(self, event_type: str, data: Dict[str, Any]) -> None:
        """Publish an event"""
        pass

    @abstractmethod
    def subscribe(self, event_type: str, handler: "IEventHandler") -> None:
        """Subscribe to an event type"""
        pass

    @abstractmethod
    def unsubscribe(self, event_type: str, handler: "IEventHandler") -> None:
        """Unsubscribe from an event type"""
        pass


class IEventHandler(ABC):
    """Interface for event handlers - SRP: only event handling"""

    @abstractmethod
    async def handle_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """Handle an event"""
        pass

    @abstractmethod
    def can_handle(self, event_type: str) -> bool:
        """Check if handler can handle event type"""
        pass