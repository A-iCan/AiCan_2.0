"""
Framework Interfaces - SOLID Principle Implementation
====================================================

Following Interface Segregation Principle (ISP) - many specific interfaces over one general-purpose interface.
All interfaces are designed for dependency inversion and clean architecture patterns.
"""

import asyncio
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, Protocol, Union


class TaskStatus(Enum):
    """Task execution status enumeration."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class SecurityLevel(Enum):
    """Security clearance levels for RBAC."""

    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"


@dataclass
class TaskContext:
    """Context object passed to task runners."""

    task_id: str
    name: str
    parameters: Dict[str, Any]
    environment: Dict[str, str]
    security_level: SecurityLevel
    timeout: Optional[int] = None
    retry_count: int = 0


@dataclass
class TaskResult:
    """Result object returned by task runners."""

    task_id: str
    status: TaskStatus
    output: Optional[str] = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = None
    execution_time: float = 0.0


@dataclass
class PluginInfo:
    """Plugin metadata information."""

    name: str
    version: str
    description: str
    author: str
    dependencies: List[str]
    capabilities: List[str]
    security_level: SecurityLevel


# Core Interfaces Following SOLID Principles


class ITaskRunner(Protocol):
    """
    Interface for task execution engines.
    Single Responsibility: Execute tasks with specific parameters.
    """

    @abstractmethod
    async def execute(self, context: TaskContext) -> TaskResult:
        """Execute a task with given context."""
        pass

    @abstractmethod
    def validate(self, context: TaskContext) -> bool:
        """Validate task can be executed with given context."""
        pass

    @abstractmethod
    def get_capabilities(self) -> List[str]:
        """Return list of task capabilities."""
        pass


class IConfiguration(Protocol):
    """
    Interface for configuration management.
    Single Responsibility: Manage application configuration.
    """

    @abstractmethod
    def load(self, source: str) -> Dict[str, Any]:
        """Load configuration from source."""
        pass

    @abstractmethod
    def validate(self, config: Dict[str, Any]) -> bool:
        """Validate configuration against schema."""
        pass

    @abstractmethod
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by key."""
        pass

    @abstractmethod
    def set(self, key: str, value: Any) -> None:
        """Set configuration value."""
        pass


class ISecurityProvider(Protocol):
    """
    Interface for security and authentication.
    Single Responsibility: Handle authentication and authorization.
    """

    @abstractmethod
    def authenticate(self, credentials: Dict[str, Any]) -> bool:
        """Authenticate user with provided credentials."""
        pass

    @abstractmethod
    def authorize(self, user_id: str, resource: str, action: str) -> bool:
        """Authorize user action on resource."""
        pass

    @abstractmethod
    def get_security_level(self, user_id: str) -> SecurityLevel:
        """Get user's security clearance level."""
        pass

    @abstractmethod
    def audit_log(self, user_id: str, action: str, resource: str) -> None:
        """Log security event for auditing."""
        pass


class IPlugin(Protocol):
    """
    Interface for framework plugins.
    Single Responsibility: Extend framework functionality.
    """

    @abstractmethod
    def initialize(self, config: Dict[str, Any]) -> None:
        """Initialize plugin with configuration."""
        pass

    @abstractmethod
    def get_info(self) -> PluginInfo:
        """Return plugin metadata."""
        pass

    @abstractmethod
    def health_check(self) -> bool:
        """Check plugin health status."""
        pass

    @abstractmethod
    def shutdown(self) -> None:
        """Gracefully shutdown plugin."""
        pass


class IPluginLoader(Protocol):
    """
    Interface for plugin loading and management.
    Single Responsibility: Load and manage plugins.
    """

    @abstractmethod
    def discover_plugins(self, directory: str) -> List[str]:
        """Discover available plugins in directory."""
        pass

    @abstractmethod
    def load_plugin(self, plugin_path: str) -> IPlugin:
        """Load plugin from path."""
        pass

    @abstractmethod
    def validate_plugin(self, plugin: IPlugin) -> bool:
        """Validate plugin integrity and compatibility."""
        pass


class IEventBus(Protocol):
    """
    Interface for event-driven communication.
    Single Responsibility: Handle inter-component events.
    """

    @abstractmethod
    def subscribe(self, event_type: str, handler: callable) -> str:
        """Subscribe to event type with handler."""
        pass

    @abstractmethod
    def unsubscribe(self, subscription_id: str) -> None:
        """Unsubscribe from event."""
        pass

    @abstractmethod
    async def publish(self, event_type: str, data: Dict[str, Any]) -> None:
        """Publish event with data."""
        pass


class IPerformanceMonitor(Protocol):
    """
    Interface for performance monitoring.
    Single Responsibility: Monitor and report performance metrics.
    """

    @abstractmethod
    def start_measurement(self, metric_name: str) -> str:
        """Start performance measurement."""
        pass

    @abstractmethod
    def end_measurement(self, measurement_id: str) -> float:
        """End measurement and return duration."""
        pass

    @abstractmethod
    def record_metric(self, name: str, value: float, tags: Dict[str, str]) -> None:
        """Record custom metric."""
        pass

    @abstractmethod
    def get_metrics(self) -> Dict[str, Any]:
        """Get current metrics snapshot."""
        pass


class ICacheProvider(Protocol):
    """
    Interface for caching functionality.
    Single Responsibility: Provide caching capabilities.
    """

    @abstractmethod
    def get(self, key: str) -> Optional[Any]:
        """Get cached value by key."""
        pass

    @abstractmethod
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Set cached value with optional TTL."""
        pass

    @abstractmethod
    def delete(self, key: str) -> None:
        """Delete cached value."""
        pass

    @abstractmethod
    def clear(self) -> None:
        """Clear all cached values."""
        pass


class IWorkflowEngine(Protocol):
    """
    Interface for workflow orchestration.
    Single Responsibility: Orchestrate complex multi-step workflows.
    """

    @abstractmethod
    async def execute_workflow(self, workflow_config: Dict[str, Any]) -> TaskResult:
        """Execute workflow from configuration."""
        pass

    @abstractmethod
    def validate_workflow(self, workflow_config: Dict[str, Any]) -> bool:
        """Validate workflow configuration."""
        pass

    @abstractmethod
    def get_workflow_status(self, workflow_id: str) -> TaskStatus:
        """Get current workflow status."""
        pass


# Factory Interfaces for Dependency Injection


class ITaskRunnerFactory(Protocol):
    """Factory interface for creating task runners."""

    @abstractmethod
    def create_runner(self, runner_type: str, config: Dict[str, Any]) -> ITaskRunner:
        """Create task runner of specified type."""
        pass


class IPluginFactory(Protocol):
    """Factory interface for creating plugins."""

    @abstractmethod
    def create_plugin(self, plugin_type: str, config: Dict[str, Any]) -> IPlugin:
        """Create plugin of specified type."""
        pass


class ISecurityFactory(Protocol):
    """Factory interface for security providers."""

    @abstractmethod
    def create_security_provider(
        self, provider_type: str, config: Dict[str, Any]
    ) -> ISecurityProvider:
        """Create security provider of specified type."""
        pass
