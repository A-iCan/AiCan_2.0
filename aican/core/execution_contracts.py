# -*- coding: utf-8 -*-
"""
Execution contracts & guards for honest agent runs.
- Normalize arbitrary 'state' shapes
- Enforce behavioral validation (min runtime, required fields)
- Never convert exceptions into success
"""
import asyncio
import time
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, Optional, Tuple


@dataclass
class AgentState:
    task: str
    context: Dict[str, Any] = field(default_factory=dict)
    artifacts: Dict[str, Any] = field(default_factory=dict)


def _coalesce(d: Dict[str, Any], *keys, default=None):
    for k in keys:
        if isinstance(d, dict) and k in d:
            return d[k]
    return default


def normalize_state(state_like: Any) -> AgentState:
    """Accepts dict, object-with-attrs, or None -> AgentState."""
    if state_like is None:
        return AgentState(task="auto")

    if not isinstance(state_like, dict):
        # Best-effort attribute read
        maybe = {
            k: getattr(state_like, k)
            for k in ("task", "context", "artifacts")
            if hasattr(state_like, k)
        }
    else:
        maybe = dict(state_like)

    task = _coalesce(maybe, "task", "action", "op", default="auto")
    ctx = _coalesce(maybe, "context", "config", "params", default={}) or {}
    arts = _coalesce(maybe, "artifacts", "files", default={}) or {}

    # Some agents used plural 'tasks' lists or job payloads
    if (
        task == "auto"
        and "tasks" in maybe
        and isinstance(maybe["tasks"], (list, tuple))
        and maybe["tasks"]
    ):
        task = str(maybe["tasks"][0])

    return AgentState(task=str(task), context=ctx, artifacts=arts)


class ExecutionError(RuntimeError):
    pass


def require_keys(result: Dict[str, Any], required: Tuple[str, ...]):
    missing = [k for k in required if k not in result]
    if missing:
        raise ExecutionError(f"Missing required keys in result: {missing}")


async def _maybe_await(x):
    if asyncio.iscoroutine(x):
        return await x
    return x


async def run_guarded(
    fn,
    state_like: Any,
    *,
    min_runtime_ms: int = 120,
    required_keys=("success", "result"),
) -> Dict[str, Any]:
    """
    Execute agent's callable (fn) with normalized state.
    - NEVER converts exceptions to success.
    - Enforces min runtime to catch no-op/fake runs.
    """
    state = normalize_state(state_like)
    t0 = time.perf_counter()
    try:
        # Create extended dict with compatibility fields for legacy agents
        state_dict = state.__dict__.copy()
        # Add 'tasks' list format that many agents expect
        if "tasks" not in state_dict:
            state_dict["tasks"] = [{"description": state.task, "type": "generic"}]
        # Ensure artifacts is always a dict
        if not state_dict.get("artifacts"):
            state_dict["artifacts"] = {}

        out = await _maybe_await(
            fn(state_dict)
        )  # most agents expect dict with 'tasks' list
    except Exception as e:
        dt = int((time.perf_counter() - t0) * 1000)
        return {
            "success": False,
            "error": f"{type(e).__name__}: {e}",
            "duration_ms": dt,
            "result": {},
            "state_used": asdict(state),
        }

    dt = int((time.perf_counter() - t0) * 1000)

    if not isinstance(out, dict):
        return {
            "success": False,
            "error": "Non-dict result",
            "duration_ms": dt,
            "result": {"raw": out},
            "state_used": asdict(state),
        }

    try:
        require_keys(out, required_keys)
    except ExecutionError as e:
        out.setdefault("success", False)
        out.setdefault("error", str(e))

    # Enforce behavior (not just structure)
    out["duration_ms"] = dt
    out["state_used"] = asdict(state)
    if out.get("success") and dt < min_runtime_ms:
        # suspiciously fast -> likely no-op
        out["success"] = False
        out["error"] = f"Runtime {dt}ms below minimum {min_runtime_ms}ms"

    return out
