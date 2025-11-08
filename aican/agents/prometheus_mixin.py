"""
Prometheus Instrumentation Mixin for AiCan Agents
CU1 Phase 2 Task: R1.1 - Agent Instrumentation

This mixin adds Prometheus metrics to any agent with zero breaking changes.
Simply inherit from PrometheusMetricsMixin to enable metrics collection.

Usage:
    from aican.agents.prometheus_mixin import PrometheusMetricsMixin
    
    class MyAgent(PrometheusMetricsMixin, BaseSpecializedAgent):
        def __init__(self, agent_id):
            super().__init__(agent_id=agent_id)
            self.init_metrics(agent_name="my_agent")
"""

import time
from contextlib import contextmanager
from functools import wraps
from typing import Callable, Optional

try:
    from prometheus_client import Counter, Gauge, Histogram, Summary
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False


class PrometheusMetricsMixin:
    """
    Mixin to add Prometheus metrics to any agent.
    
    Metrics collected:
    - execution_seconds: Time spent executing tasks
    - task_total: Total tasks completed
    - error_total: Total errors encountered
    - active_tasks: Currently executing tasks
    """
    
    def init_metrics(self, agent_name: str, port: int = 9104):
        """
        Initialize Prometheus metrics for this agent.
        
        Args:
            agent_name: Unique name for this agent (e.g., "research_agent")
            port: Metrics exporter port (default: 9104)
        """
        self.agent_name = agent_name
        self._metrics_enabled = PROMETHEUS_AVAILABLE
        
        if not self._metrics_enabled:
            return
        
        # Execution time histogram
        self.execution_histogram = Histogram(
            f'{agent_name}_execution_seconds',
            f'Time spent executing tasks in {agent_name}',
            buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0, 60.0]
        )
        
        # Task counter
        self.task_counter = Counter(
            f'{agent_name}_tasks_total',
            f'Total tasks completed by {agent_name}',
            ['status']  # status: success, error, timeout
        )
        
        # Error counter
        self.error_counter = Counter(
            f'{agent_name}_errors_total',
            f'Total errors encountered by {agent_name}',
            ['error_type']
        )
        
        # Active tasks gauge
        self.active_tasks_gauge = Gauge(
            f'{agent_name}_active_tasks',
            f'Currently executing tasks in {agent_name}'
        )
        
        # Token usage (if applicable)
        self.token_counter = Counter(
            f'{agent_name}_tokens_total',
            f'Total tokens used by {agent_name}',
            ['token_type']  # input, output
        )
    
    @contextmanager
    def track_execution(self, task_name: str = "task"):
        """
        Context manager to track task execution time and status.
        
        Usage:
            with self.track_execution("my_task"):
                # do work
                pass
        """
        if not self._metrics_enabled:
            yield
            return
        
        start_time = time.time()
        self.active_tasks_gauge.inc()
        
        try:
            yield
            # Success
            duration = time.time() - start_time
            self.execution_histogram.observe(duration)
            self.task_counter.labels(status='success').inc()
        except Exception as e:
            # Error
            duration = time.time() - start_time
            self.execution_histogram.observe(duration)
            self.task_counter.labels(status='error').inc()
            self.error_counter.labels(error_type=type(e).__name__).inc()
            raise
        finally:
            self.active_tasks_gauge.dec()
    
    def track_tokens(self, input_tokens: int = 0, output_tokens: int = 0):
        """Track token usage for LLM calls."""
        if not self._metrics_enabled:
            return
        
        if input_tokens > 0:
            self.token_counter.labels(token_type='input').inc(input_tokens)
        if output_tokens > 0:
            self.token_counter.labels(token_type='output').inc(output_tokens)
    
    def record_error(self, error: Exception, context: str = ""):
        """Record an error occurrence."""
        if not self._metrics_enabled:
            return
        
        error_type = type(error).__name__
        self.error_counter.labels(error_type=error_type).inc()


def track_method(func: Callable) -> Callable:
    """
    Decorator to automatically track method execution.
    
    Usage:
        @track_method
        async def execute_task(self, task):
            # method code
            pass
    """
    @wraps(func)
    async def async_wrapper(self, *args, **kwargs):
        if hasattr(self, 'track_execution'):
            with self.track_execution(func.__name__):
                return await func(self, *args, **kwargs)
        return await func(self, *args, **kwargs)
    
    @wraps(func)
    def sync_wrapper(self, *args, **kwargs):
        if hasattr(self, 'track_execution'):
            with self.track_execution(func.__name__):
                return func(self, *args, **kwargs)
        return func(self, *args, **kwargs)
    
    # Return appropriate wrapper based on function type
    import asyncio
    if asyncio.iscoroutinefunction(func):
        return async_wrapper
    return sync_wrapper

