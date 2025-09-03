"""Utilities for agent registration to avoid registry drift.

Provides a decorator to register agents with keys and aliases. The
central registry (`aican.agents.registry.AGENT_REGISTRY`) can import
`get_decorated_agents()` to merge the decorated entries.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Type

_DECORATED_AGENTS: Dict[str, Type[Any]] = {}


def register_agent(
    key: str, aliases: List[str] | None = None
) -> Callable[[Type[Any]], Type[Any]]:
    """Class decorator to register an agent under a key and optional aliases.

    Example:
        @register_agent("code_expert", aliases=["code_agent", "code_expert_v2"])
        class CodeAgentExpert(BaseSpecializedAgent): ...
    """

    aliases = aliases or []

    def _decorator(cls: Type[Any]) -> Type[Any]:
        # Primary key
        _DECORATED_AGENTS[key] = cls
        # Aliases
        for a in aliases:
            _DECORATED_AGENTS[a] = cls
        # Attach metadata for introspection
        setattr(cls, "__agent_registry_keys__", [key, *aliases])
        return cls

    return _decorator


def get_decorated_agents() -> Dict[str, Type[Any]]:
    """Return the mapping of agents registered via the decorator."""
    return dict(_DECORATED_AGENTS)
