"""Provider registry abstraction for multi-vendor LLM support."""

from typing import Dict, Any, Callable

_REGISTRY: Dict[str, Callable[..., Any]] = {}


def register(name: str):
    def _wrap(factory: Callable[..., Any]):
        _REGISTRY[name] = factory
        return factory

    return _wrap


def create(name: str, **kwargs):
    try:
        return _REGISTRY[name](**kwargs)
    except KeyError:
        raise KeyError(f"Provider '{name}' not registered")
