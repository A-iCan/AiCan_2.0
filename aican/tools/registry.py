"""Lightweight registry for tools (extensible, testable)."""

from typing import Any, Callable, Dict, Type

_REGISTRY: Dict[str, Any] = {}


def register(name: str):
    def _wrap(obj: Any) -> Any:
        _REGISTRY[name] = obj
        return obj

    return _wrap


def create(name: str, **kwargs):
    if name not in _REGISTRY:
        raise KeyError(f"Tool '{name}' not registered")
    obj = _REGISTRY[name]
    return obj(**kwargs) if callable(obj) else obj
