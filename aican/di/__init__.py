"""
Dependency Injection Container for SOLID compliance.

This module provides a simple but effective dependency injection system
that enables loose coupling and testability throughout the AiCan system.
"""

from typing import Any, Dict, Type, TypeVar, Callable, Optional, Protocol
from abc import ABC, abstractmethod
import inspect
import logging

T = TypeVar("T")

logger = logging.getLogger(__name__)


class DependencyResolutionError(Exception):
    """Raised when a dependency cannot be resolved."""

    pass


class LifecycleScope(Protocol):
    """Protocol for dependency lifecycle management."""

    def get_instance(self, key: str, factory: Callable[[], Any]) -> Any:
        """Get instance using the appropriate lifecycle scope."""
        ...


class SingletonScope:
    """Singleton lifecycle scope - one instance per container."""

    def __init__(self):
        self._instances: Dict[str, Any] = {}

    def get_instance(self, key: str, factory: Callable[[], Any]) -> Any:
        """Get singleton instance."""
        if key not in self._instances:
            self._instances[key] = factory()
        return self._instances[key]


class TransientScope:
    """Transient lifecycle scope - new instance every time."""

    def get_instance(self, key: str, factory: Callable[[], Any]) -> Any:
        """Get new instance every time."""
        return factory()


class DIContainer:
    """Simple dependency injection container following SOLID principles."""

    def __init__(self):
        self._registrations: Dict[str, Dict[str, Any]] = {}
        self._singleton_scope = SingletonScope()
        self._transient_scope = TransientScope()

    def register_singleton(self, interface: Type[T], implementation: Type[T], **kwargs) -> None:
        """Register a singleton dependency."""
        self._register(interface, implementation, self._singleton_scope, **kwargs)

    def register_transient(self, interface: Type[T], implementation: Type[T], **kwargs) -> None:
        """Register a transient dependency."""
        self._register(interface, implementation, self._transient_scope, **kwargs)

    def register_instance(self, interface: Type[T], instance: T) -> None:
        """Register a specific instance."""
        key = self._get_key(interface)
        self._registrations[key] = {"type": "instance", "instance": instance}

    def register_factory(
        self, interface: Type[T], factory: Callable[[], T], scope: Optional[LifecycleScope] = None
    ) -> None:
        """Register a factory function."""
        key = self._get_key(interface)
        self._registrations[key] = {
            "type": "factory",
            "factory": factory,
            "scope": scope or self._transient_scope,
        }

    def resolve(self, interface: Type[T]) -> T:
        """Resolve a dependency by interface type."""
        key = self._get_key(interface)

        if key not in self._registrations:
            raise DependencyResolutionError(f"No registration found for {interface}")

        registration = self._registrations[key]

        if registration["type"] == "instance":
            return registration["instance"]

        if registration["type"] == "factory":
            factory = registration["factory"]
            scope = registration["scope"]
            return scope.get_instance(key, factory)

        if registration["type"] == "class":
            implementation = registration["implementation"]
            scope = registration["scope"]
            constructor_kwargs = registration.get("kwargs", {})

            def factory():
                return self._create_instance(implementation, constructor_kwargs)

            return scope.get_instance(key, factory)

        raise DependencyResolutionError(f"Unknown registration type for {interface}")

    def _register(
        self, interface: Type[T], implementation: Type[T], scope: LifecycleScope, **kwargs
    ) -> None:
        """Internal registration method."""
        key = self._get_key(interface)
        self._registrations[key] = {
            "type": "class",
            "interface": interface,
            "implementation": implementation,
            "scope": scope,
            "kwargs": kwargs,
        }

    def _get_key(self, interface: Type[T]) -> str:
        """Generate a unique key for the interface."""
        return f"{interface.__module__}.{interface.__name__}"

    def _create_instance(self, implementation: Type[T], constructor_kwargs: Dict[str, Any]) -> T:
        """Create instance with dependency injection."""
        # Get constructor signature
        init_signature = inspect.signature(implementation.__init__)

        # Prepare constructor arguments
        constructor_args = {}

        for param_name, param in init_signature.parameters.items():
            if param_name == "self":
                continue

            # Check if explicit value provided
            if param_name in constructor_kwargs:
                constructor_args[param_name] = constructor_kwargs[param_name]
                continue

            # Try to resolve from type annotation
            if param.annotation and param.annotation != inspect.Parameter.empty:
                try:
                    resolved_value = self.resolve(param.annotation)
                    constructor_args[param_name] = resolved_value
                except DependencyResolutionError:
                    # If required parameter can't be resolved and no default, fail
                    if param.default == inspect.Parameter.empty:
                        raise DependencyResolutionError(
                            f"Cannot resolve required parameter '{param_name}' "
                            f"of type {param.annotation} for {implementation}"
                        )

        return implementation(**constructor_args)


# Global container instance
_container = DIContainer()


def get_container() -> DIContainer:
    """Get the global dependency injection container."""
    return _container


def register_singleton(interface: Type[T], implementation: Type[T], **kwargs) -> None:
    """Convenience function to register singleton dependency."""
    _container.register_singleton(interface, implementation, **kwargs)


def register_transient(interface: Type[T], implementation: Type[T], **kwargs) -> None:
    """Convenience function to register transient dependency."""
    _container.register_transient(interface, implementation, **kwargs)


def register_instance(interface: Type[T], instance: T) -> None:
    """Convenience function to register instance."""
    _container.register_instance(interface, instance)


def resolve(interface: Type[T]) -> T:
    """Convenience function to resolve dependency."""
    return _container.resolve(interface)
