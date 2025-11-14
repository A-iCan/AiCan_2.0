"""
Golden Signals Monitoring - Google SRE Best Practices

Based on:
- Google SRE Book: Four Golden Signals (Latency, Traffic, Errors, Saturation)
- Prometheus best practices for metrics collection
- Industry standards from AWS CloudWatch, Google Cloud Monitoring

The Four Golden Signals:
1. Latency: How long it takes to serve a request
2. Traffic: How much demand is being placed on the system (throughput)
3. Errors: The rate of requests that fail
4. Saturation: How "full" the service is (resource utilization)

Reference: https://sre.google/sre-book/monitoring-distributed-systems/
"""

import time
import psutil
import structlog
from functools import wraps
from typing import Callable, Any
from prometheus_client import Counter, Histogram, Gauge, start_http_server, generate_latest

log = structlog.get_logger()

# ============================================================================
# GOLDEN SIGNAL 1: LATENCY
# ============================================================================
# Measure: Time to serve a request (separate success from error latency)
# Target: p95 < 300ms, p99 < 1000ms
# ============================================================================

task_latency = Histogram(
    'aican_task_duration_seconds',
    'Task processing latency (golden signal: latency)',
    ['agent_type', 'task_type', 'status'],
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0]  # SRE standard buckets
)

# ============================================================================
# GOLDEN SIGNAL 2: TRAFFIC (Throughput)
# ============================================================================
# Measure: Requests per second, tasks processed
# Target: Baseline throughput with capacity for 2x peak
# ============================================================================

task_counter = Counter(
    'aican_tasks_total',
    'Total tasks processed (golden signal: traffic)',
    ['agent_type', 'task_type', 'status']
)

# ============================================================================
# GOLDEN SIGNAL 3: ERRORS
# ============================================================================
# Measure: Rate of failed requests (both explicit and implicit failures)
# Target: Error rate < 2% for non-critical, < 0.1% for critical
# ============================================================================

error_counter = Counter(
    'aican_errors_total',
    'Total errors by type (golden signal: errors)',
    ['agent_type', 'error_type', 'severity']
)

# ============================================================================
# GOLDEN SIGNAL 4: SATURATION
# ============================================================================
# Measure: Resource utilization (CPU, memory, queue depth)
# Target: CPU < 80%, queue depth < 100, memory < 85%
# ============================================================================

queue_depth = Gauge(
    'aican_queue_depth',
    'Current task queue depth (golden signal: saturation)',
    ['agent_type']
)

cpu_usage = Gauge(
    'aican_cpu_percent',
    'CPU usage percentage (golden signal: saturation)'
)

memory_usage = Gauge(
    'aican_memory_percent',
    'Memory usage percentage (golden signal: saturation)'
)

active_tasks = Gauge(
    'aican_active_tasks',
    'Currently executing tasks (golden signal: saturation)',
    ['agent_type']
)

# ============================================================================
# INSTRUMENTATION DECORATOR
# ============================================================================

def instrument_task(agent_type: str, task_type: str = 'unknown'):
    """
    Decorator to instrument task execution with golden signals

    Usage:
        @instrument_task('master_orchestrator', 'ceo_task')
        async def handle_task(self, task):
            # ... task logic
            return result

    Automatically tracks:
    - Latency (with p50, p95, p99 percentiles)
    - Traffic (tasks per second)
    - Errors (with type classification)
    - Saturation (queue depth, active tasks)
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            start_time = time.time()
            status = 'success'
            error_type = None

            # Increment active tasks (saturation signal)
            active_tasks.labels(agent_type=agent_type).inc()

            try:
                result = await func(*args, **kwargs)

                # Record success
                task_counter.labels(
                    agent_type=agent_type,
                    task_type=task_type,
                    status='success'
                ).inc()

                return result

            except Exception as e:
                status = 'error'
                error_type = type(e).__name__

                # Record error (error signal)
                error_counter.labels(
                    agent_type=agent_type,
                    error_type=error_type,
                    severity='high'
                ).inc()

                task_counter.labels(
                    agent_type=agent_type,
                    task_type=task_type,
                    status='error'
                ).inc()

                log.error(
                    "task_failed",
                    agent_type=agent_type,
                    task_type=task_type,
                    error_type=error_type,
                    error=str(e)
                )

                raise

            finally:
                # Record latency (latency signal)
                duration = time.time() - start_time
                task_latency.labels(
                    agent_type=agent_type,
                    task_type=task_type,
                    status=status
                ).observe(duration)

                # Decrement active tasks
                active_tasks.labels(agent_type=agent_type).dec()

                log.info(
                    "task_completed",
                    agent_type=agent_type,
                    task_type=task_type,
                    duration_seconds=duration,
                    status=status
                )

        return wrapper
    return decorator


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def record_latency(agent_type: str, task_type: str, duration: float, status: str = 'success'):
    """Manually record latency metric"""
    task_latency.labels(
        agent_type=agent_type,
        task_type=task_type,
        status=status
    ).observe(duration)


def record_error(agent_type: str, error_type: str, severity: str = 'high'):
    """Manually record error metric"""
    error_counter.labels(
        agent_type=agent_type,
        error_type=error_type,
        severity=severity
    ).inc()


def record_success(agent_type: str, task_type: str):
    """Manually record successful task completion"""
    task_counter.labels(
        agent_type=agent_type,
        task_type=task_type,
        status='success'
    ).inc()


def update_queue_depth(agent_type: str, depth: int):
    """Update current queue depth (saturation signal)"""
    queue_depth.labels(agent_type=agent_type).set(depth)


def update_saturation():
    """Update system saturation metrics (CPU, memory)"""
    cpu_usage.set(psutil.cpu_percent(interval=0.1))
    memory_usage.set(psutil.virtual_memory().percent)


# ============================================================================
# METRICS SERVER
# ============================================================================

def start_metrics_server(port: int = 8000):
    """
    Start Prometheus metrics HTTP server

    Exposes metrics at: http://localhost:8000/metrics

    Usage:
        from aican.monitoring import start_metrics_server
        start_metrics_server(port=8000)

    Then query with:
        curl http://localhost:8000/metrics

    Or configure Prometheus to scrape:
        - job_name: 'aican'
          static_configs:
            - targets: ['localhost:8000']
    """
    start_http_server(port)
    log.info("prometheus_metrics_server_started", port=port)
    print(f"✅ Prometheus metrics server started on port {port}")
    print(f"📊 View metrics at: http://localhost:{port}/metrics")
    print(f"📈 Golden Signals:")
    print(f"   - Latency:    aican_task_duration_seconds")
    print(f"   - Traffic:    aican_tasks_total")
    print(f"   - Errors:     aican_errors_total")
    print(f"   - Saturation: aican_queue_depth, aican_cpu_percent, aican_memory_percent")


# ============================================================================
# SLO THRESHOLDS (Service Level Objectives)
# ============================================================================

SLO_TARGETS = {
    'latency_p95_ms': 300,      # 95th percentile latency < 300ms
    'latency_p99_ms': 1000,     # 99th percentile latency < 1000ms
    'error_rate_percent': 2.0,   # Error rate < 2%
    'cpu_percent': 80,           # CPU usage < 80%
    'queue_depth': 100,          # Queue depth < 100 tasks
    'memory_percent': 85         # Memory usage < 85%
}


def check_slo_compliance() -> dict:
    """
    Check if current metrics meet SLO targets

    Returns:
        dict: SLO compliance status for each signal
    """
    # Note: This is a simplified check. Production would use
    # Prometheus queries with rate() and histogram_quantile()

    current_cpu = psutil.cpu_percent(interval=1)
    current_memory = psutil.virtual_memory().percent

    return {
        'cpu_compliant': current_cpu < SLO_TARGETS['cpu_percent'],
        'memory_compliant': current_memory < SLO_TARGETS['memory_percent'],
        'current_cpu': current_cpu,
        'current_memory': current_memory,
        'slo_targets': SLO_TARGETS
    }


# ============================================================================
# EXAMPLE PROMETHEUS QUERIES (for Grafana dashboards)
# ============================================================================

EXAMPLE_PROMQL_QUERIES = """
# Golden Signal 1: LATENCY
# P95 latency by agent type
histogram_quantile(0.95, sum(rate(aican_task_duration_seconds_bucket[5m])) by (agent_type, le))

# P99 latency by agent type
histogram_quantile(0.99, sum(rate(aican_task_duration_seconds_bucket[5m])) by (agent_type, le))

# Golden Signal 2: TRAFFIC (Throughput)
# Tasks per second
rate(aican_tasks_total[5m])

# Tasks per second by status
sum(rate(aican_tasks_total[5m])) by (status)

# Golden Signal 3: ERRORS
# Error rate percentage
(sum(rate(aican_tasks_total{status="error"}[5m])) / sum(rate(aican_tasks_total[5m]))) * 100

# Errors by type
sum(rate(aican_errors_total[5m])) by (error_type)

# Golden Signal 4: SATURATION
# Current queue depth
aican_queue_depth

# CPU usage
aican_cpu_percent

# Memory usage
aican_memory_percent

# Active tasks
aican_active_tasks
"""

if __name__ == '__main__':
    # Example: Start metrics server for testing
    print("Starting Prometheus metrics server for AiCan 2.0...")
    print("=" * 70)
    start_metrics_server(port=8000)
    print("=" * 70)
    print("\nPress Ctrl+C to stop")

    # Keep server running
    try:
        import asyncio
        asyncio.get_event_loop().run_forever()
    except KeyboardInterrupt:
        print("\n✅ Metrics server stopped")
