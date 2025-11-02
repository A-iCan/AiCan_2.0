"""
Prometheus Pushgateway Integration for Agents
Allows agents in any process to push metrics to centralized gateway
"""

from prometheus_client import CollectorRegistry, push_to_gateway, Histogram, Counter, Gauge
import socket
import time
from functools import wraps


class PushgatewayMetricsMixin:
    """
    Mixin to push agent metrics to Prometheus Pushgateway.
    Use instead of PrometheusMetricsMixin for async/batch agents.
    """
    
    def init_pushgateway_metrics(self, agent_name: str, pushgateway_url: str = 'localhost:9091'):
        """Initialize metrics with pushgateway"""
        self.agent_name = agent_name
        self.pushgateway_url = pushgateway_url
        self.registry = CollectorRegistry()
        
        # Create metrics in dedicated registry
        self.execution_histogram = Histogram(
            f'{agent_name}_execution_seconds',
            f'Task execution time for {agent_name}',
            registry=self.registry,
            buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0]
        )
        
        self.task_counter = Counter(
            f'{agent_name}_tasks_total',
            f'Total tasks completed by {agent_name}',
            ['status'],
            registry=self.registry
        )
        
        self.error_counter = Counter(
            f'{agent_name}_errors_total',
            f'Total errors by {agent_name}',
            ['error_type'],
            registry=self.registry
        )
        
        self.active_gauge = Gauge(
            f'{agent_name}_active',
            f'Agent currently active (1=yes, 0=no)',
            registry=self.registry
        )
        
        self.last_execution_gauge = Gauge(
            f'{agent_name}_last_execution_timestamp',
            f'Unix timestamp of last execution',
            registry=self.registry
        )
    
    def push_metrics(self):
        """Push current metrics to pushgateway"""
        try:
            push_to_gateway(
                self.pushgateway_url,
                job=f'agent_{self.agent_name}',
                registry=self.registry,
                grouping_key={'instance': socket.gethostname()}
            )
            return True
        except Exception as e:
            print(f"⚠️  Failed to push metrics: {e}")
            return False
    
    def track_execution_with_push(self, func):
        """Decorator to track execution and push metrics"""
        @wraps(func)
        async def wrapper(*args, **kwargs):
            self.active_gauge.set(1)
            start_time = time.time()
            
            try:
                result = await func(*args, **kwargs)
                
                # Record success
                duration = time.time() - start_time
                self.execution_histogram.observe(duration)
                self.task_counter.labels(status='success').inc()
                self.last_execution_gauge.set(time.time())
                
                # Push to gateway
                self.push_metrics()
                
                return result
                
            except Exception as e:
                # Record error
                duration = time.time() - start_time
                self.execution_histogram.observe(duration)
                self.task_counter.labels(status='error').inc()
                self.error_counter.labels(error_type=type(e).__name__).inc()
                self.last_execution_gauge.set(time.time())
                
                # Push to gateway
                self.push_metrics()
                
                raise
            
            finally:
                self.active_gauge.set(0)
                # Final push
                self.push_metrics()
        
        return wrapper

