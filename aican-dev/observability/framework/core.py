"""
Core Framework Implementation - SOLID Principles
===============================================

Core components implementing the framework architecture.
Following Single Responsibility, Open/Closed, and Dependency Inversion principles.
"""

import asyncio
import logging
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set

from .interfaces import (
    ICacheProvider,
    IConfiguration,
    IEventBus,
    IPerformanceMonitor,
    IPlugin,
    IPluginFactory,
    IPluginLoader,
    ISecurityFactory,
    ISecurityProvider,
    ITaskRunner,
    ITaskRunnerFactory,
    IWorkflowEngine,
    PluginInfo,
    SecurityLevel,
    TaskContext,
    TaskResult,
    TaskStatus,
)


class FrameworkCore:
    """
    Main framework orchestrator following Single Responsibility Principle.
    Responsibility: Coordinate framework components and manage lifecycle.
    """

    def __init__(
        self,
        config_provider: IConfiguration,
        security_provider: ISecurityProvider,
        plugin_loader: IPluginLoader,
        event_bus: IEventBus,
        performance_monitor: IPerformanceMonitor,
        cache_provider: ICacheProvider,
    ):
        # Dependency Injection - depend on abstractions, not concretions
        self._config = config_provider
        self._security = security_provider
        self._plugin_loader = plugin_loader
        self._event_bus = event_bus
        self._performance_monitor = performance_monitor
        self._cache = cache_provider

        self._task_engine = TaskEngine(event_bus, performance_monitor, cache_provider)
        self._plugin_manager = PluginManager(plugin_loader, event_bus)

        self._logger = logging.getLogger(__name__)
        self._is_initialized = False

    async def initialize(self) -> None:
        """Initialize framework components."""
        if self._is_initialized:
            return

        self._logger.info("Initializing AiCan Terminal Automation Framework")

        try:
            # Initialize core components
            await self._task_engine.initialize()
            await self._plugin_manager.initialize()

            # Load plugins from configuration
            plugin_dirs = self._config.get("plugins.directories", [])
            for directory in plugin_dirs:
                await self._plugin_manager.discover_and_load(directory)

            # Subscribe to framework events
            await self._setup_event_handlers()

            self._is_initialized = True
            await self._event_bus.publish("framework.initialized", {})

            self._logger.info("Framework initialization completed successfully")

        except Exception as e:
            self._logger.error(f"Framework initialization failed: {e}")
            raise

    async def shutdown(self) -> None:
        """Gracefully shutdown framework."""
        self._logger.info("Shutting down framework")

        try:
            await self._plugin_manager.shutdown()
            await self._task_engine.shutdown()
            await self._event_bus.publish("framework.shutdown", {})

        except Exception as e:
            self._logger.error(f"Error during shutdown: {e}")

        self._is_initialized = False

    async def execute_task(self, task_context: TaskContext) -> TaskResult:
        """Execute task through task engine."""
        if not self._is_initialized:
            raise RuntimeError("Framework not initialized")

        # Security authorization
        if not self._security.authorize(
            task_context.environment.get("user_id", "anonymous"),
            f"task:{task_context.name}",
            "execute",
        ):
            return TaskResult(
                task_id=task_context.task_id,
                status=TaskStatus.FAILED,
                error="Insufficient permissions",
            )

        return await self._task_engine.execute(task_context)

    async def _setup_event_handlers(self) -> None:
        """Setup internal event handlers."""
        await self._event_bus.subscribe("task.started", self._on_task_started)
        await self._event_bus.subscribe("task.completed", self._on_task_completed)
        await self._event_bus.subscribe("plugin.loaded", self._on_plugin_loaded)

    async def _on_task_started(self, data: Dict[str, Any]) -> None:
        """Handle task started event."""
        self._logger.debug(f"Task started: {data.get('task_id')}")

    async def _on_task_completed(self, data: Dict[str, Any]) -> None:
        """Handle task completed event."""
        task_id = data.get("task_id")
        status = data.get("status")
        self._logger.info(f"Task {task_id} completed with status: {status}")

    async def _on_plugin_loaded(self, data: Dict[str, Any]) -> None:
        """Handle plugin loaded event."""
        plugin_name = data.get("plugin_name")
        self._logger.info(f"Plugin loaded: {plugin_name}")


class TaskEngine:
    """
    Task execution engine following Single Responsibility Principle.
    Responsibility: Execute tasks with performance monitoring and caching.
    """

    def __init__(
        self,
        event_bus: IEventBus,
        performance_monitor: IPerformanceMonitor,
        cache_provider: ICacheProvider,
    ):
        self._event_bus = event_bus
        self._performance_monitor = performance_monitor
        self._cache = cache_provider
        self._task_runners: Dict[str, ITaskRunner] = {}
        self._active_tasks: Dict[str, asyncio.Task] = {}
        self._executor = ThreadPoolExecutor(max_workers=10)
        self._logger = logging.getLogger(__name__)

    async def initialize(self) -> None:
        """Initialize task engine."""
        self._logger.info("Task engine initialized")

    async def shutdown(self) -> None:
        """Shutdown task engine."""
        # Cancel active tasks
        for task_id, task in self._active_tasks.items():
            if not task.done():
                task.cancel()
                self._logger.info(f"Cancelled task: {task_id}")

        # Wait for tasks to complete
        if self._active_tasks:
            await asyncio.gather(*self._active_tasks.values(), return_exceptions=True)

        # Shutdown thread pool
        self._executor.shutdown(wait=True)
        self._logger.info("Task engine shutdown completed")

    def register_runner(self, runner_type: str, runner: ITaskRunner) -> None:
        """Register task runner for specific task type."""
        self._task_runners[runner_type] = runner
        self._logger.info(f"Registered task runner: {runner_type}")

    async def execute(self, context: TaskContext) -> TaskResult:
        """Execute task with given context."""
        # Check cache for recent results
        cache_key = f"task:{context.name}:{hash(str(context.parameters))}"
        cached_result = self._cache.get(cache_key)
        if cached_result:
            self._logger.debug(f"Using cached result for task: {context.task_id}")
            return cached_result

        # Find appropriate task runner
        runner = self._find_runner(context)
        if not runner:
            return TaskResult(
                task_id=context.task_id,
                status=TaskStatus.FAILED,
                error=f"No runner found for task type: {context.name}",
            )

        # Validate task can be executed
        if not runner.validate(context):
            return TaskResult(
                task_id=context.task_id,
                status=TaskStatus.FAILED,
                error="Task validation failed",
            )

        # Start performance measurement
        measurement_id = self._performance_monitor.start_measurement(
            f"task.{context.name}"
        )

        try:
            # Publish task started event
            await self._event_bus.publish(
                "task.started", {"task_id": context.task_id, "name": context.name}
            )

            # Execute task
            if context.timeout:
                result = await asyncio.wait_for(
                    runner.execute(context), timeout=context.timeout
                )
            else:
                result = await runner.execute(context)

            # End performance measurement
            execution_time = self._performance_monitor.end_measurement(measurement_id)
            result.execution_time = execution_time

            # Cache successful results
            if result.status == TaskStatus.COMPLETED:
                self._cache.set(cache_key, result, ttl=300)  # 5 minutes

            # Publish task completed event
            await self._event_bus.publish(
                "task.completed",
                {
                    "task_id": context.task_id,
                    "status": result.status.value,
                    "execution_time": execution_time,
                },
            )

            return result

        except asyncio.TimeoutError:
            self._performance_monitor.end_measurement(measurement_id)
            return TaskResult(
                task_id=context.task_id,
                status=TaskStatus.FAILED,
                error=f"Task timeout after {context.timeout} seconds",
            )
        except Exception as e:
            self._performance_monitor.end_measurement(measurement_id)
            self._logger.error(f"Task execution failed: {e}")
            return TaskResult(
                task_id=context.task_id, status=TaskStatus.FAILED, error=str(e)
            )

    def _find_runner(self, context: TaskContext) -> Optional[ITaskRunner]:
        """Find appropriate task runner for context."""
        # Direct lookup by task name
        if context.name in self._task_runners:
            return self._task_runners[context.name]

        # Find runner by capabilities
        for runner in self._task_runners.values():
            if context.name in runner.get_capabilities():
                return runner

        return None


class PluginManager:
    """
    Plugin management system following Single Responsibility Principle.
    Responsibility: Load, manage, and coordinate plugins.
    """

    def __init__(self, plugin_loader: IPluginLoader, event_bus: IEventBus):
        self._plugin_loader = plugin_loader
        self._event_bus = event_bus
        self._plugins: Dict[str, IPlugin] = {}
        self._plugin_health_checks: Dict[str, asyncio.Task] = {}
        self._logger = logging.getLogger(__name__)

    async def initialize(self) -> None:
        """Initialize plugin manager."""
        # Start health check monitoring
        self._health_check_task = asyncio.create_task(self._monitor_plugin_health())
        self._logger.info("Plugin manager initialized")

    async def shutdown(self) -> None:
        """Shutdown plugin manager."""
        # Cancel health check monitoring
        if hasattr(self, "_health_check_task"):
            self._health_check_task.cancel()

        # Shutdown all plugins
        for name, plugin in self._plugins.items():
            try:
                plugin.shutdown()
                self._logger.info(f"Plugin shutdown: {name}")
            except Exception as e:
                self._logger.error(f"Error shutting down plugin {name}: {e}")

        self._plugins.clear()
        self._logger.info("Plugin manager shutdown completed")

    async def discover_and_load(self, directory: str) -> List[str]:
        """Discover and load plugins from directory."""
        plugin_paths = self._plugin_loader.discover_plugins(directory)
        loaded_plugins = []

        for plugin_path in plugin_paths:
            try:
                plugin = self._plugin_loader.load_plugin(plugin_path)
                if self._plugin_loader.validate_plugin(plugin):
                    plugin_info = plugin.get_info()

                    # Check dependencies
                    if self._check_dependencies(plugin_info):
                        plugin.initialize({})
                        self._plugins[plugin_info.name] = plugin
                        loaded_plugins.append(plugin_info.name)

                        # Publish plugin loaded event
                        await self._event_bus.publish(
                            "plugin.loaded",
                            {
                                "plugin_name": plugin_info.name,
                                "version": plugin_info.version,
                            },
                        )

                        self._logger.info(f"Loaded plugin: {plugin_info.name}")
                    else:
                        self._logger.warning(
                            f"Plugin dependencies not met: {plugin_info.name}"
                        )
                else:
                    self._logger.warning(f"Plugin validation failed: {plugin_path}")

            except Exception as e:
                self._logger.error(f"Failed to load plugin from {plugin_path}: {e}")

        return loaded_plugins

    def get_plugin(self, name: str) -> Optional[IPlugin]:
        """Get plugin by name."""
        return self._plugins.get(name)

    def list_plugins(self) -> List[PluginInfo]:
        """List all loaded plugins."""
        return [plugin.get_info() for plugin in self._plugins.values()]

    def _check_dependencies(self, plugin_info: PluginInfo) -> bool:
        """Check if plugin dependencies are satisfied."""
        for dependency in plugin_info.dependencies:
            if dependency not in self._plugins:
                return False
        return True

    async def _monitor_plugin_health(self) -> None:
        """Monitor plugin health periodically."""
        while True:
            try:
                await asyncio.sleep(60)  # Check every minute

                for name, plugin in self._plugins.items():
                    if not plugin.health_check():
                        self._logger.warning(f"Plugin health check failed: {name}")
                        await self._event_bus.publish(
                            "plugin.health_check_failed", {"plugin_name": name}
                        )

            except asyncio.CancelledError:
                break
            except Exception as e:
                self._logger.error(f"Plugin health monitoring error: {e}")


# Factory Implementations


class TaskRunnerFactory:
    """Factory for creating task runners - Open/Closed Principle."""

    def __init__(self):
        self._creators: Dict[str, callable] = {}

    def register_creator(self, runner_type: str, creator: callable) -> None:
        """Register creator function for runner type."""
        self._creators[runner_type] = creator

    def create_runner(self, runner_type: str, config: Dict[str, Any]) -> ITaskRunner:
        """Create task runner of specified type."""
        creator = self._creators.get(runner_type)
        if not creator:
            raise ValueError(f"Unknown task runner type: {runner_type}")
        return creator(config)


class PluginFactory:
    """Factory for creating plugins - Open/Closed Principle."""

    def __init__(self):
        self._creators: Dict[str, callable] = {}

    def register_creator(self, plugin_type: str, creator: callable) -> None:
        """Register creator function for plugin type."""
        self._creators[plugin_type] = creator

    def create_plugin(self, plugin_type: str, config: Dict[str, Any]) -> IPlugin:
        """Create plugin of specified type."""
        creator = self._creators.get(plugin_type)
        if not creator:
            raise ValueError(f"Unknown plugin type: {plugin_type}")
        return creator(config)


class SecurityFactory:
    """Factory for creating security providers - Open/Closed Principle."""

    def __init__(self):
        self._creators: Dict[str, callable] = {}

    def register_creator(self, provider_type: str, creator: callable) -> None:
        """Register creator function for provider type."""
        self._creators[provider_type] = creator

    def create_security_provider(
        self, provider_type: str, config: Dict[str, Any]
    ) -> ISecurityProvider:
        """Create security provider of specified type."""
        creator = self._creators.get(provider_type)
        if not creator:
            raise ValueError(f"Unknown security provider type: {provider_type}")
        return creator(config)
