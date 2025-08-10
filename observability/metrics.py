from __future__ import annotations
from prometheus_client import Counter, Histogram, Gauge, start_http_server
import time
import functools
from typing import Callable, Any


# Core metrics
TOKENS = Counter("aican_tokens_total", "Tokens used", ["direction", "model"])
COST = Counter("aican_cost_usd_total", "Cost in USD", ["model"])
STEP_LATENCY = Histogram("aican_step_latency_seconds", "Step latency", ["step"])
PROVIDER_ERRORS = Counter("aican_provider_errors_total", "Provider errors", ["type", "model"])
SUCCESS = Counter("aican_success_total", "Success count", ["kind"])
ACTIVE_AGENTS = Gauge("aican_active_agents", "Number of active agents")
WORKFLOW_STATUS = Counter("aican_workflow_total", "Workflow executions", ["status"])

# Agent metrics
AGENT_INVOCATIONS = Counter("aican_agent_invocations_total", "Agent invocations", ["agent_type"])
AGENT_ERRORS = Counter("aican_agent_errors_total", "Agent errors", ["agent_type", "error_type"])
AGENT_DURATION = Histogram("aican_agent_duration_seconds", "Agent execution time", ["agent_type"])

# Tool metrics
TOOL_INVOCATIONS = Counter("aican_tool_invocations_total", "Tool invocations", ["tool_name"])
TOOL_ERRORS = Counter("aican_tool_errors_total", "Tool errors", ["tool_name"])
TOOL_DURATION = Histogram("aican_tool_duration_seconds", "Tool execution time", ["tool_name"])


def track_tokens(direction: str, model: str, count: int) -> None:
    """Track token usage."""
    TOKENS.labels(direction=direction, model=model).inc(count)


def track_cost(model: str, cost: float) -> None:
    """Track cost in USD."""
    COST.labels(model=model).inc(cost)


def track_step(step: str) -> Callable:
    """Decorator to track step latency."""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                duration = time.time() - start_time
                STEP_LATENCY.labels(step=step).observe(duration)
        return wrapper
    return decorator


def track_agent_execution(agent_type: str) -> Callable:
    """Decorator to track agent execution metrics."""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            AGENT_INVOCATIONS.labels(agent_type=agent_type).inc()
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                return result
            except Exception as e:
                AGENT_ERRORS.labels(
                    agent_type=agent_type,
                    error_type=type(e).__name__
                ).inc()
                raise
            finally:
                duration = time.time() - start_time
                AGENT_DURATION.labels(agent_type=agent_type).observe(duration)
        
        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            AGENT_INVOCATIONS.labels(agent_type=agent_type).inc()
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                return result
            except Exception as e:
                AGENT_ERRORS.labels(
                    agent_type=agent_type,
                    error_type=type(e).__name__
                ).inc()
                raise
            finally:
                duration = time.time() - start_time
                AGENT_DURATION.labels(agent_type=agent_type).observe(duration)
        
        # Return async wrapper if the function is a coroutine
        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper
    return decorator


def track_tool_execution(tool_name: str) -> Callable:
    """Decorator to track tool execution metrics."""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            TOOL_INVOCATIONS.labels(tool_name=tool_name).inc()
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                return result
            except Exception as e:
                TOOL_ERRORS.labels(tool_name=tool_name).inc()
                raise
            finally:
                duration = time.time() - start_time
                TOOL_DURATION.labels(tool_name=tool_name).observe(duration)
        
        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            TOOL_INVOCATIONS.labels(tool_name=tool_name).inc()
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                return result
            except Exception as e:
                TOOL_ERRORS.labels(tool_name=tool_name).inc()
                raise
            finally:
                duration = time.time() - start_time
                TOOL_DURATION.labels(tool_name=tool_name).observe(duration)
        
        # Return async wrapper if the function is a coroutine
        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper
    return decorator


def start_metrics_server(port: int = 8000) -> None:
    """Start Prometheus metrics server."""
    start_http_server(port)