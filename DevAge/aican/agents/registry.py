"""
Central Agent Registry (optimized)

P1 Optimization: Prioritize specialized SalesPipelineRegistry (O(1) lookups)
for monetization agents (H59, H60, H64, H65) before falling back to any
legacy/monolithic registry logic.
"""
from __future__ import annotations

from typing import Dict, Any, Optional

try:
    from .core.sales_pipeline_registry import SalesPipelineRegistry
except Exception as import_exc:  # Defensive: allow module load even if core not present
    SalesPipelineRegistry = None  # type: ignore
    _import_error: Optional[Exception] = import_exc
else:
    _import_error = None


_SALES_PIPELINE_REGISTRY: Optional[SalesPipelineRegistry] = (
    SalesPipelineRegistry() if SalesPipelineRegistry is not None else None
)

# Placeholder for legacy registry reference. In a future integration, wire to the
# actual monolithic registry or provider mechanism. None indicates "not configured".
_LEGACY_REGISTRY: Optional[Dict[str, Dict[str, Any]]] = None

# Aliases: normalize various historical IDs to current canonical forms
_ALIAS_TO_CANONICAL: Dict[str, str] = {
    "H64_FACEBOOK_AGENT": "H64_FB_AGENT",
    "H65_INSTAGRAM_AGENT": "H65_IG_AGENT",
}

# Simple in-process counters for observability (unit-testable)
_FAST_PATH_HITS: int = 0
_FALLBACK_HITS: int = 0

def _normalize_agent_id(agent_id: str) -> str:
    upper = agent_id.upper()
    return _ALIAS_TO_CANONICAL.get(upper, upper)


def set_legacy_registry(registry: Optional[Dict[str, Dict[str, Any]]]) -> None:
    """
    Configure the legacy/monolithic registry mapping.
    Intended for integration wiring and unit testing.
    """
    global _LEGACY_REGISTRY
    _LEGACY_REGISTRY = registry


def clear_legacy_registry() -> None:
    """
    Clear the legacy registry reference (restores to 'not configured').
    """
    set_legacy_registry(None)


def get_agent_metadata(agent_id: str) -> Optional[Dict[str, Any]]:
    """
    Optimized agent metadata lookup function.
    1) Fast path: Check specialized SalesPipelineRegistry first (O(1)).
    2) Fallback path: Consult legacy/monolithic registry (if configured).
    """
    global _FAST_PATH_HITS, _FALLBACK_HITS
    if not agent_id:
        return None

    normalized_id = _normalize_agent_id(agent_id)

    # 1. P1 Optimization: specialized registry FIRST (constant time)
    if _SALES_PIPELINE_REGISTRY is not None:
        monetization_meta = _SALES_PIPELINE_REGISTRY.lookup(normalized_id)
        if monetization_meta:
            _FAST_PATH_HITS += 1
            return monetization_meta

    # 2. Fallback: legacy/monolithic registry (if present)
    if _LEGACY_REGISTRY is not None:
        meta = _LEGACY_REGISTRY.get(normalized_id) or _LEGACY_REGISTRY.get(agent_id)
        if meta is not None:
            _FALLBACK_HITS += 1
        return meta

    # Not found
    return None


def get_registry_counters() -> Dict[str, int]:
    return {"fast_path_hits": _FAST_PATH_HITS, "fallback_hits": _FALLBACK_HITS}


def reset_registry_counters() -> None:
    global _FAST_PATH_HITS, _FALLBACK_HITS
    _FAST_PATH_HITS = 0
    _FALLBACK_HITS = 0


__all__ = ["get_agent_metadata", "set_legacy_registry", "clear_legacy_registry", "get_registry_counters", "reset_registry_counters"]


