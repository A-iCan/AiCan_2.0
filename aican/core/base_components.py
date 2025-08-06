"""
Base implementations following SOLID principles

This module provides concrete implementations of core interfaces that:
- Follow Single Responsibility Principle
- Use Dependency Injection (DIP)
- Are open for extension (OCP)
- Have focused, clear contracts (LSP & ISP)
"""

import asyncio
import logging
import threading
from abc import ABC
from collections import defaultdict, deque
from datetime import datetime
from typing import Any, Dict, List, Optional, Set, Type
from uuid import uuid4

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


class BaseComponent(IInitializable, IShutdownable, IHealthCheckable):
    """Base component following SRP - only basic lifecycle management"""

    def __init__(self, component_id: str):
        self.component_id = component_id
        self.logger = logging.getLogger(f"{self.__class__.__name__}_{component_id}")
        self._is_initialized = False
        self._is_shutdown = False
        self._creation_time = datetime.now()

    async def initialize(self) -> None:
        """Initialize the component"""
        if self._is_initialized:
            return
        
        await self._do_initialize()
        self._is_initialized = True
        self.logger.info(f"Component {self.component_id} initialized")

    async def shutdown(self) -> None:
        """Shutdown the component"""
        if self._is_shutdown:
            return
            
        await self._do_shutdown()
        self._is_shutdown = True
        self.logger.info(f"Component {self.component_id} shutdown")

    async def get_health_status(self) -> Dict[str, Any]:
        """Get health status"""
        uptime = (datetime.now() - self._creation_time).total_seconds()
        return {
            "component_id": self.component_id,
            "initialized": self._is_initialized,
            "shutdown": self._is_shutdown,
            "uptime_seconds": uptime,
            "status": "healthy" if self._is_initialized and not self._is_shutdown else "unhealthy"
        }

    @property
    def is_initialized(self) -> bool:
        """Check if initialized"""
        return self._is_initialized

    async def _do_initialize(self) -> None:
        """Override for specific initialization logic"""
        pass

    async def _do_shutdown(self) -> None:
        """Override for specific shutdown logic"""
        pass


class ObservableComponent(BaseComponent, IObservable):
    """Component that supports observers - SRP: adds only observation capability"""

    def __init__(self, component_id: str):
        super().__init__(component_id)
        self._observers: Set[IObserver] = set()
        self._observer_lock = threading.Lock()

    def add_observer(self, observer: IObserver) -> None:
        """Add an observer"""
        with self._observer_lock:
            self._observers.add(observer)

    def remove_observer(self, observer: IObserver) -> None:
        """Remove an observer"""
        with self._observer_lock:
            self._observers.discard(observer)

    async def notify_observers(self, event: Dict[str, Any]) -> None:
        """Notify all observers"""
        observers = list(self._observers)  # Copy to avoid lock during async operations
        
        # Notify observers concurrently
        await asyncio.gather(
            *[observer.on_event(event) for observer in observers],
            return_exceptions=True
        )


class BaseTask(ITask):
    """Basic task implementation following SRP - only task state management"""

    def __init__(self, task_id: str, task_data: Dict[str, Any]):
        self._task_id = task_id
        self._data = task_data.copy()
        self._status = "created"
        self._created_at = datetime.now()
        self._updated_at = self._created_at

    @property
    def task_id(self) -> str:
        return self._task_id

    @property
    def status(self) -> str:
        return self._status

    def set_status(self, status: str) -> None:
        self._status = status
        self._updated_at = datetime.now()

    def get_data(self) -> Dict[str, Any]:
        return self._data.copy()

    def update_data(self, updates: Dict[str, Any]) -> None:
        """Update task data"""
        self._data.update(updates)
        self._updated_at = datetime.now()


class InMemoryTaskManager(BaseComponent, ITaskManager):
    """In-memory task manager - SRP: only task lifecycle management"""

    def __init__(self):
        super().__init__("task_manager")
        self._tasks: Dict[str, ITask] = {}
        self._lock = threading.RLock()

    async def create_task(self, task_data: Dict[str, Any]) -> ITask:
        """Create a new task"""
        task_id = task_data.get("id", str(uuid4()))
        task = BaseTask(task_id, task_data)
        
        with self._lock:
            self._tasks[task_id] = task
        
        self.logger.info(f"Created task {task_id}")
        return task

    async def get_task(self, task_id: str) -> Optional[ITask]:
        """Get task by ID"""
        with self._lock:
            return self._tasks.get(task_id)

    async def update_task(self, task_id: str, updates: Dict[str, Any]) -> None:
        """Update task"""
        with self._lock:
            task = self._tasks.get(task_id)
            if task and hasattr(task, 'update_data'):
                task.update_data(updates)
                self.logger.info(f"Updated task {task_id}")

    async def delete_task(self, task_id: str) -> None:
        """Delete task"""
        with self._lock:
            if task_id in self._tasks:
                del self._tasks[task_id]
                self.logger.info(f"Deleted task {task_id}")

    def get_all_tasks(self) -> List[ITask]:
        """Get all tasks"""
        with self._lock:
            return list(self._tasks.values())


class InMemoryStateManager(BaseComponent, IStateManager):
    """In-memory state manager - SRP: only state persistence"""

    def __init__(self):
        super().__init__("state_manager")
        self._states: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.RLock()

    async def save_state(self, state_id: str, state: Dict[str, Any]) -> None:
        """Save state"""
        with self._lock:
            self._states[state_id] = state.copy()
        self.logger.debug(f"Saved state {state_id}")

    async def load_state(self, state_id: str) -> Optional[Dict[str, Any]]:
        """Load state"""
        with self._lock:
            state = self._states.get(state_id)
            return state.copy() if state else None

    async def delete_state(self, state_id: str) -> None:
        """Delete state"""
        with self._lock:
            if state_id in self._states:
                del self._states[state_id]
                self.logger.debug(f"Deleted state {state_id}")


class SimpleAgentRegistry(BaseComponent, IAgentRegistry):
    """Simple agent registry - SRP: only agent registration and lookup"""

    def __init__(self):
        super().__init__("agent_registry")
        self._agents: Dict[str, IAgent] = {}
        self._agents_by_type: Dict[str, List[IAgent]] = defaultdict(list)
        self._lock = threading.RLock()

    def register_agent(self, agent: IAgent) -> None:
        """Register an agent"""
        with self._lock:
            self._agents[agent.agent_id] = agent
            self._agents_by_type[agent.agent_type].append(agent)
        self.logger.info(f"Registered agent {agent.agent_id} of type {agent.agent_type}")

    def unregister_agent(self, agent_id: str) -> None:
        """Unregister an agent"""
        with self._lock:
            agent = self._agents.pop(agent_id, None)
            if agent:
                self._agents_by_type[agent.agent_type].remove(agent)
                self.logger.info(f"Unregistered agent {agent_id}")

    def get_agent(self, agent_id: str) -> Optional[IAgent]:
        """Get agent by ID"""
        with self._lock:
            return self._agents.get(agent_id)

    def get_agents_by_type(self, agent_type: str) -> List[IAgent]:
        """Get all agents of specified type"""
        with self._lock:
            return self._agents_by_type[agent_type].copy()

    def get_all_agents(self) -> List[IAgent]:
        """Get all agents"""
        with self._lock:
            return list(self._agents.values())


class SimpleEventBus(BaseComponent, IEventBus):
    """Simple in-memory event bus - SRP: only event routing"""

    def __init__(self):
        super().__init__("event_bus")
        self._handlers: Dict[str, List[IEventHandler]] = defaultdict(list)
        self._lock = threading.RLock()

    async def publish(self, event_type: str, data: Dict[str, Any]) -> None:
        """Publish an event"""
        handlers = []
        with self._lock:
            handlers = self._handlers[event_type].copy()

        # Handle events concurrently
        if handlers:
            await asyncio.gather(
                *[handler.handle_event(event_type, data) for handler in handlers],
                return_exceptions=True
            )
            self.logger.debug(f"Published event {event_type} to {len(handlers)} handlers")

    def subscribe(self, event_type: str, handler: IEventHandler) -> None:
        """Subscribe to an event type"""
        with self._lock:
            self._handlers[event_type].append(handler)
        self.logger.debug(f"Subscribed handler to {event_type}")

    def unsubscribe(self, event_type: str, handler: IEventHandler) -> None:
        """Unsubscribe from an event type"""
        with self._lock:
            if handler in self._handlers[event_type]:
                self._handlers[event_type].remove(handler)
        self.logger.debug(f"Unsubscribed handler from {event_type}")


class InMemoryMetricsCollector(BaseComponent, IMetricsCollector):
    """In-memory metrics collector - SRP: only metrics collection"""

    def __init__(self):
        super().__init__("metrics_collector")
        self._metrics: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        self._counters: Dict[str, int] = defaultdict(int)
        self._lock = threading.RLock()

    def collect_metric(self, name: str, value: float, tags: Dict[str, str] = None) -> None:
        """Collect a metric"""
        metric = {
            "timestamp": datetime.now(),
            "value": value,
            "tags": tags or {}
        }
        with self._lock:
            self._metrics[name].append(metric)

    def increment_counter(self, name: str, tags: Dict[str, str] = None) -> None:
        """Increment a counter"""
        key = f"{name}:{':'.join(f'{k}={v}' for k, v in sorted((tags or {}).items()))}"
        with self._lock:
            self._counters[key] += 1

    def record_duration(self, name: str, duration: float, tags: Dict[str, str] = None) -> None:
        """Record a duration metric"""
        self.collect_metric(f"{name}_duration", duration, tags)

    def get_metrics(self) -> Dict[str, Any]:
        """Get all collected metrics"""
        with self._lock:
            return {
                "metrics": dict(self._metrics),
                "counters": dict(self._counters)
            }


class SimpleConfigProvider(BaseComponent, IConfigProvider):
    """Simple configuration provider - SRP: only configuration access"""

    def __init__(self, initial_config: Dict[str, Any] = None):
        super().__init__("config_provider")
        self._config = initial_config or {}
        self._lock = threading.RLock()

    def get_config(self, key: str, default: Any = None) -> Any:
        """Get configuration value"""
        with self._lock:
            return self._config.get(key, default)

    def set_config(self, key: str, value: Any) -> None:
        """Set configuration value"""
        with self._lock:
            self._config[key] = value

    def get_all_config(self) -> Dict[str, Any]:
        """Get all configuration"""
        with self._lock:
            return self._config.copy()


class AdaptiveStrategySelector(IStrategySelector):
    """Adaptive strategy selector - SRP: only strategy selection logic"""

    def __init__(self, metrics_collector: IMetricsCollector):
        self.metrics_collector = metrics_collector
        self.logger = logging.getLogger(self.__class__.__name__)

    def select_strategy(
        self, 
        workflow_config: Dict[str, Any], 
        available_strategies: List[IExecutionStrategy]
    ) -> IExecutionStrategy:
        """Select best strategy based on workflow characteristics"""
        
        # Analyze workflow
        steps = workflow_config.get("steps", [])
        total_steps = len(steps)
        has_dependencies = any(step.get("dependencies") for step in steps)
        estimated_time = sum(step.get("estimated_time", 1) for step in steps)
        
        # Strategy selection logic
        for strategy in available_strategies:
            if strategy.can_handle(workflow_config):
                # Simple heuristics - can be enhanced with ML
                if strategy.strategy_name == "sequential" and total_steps <= 3:
                    return strategy
                elif strategy.strategy_name == "parallel" and not has_dependencies and total_steps > 3:
                    return strategy
                elif strategy.strategy_name == "conditional" and has_dependencies:
                    return strategy
                elif strategy.strategy_name == "pipeline" and estimated_time > 10:
                    return strategy
        
        # Fallback to first available strategy
        if available_strategies:
            return available_strategies[0]
        
        raise ValueError("No available execution strategies")


class ComponentRegistry:
    """Registry for managing component dependencies - DIP implementation"""

    def __init__(self):
        self._components: Dict[str, Any] = {}
        self._factories: Dict[Type, Any] = {}
        self._lock = threading.RLock()

    def register_component(self, interface: Type, instance: Any, name: str = None) -> None:
        """Register a component instance"""
        key = name or interface.__name__
        with self._lock:
            self._components[key] = instance

    def register_factory(self, interface: Type, factory: Any) -> None:
        """Register a factory for an interface"""
        with self._lock:
            self._factories[interface] = factory

    def get_component(self, interface: Type, name: str = None) -> Any:
        """Get a component instance"""
        key = name or interface.__name__
        with self._lock:
            if key in self._components:
                return self._components[key]
            
            if interface in self._factories:
                instance = self._factories[interface]()
                self._components[key] = instance
                return instance
        
        raise ValueError(f"No component registered for {interface}")

    def has_component(self, interface: Type, name: str = None) -> bool:
        """Check if component is registered"""
        key = name or interface.__name__
        with self._lock:
            return key in self._components or interface in self._factories


# Singleton registry instance for dependency injection
component_registry = ComponentRegistry()


def inject(interface: Type, name: str = None):
    """Decorator for dependency injection"""
    def decorator(cls):
        original_init = cls.__init__
        
        def new_init(self, *args, **kwargs):
            # Inject dependencies
            dependency = component_registry.get_component(interface, name)
            setattr(self, f"_{interface.__name__.lower()}", dependency)
            original_init(self, *args, **kwargs)
        
        cls.__init__ = new_init
        return cls
    
    return decorator