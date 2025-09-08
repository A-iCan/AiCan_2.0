"""
Framework Utilities and Helper Functions
=======================================

Supporting utilities for performance monitoring, caching, event handling,
and other cross-cutting concerns following SOLID principles.
"""

import asyncio
import hashlib
import json
import logging
import pickle
import threading
import time
import uuid
from abc import ABC, abstractmethod
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, TypeVar, Union

from .interfaces import (
    ICacheProvider,
    IEventBus,
    IPerformanceMonitor,
    SecurityLevel,
    TaskContext,
    TaskResult,
    TaskStatus,
)

T = TypeVar("T")


@dataclass
class EventSubscription:
    """Event subscription information."""

    subscription_id: str
    event_type: str
    handler: Callable
    filter_func: Optional[Callable] = None
    once: bool = False


@dataclass
class PerformanceMeasurement:
    """Performance measurement data."""

    measurement_id: str
    metric_name: str
    start_time: float
    end_time: Optional[float] = None
    duration: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class InMemoryEventBus(IEventBus):
    """In-memory event bus implementation with async support."""

    def __init__(self):
        self._subscriptions: Dict[str, List[EventSubscription]] = {}
        self._subscription_lock = threading.RLock()
        self._logger = logging.getLogger(__name__)

    async def subscribe(self, event_type: str, handler: callable) -> str:
        """Subscribe to event type with handler."""
        subscription_id = str(uuid.uuid4())
        subscription = EventSubscription(
            subscription_id=subscription_id, event_type=event_type, handler=handler
        )

        with self._subscription_lock:
            if event_type not in self._subscriptions:
                self._subscriptions[event_type] = []
            self._subscriptions[event_type].append(subscription)

        self._logger.debug(
            f"Subscribed to event '{event_type}' with ID: {subscription_id}"
        )
        return subscription_id

    def unsubscribe(self, subscription_id: str) -> None:
        """Unsubscribe from event."""
        with self._subscription_lock:
            for event_type, subscriptions in self._subscriptions.items():
                self._subscriptions[event_type] = [
                    sub
                    for sub in subscriptions
                    if sub.subscription_id != subscription_id
                ]

        self._logger.debug(f"Unsubscribed: {subscription_id}")

    async def publish(self, event_type: str, data: Dict[str, Any]) -> None:
        """Publish event with data."""
        with self._subscription_lock:
            subscriptions = self._subscriptions.get(event_type, []).copy()

        if not subscriptions:
            self._logger.debug(f"No subscribers for event: {event_type}")
            return

        # Handle subscriptions asynchronously
        tasks = []
        for subscription in subscriptions:
            task = self._handle_subscription(subscription, event_type, data)
            tasks.append(task)

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

        self._logger.debug(
            f"Published event '{event_type}' to {len(subscriptions)} subscribers"
        )

    async def _handle_subscription(
        self, subscription: EventSubscription, event_type: str, data: Dict[str, Any]
    ) -> None:
        """Handle individual subscription."""
        try:
            # Apply filter if present
            if subscription.filter_func and not subscription.filter_func(data):
                return

            # Call handler
            if asyncio.iscoroutinefunction(subscription.handler):
                await subscription.handler(data)
            else:
                subscription.handler(data)

            # Remove one-time subscriptions
            if subscription.once:
                self.unsubscribe(subscription.subscription_id)

        except Exception as e:
            self._logger.error(
                f"Error handling subscription {subscription.subscription_id}: {e}"
            )


class InMemoryPerformanceMonitor(IPerformanceMonitor):
    """In-memory performance monitoring implementation."""

    def __init__(self, max_measurements: int = 10000):
        self._measurements: Dict[str, PerformanceMeasurement] = {}
        self._completed_measurements: List[PerformanceMeasurement] = []
        self._max_measurements = max_measurements
        self._lock = threading.RLock()
        self._logger = logging.getLogger(__name__)

    def start_measurement(self, metric_name: str) -> str:
        """Start performance measurement."""
        measurement_id = str(uuid.uuid4())
        measurement = PerformanceMeasurement(
            measurement_id=measurement_id,
            metric_name=metric_name,
            start_time=time.perf_counter(),
        )

        with self._lock:
            self._measurements[measurement_id] = measurement

        self._logger.debug(
            f"Started measurement '{metric_name}' with ID: {measurement_id}"
        )
        return measurement_id

    def end_measurement(self, measurement_id: str) -> float:
        """End measurement and return duration."""
        with self._lock:
            if measurement_id not in self._measurements:
                self._logger.warning(f"Measurement not found: {measurement_id}")
                return 0.0

            measurement = self._measurements.pop(measurement_id)
            measurement.end_time = time.perf_counter()
            measurement.duration = measurement.end_time - measurement.start_time

            # Store completed measurement
            self._completed_measurements.append(measurement)

            # Cleanup old measurements
            if len(self._completed_measurements) > self._max_measurements:
                self._completed_measurements = self._completed_measurements[
                    -self._max_measurements :
                ]

        self._logger.debug(
            f"Completed measurement '{measurement.metric_name}' "
            f"in {measurement.duration:.4f}s"
        )

        return measurement.duration

    def record_metric(self, name: str, value: float, tags: Dict[str, str]) -> None:
        """Record custom metric."""
        measurement = PerformanceMeasurement(
            measurement_id=str(uuid.uuid4()),
            metric_name=name,
            start_time=time.perf_counter(),
            end_time=time.perf_counter(),
            duration=0.0,
            metadata={"value": value, "tags": tags},
        )

        with self._lock:
            self._completed_measurements.append(measurement)

            # Cleanup old measurements
            if len(self._completed_measurements) > self._max_measurements:
                self._completed_measurements = self._completed_measurements[
                    -self._max_measurements :
                ]

        self._logger.debug(f"Recorded metric '{name}': {value} with tags: {tags}")

    def get_metrics(self) -> Dict[str, Any]:
        """Get current metrics snapshot."""
        with self._lock:
            completed_copy = self._completed_measurements.copy()
            active_count = len(self._measurements)

        # Calculate statistics
        metrics_by_name = {}
        for measurement in completed_copy:
            name = measurement.metric_name
            if name not in metrics_by_name:
                metrics_by_name[name] = {
                    "count": 0,
                    "total_duration": 0.0,
                    "min_duration": float("inf"),
                    "max_duration": 0.0,
                    "avg_duration": 0.0,
                }

            stats = metrics_by_name[name]
            if measurement.duration is not None:
                stats["count"] += 1
                stats["total_duration"] += measurement.duration
                stats["min_duration"] = min(stats["min_duration"], measurement.duration)
                stats["max_duration"] = max(stats["max_duration"], measurement.duration)

        # Calculate averages
        for stats in metrics_by_name.values():
            if stats["count"] > 0:
                stats["avg_duration"] = stats["total_duration"] / stats["count"]
                if stats["min_duration"] == float("inf"):
                    stats["min_duration"] = 0.0

        return {
            "active_measurements": active_count,
            "completed_measurements": len(completed_copy),
            "metrics_by_name": metrics_by_name,
            "timestamp": time.time(),
        }


class InMemoryCacheProvider(ICacheProvider):
    """In-memory cache provider with TTL support."""

    def __init__(self, max_size: int = 1000, default_ttl: int = 3600):
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._max_size = max_size
        self._default_ttl = default_ttl
        self._lock = threading.RLock()
        self._logger = logging.getLogger(__name__)

        # Start cleanup task
        self._cleanup_task = None
        self._start_cleanup()

    def get(self, key: str) -> Optional[Any]:
        """Get cached value by key."""
        with self._lock:
            if key not in self._cache:
                return None

            entry = self._cache[key]

            # Check TTL
            if entry["expires_at"] and time.time() > entry["expires_at"]:
                del self._cache[key]
                self._logger.debug(f"Cache entry expired and removed: {key}")
                return None

            self._logger.debug(f"Cache hit: {key}")
            return entry["value"]

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Set cached value with optional TTL."""
        if ttl is None:
            ttl = self._default_ttl

        expires_at = time.time() + ttl if ttl > 0 else None

        with self._lock:
            # Evict oldest entries if cache is full
            if len(self._cache) >= self._max_size and key not in self._cache:
                self._evict_oldest()

            self._cache[key] = {
                "value": value,
                "created_at": time.time(),
                "expires_at": expires_at,
                "access_count": 0,
            }

        self._logger.debug(f"Cache set: {key} (TTL: {ttl}s)")

    def delete(self, key: str) -> None:
        """Delete cached value."""
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                self._logger.debug(f"Cache deleted: {key}")

    def clear(self) -> None:
        """Clear all cached values."""
        with self._lock:
            count = len(self._cache)
            self._cache.clear()
            self._logger.info(f"Cache cleared: {count} entries removed")

    def _evict_oldest(self) -> None:
        """Evict oldest cache entry."""
        if not self._cache:
            return

        oldest_key = min(self._cache.keys(), key=lambda k: self._cache[k]["created_at"])

        del self._cache[oldest_key]
        self._logger.debug(f"Evicted oldest cache entry: {oldest_key}")

    def _start_cleanup(self) -> None:
        """Start background cleanup task."""

        def cleanup_expired():
            while True:
                try:
                    with self._lock:
                        current_time = time.time()
                        expired_keys = [
                            key
                            for key, entry in self._cache.items()
                            if entry["expires_at"]
                            and current_time > entry["expires_at"]
                        ]

                        for key in expired_keys:
                            del self._cache[key]

                        if expired_keys:
                            self._logger.debug(
                                f"Cleaned up {len(expired_keys)} expired cache entries"
                            )

                    time.sleep(60)  # Cleanup every minute

                except Exception as e:
                    self._logger.error(f"Cache cleanup error: {e}")
                    time.sleep(60)

        cleanup_thread = threading.Thread(target=cleanup_expired, daemon=True)
        cleanup_thread.start()


class TaskContextBuilder:
    """Builder for creating TaskContext objects with validation."""

    def __init__(self):
        self._task_id: Optional[str] = None
        self._name: Optional[str] = None
        self._parameters: Dict[str, Any] = {}
        self._environment: Dict[str, str] = {}
        self._security_level = SecurityLevel.PUBLIC
        self._timeout: Optional[int] = None
        self._retry_count: int = 0

    def with_id(self, task_id: str) -> "TaskContextBuilder":
        """Set task ID."""
        self._task_id = task_id
        return self

    def with_name(self, name: str) -> "TaskContextBuilder":
        """Set task name."""
        self._name = name
        return self

    def with_parameters(self, **parameters) -> "TaskContextBuilder":
        """Set task parameters."""
        self._parameters.update(parameters)
        return self

    def with_parameter(self, key: str, value: Any) -> "TaskContextBuilder":
        """Set single parameter."""
        self._parameters[key] = value
        return self

    def with_environment(self, **env_vars) -> "TaskContextBuilder":
        """Set environment variables."""
        self._environment.update(env_vars)
        return self

    def with_env_var(self, key: str, value: str) -> "TaskContextBuilder":
        """Set single environment variable."""
        self._environment[key] = value
        return self

    def with_security_level(self, level: SecurityLevel) -> "TaskContextBuilder":
        """Set security level."""
        self._security_level = level
        return self

    def with_timeout(self, timeout: int) -> "TaskContextBuilder":
        """Set timeout in seconds."""
        self._timeout = timeout
        return self

    def with_retry_count(self, count: int) -> "TaskContextBuilder":
        """Set retry count."""
        self._retry_count = count
        return self

    def build(self) -> TaskContext:
        """Build TaskContext with validation."""
        if not self._task_id:
            self._task_id = str(uuid.uuid4())

        if not self._name:
            raise ValueError("Task name is required")

        from .interfaces import SecurityLevel, TaskContext

        return TaskContext(
            task_id=self._task_id,
            name=self._name,
            parameters=self._parameters,
            environment=self._environment,
            security_level=self._security_level,
            timeout=self._timeout,
            retry_count=self._retry_count,
        )


@contextmanager
def performance_context(monitor: IPerformanceMonitor, metric_name: str):
    """Context manager for performance measurement."""
    measurement_id = monitor.start_measurement(metric_name)
    try:
        yield measurement_id
    finally:
        duration = monitor.end_measurement(measurement_id)


class AsyncTaskPool:
    """Pool for managing concurrent async tasks with limits."""

    def __init__(self, max_concurrent: int = 10):
        self._max_concurrent = max_concurrent
        self._active_tasks: List[asyncio.Task] = []
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._logger = logging.getLogger(__name__)

    async def submit(self, coro) -> Any:
        """Submit coroutine to task pool."""
        async with self._semaphore:
            task = asyncio.create_task(coro)
            self._active_tasks.append(task)

            try:
                result = await task
                return result
            finally:
                if task in self._active_tasks:
                    self._active_tasks.remove(task)

    async def wait_all(self) -> List[Any]:
        """Wait for all active tasks to complete."""
        if not self._active_tasks:
            return []

        results = await asyncio.gather(*self._active_tasks, return_exceptions=True)
        self._active_tasks.clear()
        return results

    def cancel_all(self) -> None:
        """Cancel all active tasks."""
        for task in self._active_tasks:
            if not task.done():
                task.cancel()

        self._active_tasks.clear()
        self._logger.info("All tasks cancelled")

    @property
    def active_count(self) -> int:
        """Get count of active tasks."""
        return len(self._active_tasks)


class ConfigValidator:
    """Utility for validating configuration values."""

    @staticmethod
    def validate_required(
        config: Dict[str, Any], required_keys: List[str]
    ) -> List[str]:
        """Validate required configuration keys."""
        missing = []
        for key in required_keys:
            if "." in key:
                # Nested key validation
                if not ConfigValidator._get_nested_value(config, key):
                    missing.append(key)
            else:
                if key not in config:
                    missing.append(key)
        return missing

    @staticmethod
    def validate_types(
        config: Dict[str, Any], type_specs: Dict[str, type]
    ) -> List[str]:
        """Validate configuration value types."""
        errors = []
        for key, expected_type in type_specs.items():
            value = (
                ConfigValidator._get_nested_value(config, key)
                if "." in key
                else config.get(key)
            )
            if value is not None and not isinstance(value, expected_type):
                errors.append(
                    f"Key '{key}' should be {expected_type.__name__}, got {type(value).__name__}"
                )
        return errors

    @staticmethod
    def validate_ranges(
        config: Dict[str, Any], range_specs: Dict[str, tuple]
    ) -> List[str]:
        """Validate numeric ranges."""
        errors = []
        for key, (min_val, max_val) in range_specs.items():
            value = (
                ConfigValidator._get_nested_value(config, key)
                if "." in key
                else config.get(key)
            )
            if value is not None:
                if not isinstance(value, (int, float)):
                    continue
                if value < min_val or value > max_val:
                    errors.append(
                        f"Key '{key}' value {value} not in range [{min_val}, {max_val}]"
                    )
        return errors

    @staticmethod
    def _get_nested_value(config: Dict[str, Any], key: str) -> Any:
        """Get nested configuration value."""
        keys = key.split(".")
        value = config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return None
        return value


class RetryHandler:
    """Utility for handling retries with backoff."""

    def __init__(
        self,
        max_retries: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
        backoff_factor: float = 2.0,
    ):
        self._max_retries = max_retries
        self._base_delay = base_delay
        self._max_delay = max_delay
        self._backoff_factor = backoff_factor
        self._logger = logging.getLogger(__name__)

    async def execute_with_retry(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function with retry logic."""
        last_exception = None

        for attempt in range(self._max_retries + 1):
            try:
                if asyncio.iscoroutinefunction(func):
                    return await func(*args, **kwargs)
                else:
                    return func(*args, **kwargs)

            except Exception as e:
                last_exception = e

                if attempt < self._max_retries:
                    delay = min(
                        self._base_delay * (self._backoff_factor**attempt),
                        self._max_delay,
                    )

                    self._logger.warning(
                        f"Attempt {attempt + 1} failed: {e}. "
                        f"Retrying in {delay:.2f}s..."
                    )

                    await asyncio.sleep(delay)
                else:
                    self._logger.error(f"All {self._max_retries + 1} attempts failed")

        raise last_exception
