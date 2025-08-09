from __future__ import annotations
from prometheus_client import Counter, Histogram, Gauge, CollectorRegistry, start_http_server
from typing import Optional, Dict, Any
import time
import functools


# Global metrics registry
REGISTRY = CollectorRegistry()

# Core metrics for agent workflows
TOKENS = Counter(
    "aican_tokens_total", 
    "Total tokens used", 
    ["direction", "model", "agent"], 
    registry=REGISTRY
)

COST = Counter(
    "aican_cost_usd_total", 
    "Total cost in USD", 
    ["model", "provider", "agent"], 
    registry=REGISTRY
)

STEP_LATENCY = Histogram(
    "aican_step_latency_seconds", 
    "Step execution latency in seconds", 
    ["step_name", "workflow_id", "status"],
    registry=REGISTRY
)

WORKFLOW_LATENCY = Histogram(
    "aican_workflow_latency_seconds",
    "Workflow execution latency in seconds", 
    ["workflow_id", "status"],
    registry=REGISTRY
)

AGENT_REQUESTS = Counter(
    "aican_agent_requests_total",
    "Total agent requests",
    ["agent_name", "status"],
    registry=REGISTRY
)

TOOL_EXECUTIONS = Counter(
    "aican_tool_executions_total",
    "Total tool executions",
    ["tool_name", "status"],
    registry=REGISTRY
)

PROVIDER_REQUESTS = Counter(
    "aican_provider_requests_total",
    "Total provider requests",
    ["provider", "model", "status"],
    registry=REGISTRY
)

RETRY_ATTEMPTS = Counter(
    "aican_retry_attempts_total",
    "Total retry attempts",
    ["component", "reason"],
    registry=REGISTRY
)

CHECKPOINT_OPERATIONS = Counter(
    "aican_checkpoint_operations_total",
    "Total checkpoint operations",
    ["operation", "status"],
    registry=REGISTRY
)

BUDGET_USAGE = Gauge(
    "aican_budget_usage_ratio",
    "Budget usage as ratio (0-1)",
    ["budget_type", "agent"],
    registry=REGISTRY
)

ACTIVE_WORKFLOWS = Gauge(
    "aican_active_workflows",
    "Number of currently active workflows",
    registry=REGISTRY
)

ACTIVE_AGENTS = Gauge(
    "aican_active_agents",
    "Number of currently active agents",
    registry=REGISTRY
)


class MetricsCollector:
    """Helper class for collecting and recording metrics."""
    
    def __init__(self, registry: CollectorRegistry = REGISTRY):
        self.registry = registry
    
    def record_token_usage(self, direction: str, model: str, agent: str, count: int):
        """Record token usage."""
        TOKENS.labels(direction=direction, model=model, agent=agent).inc(count)
    
    def record_cost(self, model: str, provider: str, agent: str, cost_usd: float):
        """Record cost in USD."""
        COST.labels(model=model, provider=provider, agent=agent).inc(cost_usd)
    
    def record_step_latency(self, step_name: str, workflow_id: str, status: str, duration: float):
        """Record step execution latency."""
        STEP_LATENCY.labels(step_name=step_name, workflow_id=workflow_id, status=status).observe(duration)
    
    def record_workflow_latency(self, workflow_id: str, status: str, duration: float):
        """Record workflow execution latency."""
        WORKFLOW_LATENCY.labels(workflow_id=workflow_id, status=status).observe(duration)
    
    def record_agent_request(self, agent_name: str, status: str):
        """Record agent request."""
        AGENT_REQUESTS.labels(agent_name=agent_name, status=status).inc()
    
    def record_tool_execution(self, tool_name: str, status: str):
        """Record tool execution."""
        TOOL_EXECUTIONS.labels(tool_name=tool_name, status=status).inc()
    
    def record_provider_request(self, provider: str, model: str, status: str):
        """Record provider request."""
        PROVIDER_REQUESTS.labels(provider=provider, model=model, status=status).inc()
    
    def record_retry_attempt(self, component: str, reason: str):
        """Record retry attempt."""
        RETRY_ATTEMPTS.labels(component=component, reason=reason).inc()
    
    def record_checkpoint_operation(self, operation: str, status: str):
        """Record checkpoint operation."""
        CHECKPOINT_OPERATIONS.labels(operation=operation, status=status).inc()
    
    def set_budget_usage(self, budget_type: str, agent: str, ratio: float):
        """Set budget usage ratio (0-1)."""
        BUDGET_USAGE.labels(budget_type=budget_type, agent=agent).set(ratio)
    
    def set_active_workflows(self, count: int):
        """Set number of active workflows."""
        ACTIVE_WORKFLOWS.set(count)
    
    def set_active_agents(self, count: int):
        """Set number of active agents."""
        ACTIVE_AGENTS.set(count)


# Global metrics collector instance
metrics = MetricsCollector()


# Decorators for automatic metrics collection

def measure_step_latency(step_name: str, workflow_id: str = "unknown"):
    """Decorator to measure step execution latency."""
    def decorator(func):
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            start_time = time.time()
            status = "success"
            try:
                result = await func(*args, **kwargs)
                return result
            except Exception as e:
                status = "error"
                raise
            finally:
                duration = time.time() - start_time
                metrics.record_step_latency(step_name, workflow_id, status, duration)
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            start_time = time.time()
            status = "success"
            try:
                result = func(*args, **kwargs)
                return result
            except Exception as e:
                status = "error"
                raise
            finally:
                duration = time.time() - start_time
                metrics.record_step_latency(step_name, workflow_id, status, duration)
        
        # Return appropriate wrapper based on function type
        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def measure_agent_requests(agent_name: str):
    """Decorator to measure agent requests."""
    def decorator(func):
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            status = "success"
            try:
                result = await func(*args, **kwargs)
                return result
            except Exception as e:
                status = "error"
                raise
            finally:
                metrics.record_agent_request(agent_name, status)
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            status = "success"
            try:
                result = func(*args, **kwargs)
                return result
            except Exception as e:
                status = "error"
                raise
            finally:
                metrics.record_agent_request(agent_name, status)
        
        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def measure_tool_executions(tool_name: str):
    """Decorator to measure tool executions."""
    def decorator(func):
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            status = "success"
            try:
                result = await func(*args, **kwargs)
                return result
            except Exception as e:
                status = "error"
                raise
            finally:
                metrics.record_tool_execution(tool_name, status)
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            status = "success"
            try:
                result = func(*args, **kwargs)
                return result
            except Exception as e:
                status = "error"
                raise
            finally:
                metrics.record_tool_execution(tool_name, status)
        
        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


def start_metrics_server(port: int = 9090, registry: CollectorRegistry = REGISTRY):
    """Start Prometheus metrics server."""
    start_http_server(port, registry=registry)
    return f"Metrics server started on port {port}"


# Context manager for tracking workflow metrics

class WorkflowMetricsContext:
    """Context manager for tracking workflow-level metrics."""
    
    def __init__(self, workflow_id: str):
        self.workflow_id = workflow_id
        self.start_time = None
    
    def __enter__(self):
        self.start_time = time.time()
        metrics.set_active_workflows(ACTIVE_WORKFLOWS._value._value + 1)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.start_time:
            duration = time.time() - self.start_time
            status = "error" if exc_type else "success"
            metrics.record_workflow_latency(self.workflow_id, status, duration)
        
        metrics.set_active_workflows(max(0, ACTIVE_WORKFLOWS._value._value - 1))


# Example usage
if __name__ == "__main__":
    # Start metrics server for testing
    print(start_metrics_server(9091))
    
    # Record some test metrics
    metrics.record_token_usage("input", "gpt-4", "test-agent", 100)
    metrics.record_cost("gpt-4", "openai", "test-agent", 0.002)
    metrics.record_step_latency("test-step", "test-workflow", "success", 1.5)
    
    print("Test metrics recorded. Check http://localhost:9091/metrics")