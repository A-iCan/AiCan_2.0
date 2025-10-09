#!/usr/bin/env python3
"""
Agent Monitoring Wrapper - Easy integration for existing agents

Usage:
    from monitoring.agent_monitoring_wrapper import MonitoredAgent

    class MyAgent(MonitoredAgent):
        def __init__(self):
            super().__init__(
                agent_name="my_agent",
                prometheus_port=9101
            )

        def run(self):
            while True:
                self.execute_monitored_task(
                    task_id="task_1",
                    task_type="process",
                    func=self.process_data,
                    args=(data,)
                )
"""

import time
import functools
import traceback
from typing import Callable, Any, Optional, Tuple
from pathlib import Path
import sys

# Add monitoring directory to path
sys.path.insert(0, str(Path(__file__).parent))

from aican_monitoring import (
    AgentMonitor,
    create_monitor,
    start_prometheus_endpoint
)


class MonitoredAgent:
    """
    Base class for monitored agents

    Provides automatic monitoring instrumentation:
    - Task execution tracking
    - Heartbeat management
    - System metrics collection
    - Prometheus endpoint
    """

    def __init__(self, agent_name: str, prometheus_port: Optional[int] = None):
        """
        Initialize monitored agent

        Args:
            agent_name: Name of the agent
            prometheus_port: Port for Prometheus endpoint (None = no endpoint)
        """
        self.agent_name = agent_name
        self.monitor = create_monitor(agent_name, prometheus_port)

        # Auto-heartbeat every 30 seconds
        import threading
        self._heartbeat_thread = threading.Thread(
            target=self._auto_heartbeat,
            daemon=True
        )
        self._heartbeat_thread.start()

        # Auto-collect system metrics every 60 seconds
        self._metrics_thread = threading.Thread(
            target=self._auto_system_metrics,
            daemon=True
        )
        self._metrics_thread.start()

    def _auto_heartbeat(self):
        """Auto-update heartbeat"""
        while True:
            try:
                self.monitor.heartbeat()
                time.sleep(30)
            except Exception:
                pass

    def _auto_system_metrics(self):
        """Auto-collect system metrics"""
        while True:
            try:
                self.monitor.collect_system_metrics()
                time.sleep(60)
            except Exception:
                pass

    def execute_monitored_task(
        self,
        task_id: str,
        task_type: str,
        func: Callable,
        args: Tuple = (),
        kwargs: dict = None,
        cost_usd: float = 0.0
    ) -> Any:
        """
        Execute a task with automatic monitoring

        Args:
            task_id: Unique task identifier
            task_type: Type/category of task
            func: Function to execute
            args: Positional arguments
            kwargs: Keyword arguments
            cost_usd: Estimated cost in USD

        Returns:
            Function result
        """
        kwargs = kwargs or {}
        start_time = time.time()
        retry_count = 0
        error_type = None
        success = False
        result = None

        try:
            result = func(*args, **kwargs)
            success = True
        except Exception as e:
            error_type = type(e).__name__
            raise
        finally:
            latency_ms = (time.time() - start_time) * 1000

            self.monitor.record_task(
                task_id=task_id,
                task_type=task_type,
                latency_ms=latency_ms,
                success=success,
                retry_count=retry_count,
                error_type=error_type,
                cost_usd=cost_usd
            )

            # Drift detection on latency
            self.monitor.detect_drift(
                metric_name=f"{task_type}_latency",
                current_value=latency_ms
            )

        return result

    def check_guardrail(
        self,
        guardrail_type: str,
        condition: bool,
        severity: str = "medium",
        details: str = ""
    ):
        """
        Check and record guardrail condition

        Args:
            guardrail_type: Type of guardrail
            condition: True if violation, False if OK
            severity: "low", "medium", "high", "critical"
            details: Additional details
        """
        self.monitor.record_guardrail_check(
            guardrail_type=guardrail_type,
            violation=condition,
            severity=severity,
            details=details
        )

    def get_monitoring_summary(self) -> dict:
        """Get monitoring summary"""
        return self.monitor.get_summary()


def monitored_function(task_type: str = "function", cost_usd: float = 0.0):
    """
    Decorator for automatic function monitoring

    Usage:
        @monitored_function(task_type="api_call", cost_usd=0.001)
        def my_function():
            pass
    """
    def decorator(func: Callable):
        @functools.wraps(func)
        def wrapper(self, *args, **kwargs):
            if not isinstance(self, MonitoredAgent):
                # Not a monitored agent, just execute normally
                return func(self, *args, **kwargs)

            task_id = f"{func.__name__}_{int(time.time() * 1000)}"

            return self.execute_monitored_task(
                task_id=task_id,
                task_type=task_type,
                func=func,
                args=(self, *args),
                kwargs=kwargs,
                cost_usd=cost_usd
            )

        return wrapper

    return decorator


# ============================================================================
# Standalone monitoring for existing scripts
# ============================================================================

class StandaloneMonitor:
    """
    Simple monitoring wrapper for existing scripts without inheritance

    Usage:
        monitor = StandaloneMonitor("my_agent", port=9101)

        with monitor.task("task_1", "process"):
            # Your code here
            result = do_work()
    """

    def __init__(self, agent_name: str, prometheus_port: Optional[int] = None):
        self.monitor = create_monitor(agent_name, prometheus_port)
        self._task_stack = []

    def task(self, task_id: str, task_type: str, cost_usd: float = 0.0):
        """Context manager for task monitoring"""
        return _TaskContext(self.monitor, task_id, task_type, cost_usd)

    def heartbeat(self):
        """Update heartbeat"""
        self.monitor.heartbeat()

    def collect_metrics(self):
        """Collect system metrics"""
        return self.monitor.collect_system_metrics()

    def check_guardrail(self, guardrail_type: str, violation: bool,
                       severity: str = "medium", details: str = ""):
        """Check guardrail"""
        self.monitor.record_guardrail_check(
            guardrail_type, violation, severity, details
        )

    def get_summary(self):
        """Get summary"""
        return self.monitor.get_summary()

    def evaluate_alerts(self):
        """Evaluate alerts"""
        return self.monitor.evaluate_alerts()


class _TaskContext:
    """Context manager for task monitoring"""

    def __init__(self, monitor: AgentMonitor, task_id: str,
                 task_type: str, cost_usd: float):
        self.monitor = monitor
        self.task_id = task_id
        self.task_type = task_type
        self.cost_usd = cost_usd
        self.start_time = None
        self.success = False
        self.error_type = None

    def __enter__(self):
        self.start_time = time.time()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        latency_ms = (time.time() - self.start_time) * 1000

        if exc_type is None:
            self.success = True
        else:
            self.error_type = exc_type.__name__

        self.monitor.record_task(
            task_id=self.task_id,
            task_type=self.task_type,
            latency_ms=latency_ms,
            success=self.success,
            retry_count=0,
            error_type=self.error_type,
            cost_usd=self.cost_usd
        )

        return False  # Don't suppress exceptions


# ============================================================================
# H₀M Protocol Helper
# ============================================================================

class H0MValidator:
    """
    Helper for running H₀M protocol validation experiments

    Usage:
        validator = H0MValidator(monitor)

        # Control group (no monitoring)
        for i in range(100):
            start = time.time()
            do_work()
            validator.record_control((time.time() - start) * 1000)

        # Treatment group (with monitoring)
        for i in range(100):
            with validator.treatment():
                do_work()

        result = validator.validate()
        print(f"Overhead: {result['overhead_percent']:.2f}%")
    """

    def __init__(self, monitor: AgentMonitor):
        self.monitor = monitor

    def record_control(self, latency_ms: float):
        """Record control measurement (without monitoring)"""
        self.monitor.record_control_measurement(latency_ms)

    def treatment(self):
        """Context manager for treatment measurements (with monitoring)"""
        return _TreatmentContext(self.monitor)

    def validate(self):
        """Validate H₀M protocol compliance"""
        return self.monitor.validate_h0m_protocol()


class _TreatmentContext:
    """Context manager for treatment measurements"""

    def __init__(self, monitor: AgentMonitor):
        self.monitor = monitor
        self.start_time = None

    def __enter__(self):
        self.start_time = time.time()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        latency_ms = (time.time() - self.start_time) * 1000
        self.monitor.record_treatment_measurement(latency_ms)
        return False


# ============================================================================
# Example Usage
# ============================================================================

if __name__ == "__main__":
    # Example 1: Inheritance-based monitoring
    class MyAgent(MonitoredAgent):
        def __init__(self):
            super().__init__("example_agent", prometheus_port=9100)

        @monitored_function(task_type="process", cost_usd=0.001)
        def process_data(self, data):
            time.sleep(0.1)
            return f"Processed: {data}"

        def run(self):
            for i in range(10):
                result = self.process_data(f"data_{i}")
                print(result)
                time.sleep(1)

            print("\nSummary:")
            print(self.get_monitoring_summary())

    # Example 2: Standalone monitoring
    def standalone_example():
        monitor = StandaloneMonitor("standalone_agent", prometheus_port=9101)

        for i in range(10):
            with monitor.task(f"task_{i}", "process"):
                time.sleep(0.1)
                print(f"Processed task {i}")

            monitor.heartbeat()

        print("\nSummary:")
        print(monitor.get_summary())

    # Run example
    print("Starting monitored agent example...")
    agent = MyAgent()
    agent.run()
