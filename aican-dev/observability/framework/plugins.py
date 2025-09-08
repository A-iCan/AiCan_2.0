"""
Plugin System Implementation - SOLID Principles
==============================================

Modular plugin system with dependency injection, lifecycle management,
and extensibility following Open/Closed Principle.
"""

import asyncio
import importlib.util
import inspect
import logging
import os
import sys
import threading
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Type, Union

from .interfaces import (
    IEventBus,
    IPlugin,
    IPluginLoader,
    ITaskRunner,
    PluginInfo,
    SecurityLevel,
    TaskContext,
    TaskResult,
    TaskStatus,
)


class BasePlugin(ABC, IPlugin):
    """
    Abstract base plugin implementing common functionality.
    Following Template Method Pattern and Single Responsibility Principle.
    """

    def __init__(self):
        self._config: Dict[str, Any] = {}
        self._logger = logging.getLogger(
            f"{self.__class__.__module__}.{self.__class__.__name__}"
        )
        self._initialized = False
        self._event_bus: Optional[IEventBus] = None

    def initialize(self, config: Dict[str, Any]) -> None:
        """Initialize plugin with configuration."""
        self._config = config
        self._logger.info(f"Initializing plugin: {self.get_info().name}")

        try:
            self._do_initialize(config)
            self._initialized = True
            self._logger.info(
                f"Plugin initialized successfully: {self.get_info().name}"
            )
        except Exception as e:
            self._logger.error(f"Plugin initialization failed: {e}")
            raise

    def health_check(self) -> bool:
        """Check plugin health status."""
        if not self._initialized:
            return False

        try:
            return self._do_health_check()
        except Exception as e:
            self._logger.error(f"Health check failed: {e}")
            return False

    def shutdown(self) -> None:
        """Gracefully shutdown plugin."""
        if not self._initialized:
            return

        try:
            self._do_shutdown()
            self._initialized = False
            self._logger.info(f"Plugin shutdown completed: {self.get_info().name}")
        except Exception as e:
            self._logger.error(f"Plugin shutdown error: {e}")

    def set_event_bus(self, event_bus: IEventBus) -> None:
        """Set event bus for plugin communication."""
        self._event_bus = event_bus

    @abstractmethod
    def get_info(self) -> PluginInfo:
        """Return plugin metadata - must be implemented by subclass."""
        pass

    @abstractmethod
    def _do_initialize(self, config: Dict[str, Any]) -> None:
        """Perform plugin-specific initialization."""
        pass

    def _do_health_check(self) -> bool:
        """Perform plugin-specific health check."""
        return True

    def _do_shutdown(self) -> None:
        """Perform plugin-specific shutdown."""
        pass

    @property
    def is_initialized(self) -> bool:
        """Check if plugin is initialized."""
        return self._initialized

    @property
    def config(self) -> Dict[str, Any]:
        """Get plugin configuration."""
        return self._config.copy()


class TaskRunnerPlugin(BasePlugin, ITaskRunner):
    """
    Base class for task runner plugins.
    Combines plugin lifecycle with task execution capabilities.
    """

    def __init__(self):
        super().__init__()
        self._capabilities: List[str] = []

    @abstractmethod
    async def execute(self, context: TaskContext) -> TaskResult:
        """Execute task - must be implemented by subclass."""
        pass

    @abstractmethod
    def validate(self, context: TaskContext) -> bool:
        """Validate task context - must be implemented by subclass."""
        pass

    def get_capabilities(self) -> List[str]:
        """Return list of task capabilities."""
        return self._capabilities.copy()

    def add_capability(self, capability: str) -> None:
        """Add capability to plugin."""
        if capability not in self._capabilities:
            self._capabilities.append(capability)


class PluginLoader:
    """
    Plugin loader implementing dynamic plugin discovery and loading.
    Following Single Responsibility and Open/Closed principles.
    """

    def __init__(self):
        self._logger = logging.getLogger(__name__)
        self._loaded_modules: Dict[str, Any] = {}
        self._plugin_registry: Dict[str, Type[IPlugin]] = {}

    def discover_plugins(self, directory: str) -> List[str]:
        """Discover available plugins in directory."""
        plugin_paths = []
        plugin_dir = Path(directory)

        if not plugin_dir.exists():
            self._logger.warning(f"Plugin directory not found: {directory}")
            return plugin_paths

        # Look for Python files
        for py_file in plugin_dir.glob("*.py"):
            if py_file.name.startswith("__"):
                continue  # Skip __init__.py and __pycache__

            plugin_paths.append(str(py_file))
            self._logger.debug(f"Discovered plugin: {py_file}")

        # Look for plugin packages (directories with __init__.py)
        for plugin_package in plugin_dir.iterdir():
            if plugin_package.is_dir() and (plugin_package / "__init__.py").exists():
                plugin_paths.append(str(plugin_package))
                self._logger.debug(f"Discovered plugin package: {plugin_package}")

        return plugin_paths

    def load_plugin(self, plugin_path: str) -> IPlugin:
        """Load plugin from path."""
        path = Path(plugin_path)

        if path.is_file():
            return self._load_plugin_from_file(plugin_path)
        elif path.is_dir():
            return self._load_plugin_from_package(plugin_path)
        else:
            raise ValueError(f"Invalid plugin path: {plugin_path}")

    def _load_plugin_from_file(self, file_path: str) -> IPlugin:
        """Load plugin from Python file."""
        path = Path(file_path)
        module_name = f"plugin_{path.stem}"

        try:
            # Load module spec
            spec = importlib.util.spec_from_file_location(module_name, file_path)
            if spec is None or spec.loader is None:
                raise ImportError(f"Cannot load plugin spec from: {file_path}")

            # Import module
            module = importlib.util.module_from_spec(spec)
            self._loaded_modules[module_name] = module
            spec.loader.exec_module(module)

            # Find plugin class
            plugin_class = self._find_plugin_class(module)
            if plugin_class is None:
                raise ImportError(f"No plugin class found in: {file_path}")

            # Create plugin instance
            plugin = plugin_class()
            self._logger.info(f"Loaded plugin from file: {file_path}")

            return plugin

        except Exception as e:
            self._logger.error(f"Failed to load plugin from {file_path}: {e}")
            raise

    def _load_plugin_from_package(self, package_path: str) -> IPlugin:
        """Load plugin from Python package."""
        path = Path(package_path)
        module_name = f"plugin_{path.name}"

        try:
            # Add package directory to sys.path temporarily
            sys.path.insert(0, str(path.parent))

            try:
                # Import the package
                spec = importlib.util.spec_from_file_location(
                    module_name, path / "__init__.py"
                )
                if spec is None or spec.loader is None:
                    raise ImportError(f"Cannot load plugin spec from: {package_path}")

                module = importlib.util.module_from_spec(spec)
                self._loaded_modules[module_name] = module
                spec.loader.exec_module(module)

                # Find plugin class
                plugin_class = self._find_plugin_class(module)
                if plugin_class is None:
                    raise ImportError(f"No plugin class found in: {package_path}")

                # Create plugin instance
                plugin = plugin_class()
                self._logger.info(f"Loaded plugin from package: {package_path}")

                return plugin

            finally:
                # Remove from sys.path
                if str(path.parent) in sys.path:
                    sys.path.remove(str(path.parent))

        except Exception as e:
            self._logger.error(f"Failed to load plugin from {package_path}: {e}")
            raise

    def _find_plugin_class(self, module: Any) -> Optional[Type[IPlugin]]:
        """Find plugin class in module."""
        for name, obj in inspect.getmembers(module, inspect.isclass):
            # Check if class implements IPlugin interface
            if (
                hasattr(obj, "get_info")
                and hasattr(obj, "initialize")
                and hasattr(obj, "health_check")
                and hasattr(obj, "shutdown")
                and obj != BasePlugin
                and obj != TaskRunnerPlugin
            ):
                return obj

        return None

    def validate_plugin(self, plugin: IPlugin) -> bool:
        """Validate plugin integrity and compatibility."""
        try:
            # Check if plugin implements required methods
            required_methods = ["get_info", "initialize", "health_check", "shutdown"]
            for method in required_methods:
                if not hasattr(plugin, method) or not callable(getattr(plugin, method)):
                    self._logger.error(f"Plugin missing required method: {method}")
                    return False

            # Try to get plugin info
            info = plugin.get_info()
            if not isinstance(info, PluginInfo):
                self._logger.error("Plugin get_info() must return PluginInfo instance")
                return False

            # Validate plugin info
            if not info.name or not info.version:
                self._logger.error("Plugin must have name and version")
                return False

            # Check security level
            if not isinstance(info.security_level, SecurityLevel):
                self._logger.error("Plugin must have valid security level")
                return False

            return True

        except Exception as e:
            self._logger.error(f"Plugin validation failed: {e}")
            return False

    def register_plugin_class(self, name: str, plugin_class: Type[IPlugin]) -> None:
        """Register plugin class for programmatic creation."""
        self._plugin_registry[name] = plugin_class

    def create_plugin_by_name(self, name: str) -> Optional[IPlugin]:
        """Create plugin instance by registered name."""
        plugin_class = self._plugin_registry.get(name)
        if plugin_class:
            return plugin_class()
        return None


class PluginRegistry:
    """
    Thread-safe plugin registry for managing loaded plugins.
    Following Single Responsibility Principle.
    """

    def __init__(self):
        self._plugins: Dict[str, IPlugin] = {}
        self._lock = threading.RLock()
        self._logger = logging.getLogger(__name__)

    def register(self, plugin: IPlugin) -> bool:
        """Register plugin in registry."""
        with self._lock:
            try:
                info = plugin.get_info()
                if info.name in self._plugins:
                    self._logger.warning(f"Plugin already registered: {info.name}")
                    return False

                self._plugins[info.name] = plugin
                self._logger.info(f"Plugin registered: {info.name}")
                return True

            except Exception as e:
                self._logger.error(f"Failed to register plugin: {e}")
                return False

    def unregister(self, name: str) -> bool:
        """Unregister plugin from registry."""
        with self._lock:
            if name not in self._plugins:
                return False

            try:
                plugin = self._plugins[name]
                plugin.shutdown()
                del self._plugins[name]
                self._logger.info(f"Plugin unregistered: {name}")
                return True

            except Exception as e:
                self._logger.error(f"Failed to unregister plugin {name}: {e}")
                return False

    def get(self, name: str) -> Optional[IPlugin]:
        """Get plugin by name."""
        with self._lock:
            return self._plugins.get(name)

    def list_all(self) -> List[PluginInfo]:
        """List all registered plugins."""
        with self._lock:
            plugins_info = []
            for plugin in self._plugins.values():
                try:
                    plugins_info.append(plugin.get_info())
                except Exception as e:
                    self._logger.error(f"Failed to get plugin info: {e}")

            return plugins_info

    def find_by_capability(self, capability: str) -> List[IPlugin]:
        """Find plugins by capability."""
        with self._lock:
            matching_plugins = []
            for plugin in self._plugins.values():
                try:
                    info = plugin.get_info()
                    if capability in info.capabilities:
                        matching_plugins.append(plugin)
                except Exception as e:
                    self._logger.error(f"Failed to check plugin capabilities: {e}")

            return matching_plugins

    def health_check_all(self) -> Dict[str, bool]:
        """Perform health check on all plugins."""
        with self._lock:
            health_status = {}
            for name, plugin in self._plugins.items():
                try:
                    health_status[name] = plugin.health_check()
                except Exception as e:
                    self._logger.error(f"Health check failed for {name}: {e}")
                    health_status[name] = False

            return health_status


# Example Plugin Implementations


class ShellCommandPlugin(TaskRunnerPlugin):
    """Example shell command execution plugin."""

    def get_info(self) -> PluginInfo:
        return PluginInfo(
            name="shell_command",
            version="1.0.0",
            description="Execute shell commands",
            author="AiCan Framework",
            dependencies=[],
            capabilities=["shell", "bash", "zsh", "command"],
            security_level=SecurityLevel.INTERNAL,
        )

    def _do_initialize(self, config: Dict[str, Any]) -> None:
        """Initialize shell command plugin."""
        self.add_capability("shell")
        self.add_capability("bash")
        self.add_capability("zsh")
        self.add_capability("command")

        # Configure shell preferences
        self._shell = config.get("shell", "/bin/bash")
        self._timeout = config.get("timeout", 30)
        self._env_vars = config.get("environment", {})

    async def execute(self, context: TaskContext) -> TaskResult:
        """Execute shell command."""
        command = context.parameters.get("command")
        if not command:
            return TaskResult(
                task_id=context.task_id,
                status=TaskStatus.FAILED,
                error="No command specified",
            )

        try:
            # Create subprocess
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env={**os.environ, **self._env_vars, **context.environment},
            )

            # Wait for completion with timeout
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(), timeout=context.timeout or self._timeout
                )
            except asyncio.TimeoutError:
                process.kill()
                await process.wait()
                return TaskResult(
                    task_id=context.task_id,
                    status=TaskStatus.FAILED,
                    error="Command timeout",
                )

            # Process results
            if process.returncode == 0:
                return TaskResult(
                    task_id=context.task_id,
                    status=TaskStatus.COMPLETED,
                    output=stdout.decode("utf-8") if stdout else None,
                    metadata={"exit_code": process.returncode},
                )
            else:
                return TaskResult(
                    task_id=context.task_id,
                    status=TaskStatus.FAILED,
                    error=stderr.decode("utf-8")
                    if stderr
                    else f"Exit code: {process.returncode}",
                    metadata={"exit_code": process.returncode},
                )

        except Exception as e:
            return TaskResult(
                task_id=context.task_id, status=TaskStatus.FAILED, error=str(e)
            )

    def validate(self, context: TaskContext) -> bool:
        """Validate shell command context."""
        return "command" in context.parameters


class GitOperationsPlugin(TaskRunnerPlugin):
    """Example Git operations plugin."""

    def get_info(self) -> PluginInfo:
        return PluginInfo(
            name="git_operations",
            version="1.0.0",
            description="Git repository operations",
            author="AiCan Framework",
            dependencies=["shell_command"],
            capabilities=["git", "version_control", "repository"],
            security_level=SecurityLevel.INTERNAL,
        )

    def _do_initialize(self, config: Dict[str, Any]) -> None:
        """Initialize Git operations plugin."""
        self.add_capability("git")
        self.add_capability("version_control")
        self.add_capability("repository")

        self._git_path = config.get("git_path", "git")
        self._default_branch = config.get("default_branch", "main")

    async def execute(self, context: TaskContext) -> TaskResult:
        """Execute Git operation."""
        operation = context.parameters.get("operation")
        if not operation:
            return TaskResult(
                task_id=context.task_id,
                status=TaskStatus.FAILED,
                error="No Git operation specified",
            )

        # Map operations to Git commands
        git_commands = {
            "status": "git status --porcelain",
            "pull": f"git pull origin {self._default_branch}",
            "push": f"git push origin {self._default_branch}",
            "commit": 'git commit -m "{message}"',
            "add": "git add {files}",
            "clone": "git clone {url} {destination}",
        }

        command_template = git_commands.get(operation)
        if not command_template:
            return TaskResult(
                task_id=context.task_id,
                status=TaskStatus.FAILED,
                error=f"Unsupported Git operation: {operation}",
            )

        # Format command with parameters
        try:
            command = command_template.format(**context.parameters)
        except KeyError as e:
            return TaskResult(
                task_id=context.task_id,
                status=TaskStatus.FAILED,
                error=f"Missing required parameter: {e}",
            )

        # Execute Git command using shell
        shell_context = TaskContext(
            task_id=f"{context.task_id}_git",
            name="shell",
            parameters={"command": command},
            environment=context.environment,
            security_level=context.security_level,
            timeout=context.timeout,
        )

        # This would normally use the shell command plugin
        # For demonstration, we'll simulate the execution
        return TaskResult(
            task_id=context.task_id,
            status=TaskStatus.COMPLETED,
            output=f"Git {operation} completed",
            metadata={"operation": operation, "command": command},
        )

    def validate(self, context: TaskContext) -> bool:
        """Validate Git operation context."""
        return "operation" in context.parameters
