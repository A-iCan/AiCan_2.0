#!/usr/bin/env python3
"""
Performance Optimization Module
Addresses memory and CPU efficiency issues identified in the system
"""

import asyncio
import gc
import logging
import psutil
import time
import weakref
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, field
from contextlib import asynccontextmanager
from functools import wraps
import threading
import queue

@dataclass
class PerformanceMetrics:
    """Performance tracking data structure"""
    cpu_percent: float = 0.0
    memory_mb: float = 0.0
    memory_percent: float = 0.0
    active_tasks: int = 0
    cache_hit_ratio: float = 0.0
    avg_response_time: float = 0.0
    error_rate: float = 0.0
    timestamp: float = field(default_factory=time.time)

class ResourceMonitor:
    """Monitors system resources and triggers optimization actions"""
    
    def __init__(self, memory_threshold_percent: float = 75.0, 
                 cpu_threshold_percent: float = 70.0):
        self.memory_threshold = memory_threshold_percent
        self.cpu_threshold = cpu_threshold_percent
        self.logger = logging.getLogger("aican.performance.monitor")
        
        self._monitoring = False
        self._monitor_task: Optional[asyncio.Task] = None
        self._metrics_history: List[PerformanceMetrics] = []
        self._max_history = 100
        
        # Optimization callbacks
        self._memory_callbacks: List[Callable] = []
        self._cpu_callbacks: List[Callable] = []
    
    async def start_monitoring(self, interval_seconds: int = 30):
        """Start resource monitoring"""
        if self._monitoring:
            return
        
        self._monitoring = True
        self._monitor_task = asyncio.create_task(self._monitor_loop(interval_seconds))
        self.logger.info("Started resource monitoring")
    
    async def stop_monitoring(self):
        """Stop resource monitoring"""
        if not self._monitoring:
            return
        
        self._monitoring = False
        if self._monitor_task:
            self._monitor_task.cancel()
            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass
        
        self.logger.info("Stopped resource monitoring")
    
    async def _monitor_loop(self, interval: int):
        """Main monitoring loop"""
        while self._monitoring:
            try:
                metrics = self._collect_metrics()
                self._metrics_history.append(metrics)
                
                # Keep history within limits
                if len(self._metrics_history) > self._max_history:
                    self._metrics_history = self._metrics_history[-self._max_history:]
                
                # Check thresholds and trigger optimizations
                await self._check_thresholds(metrics)
                
                await asyncio.sleep(interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Monitoring error: {str(e)}")
                await asyncio.sleep(5)
    
    def _collect_metrics(self) -> PerformanceMetrics:
        """Collect current system metrics"""
        process = psutil.Process()
        
        # Get memory info
        memory_info = process.memory_info()
        memory_mb = memory_info.rss / 1024 / 1024
        memory_percent = process.memory_percent()
        
        # Get CPU info
        cpu_percent = process.cpu_percent()
        
        return PerformanceMetrics(
            cpu_percent=cpu_percent,
            memory_mb=memory_mb,
            memory_percent=memory_percent
        )
    
    async def _check_thresholds(self, metrics: PerformanceMetrics):
        """Check if thresholds are exceeded and trigger optimizations"""
        if metrics.memory_percent > self.memory_threshold:
            self.logger.warning(f"Memory usage {metrics.memory_percent:.1f}% exceeds threshold {self.memory_threshold}%")
            await self._trigger_memory_optimization()
        
        if metrics.cpu_percent > self.cpu_threshold:
            self.logger.warning(f"CPU usage {metrics.cpu_percent:.1f}% exceeds threshold {self.cpu_threshold}%")
            await self._trigger_cpu_optimization()
    
    async def _trigger_memory_optimization(self):
        """Trigger memory optimization callbacks"""
        for callback in self._memory_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback()
                else:
                    callback()
            except Exception as e:
                self.logger.error(f"Memory optimization callback error: {str(e)}")
    
    async def _trigger_cpu_optimization(self):
        """Trigger CPU optimization callbacks"""
        for callback in self._cpu_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback()
                else:
                    callback()
            except Exception as e:
                self.logger.error(f"CPU optimization callback error: {str(e)}")
    
    def register_memory_callback(self, callback: Callable):
        """Register callback for memory optimization"""
        self._memory_callbacks.append(callback)
    
    def register_cpu_callback(self, callback: Callable):
        """Register callback for CPU optimization"""
        self._cpu_callbacks.append(callback)
    
    def get_current_metrics(self) -> Optional[PerformanceMetrics]:
        """Get most recent metrics"""
        return self._metrics_history[-1] if self._metrics_history else None
    
    def get_metrics_summary(self) -> Dict[str, Any]:
        """Get summary of metrics over time"""
        if not self._metrics_history:
            return {}
        
        recent_metrics = self._metrics_history[-10:]  # Last 10 measurements
        
        return {
            'avg_memory_percent': sum(m.memory_percent for m in recent_metrics) / len(recent_metrics),
            'max_memory_percent': max(m.memory_percent for m in recent_metrics),
            'avg_cpu_percent': sum(m.cpu_percent for m in recent_metrics) / len(recent_metrics),
            'max_cpu_percent': max(m.cpu_percent for m in recent_metrics),
            'measurement_count': len(self._metrics_history),
            'monitoring_active': self._monitoring
        }

class MemoryOptimizer:
    """Optimizes memory usage through various strategies"""
    
    def __init__(self):
        self.logger = logging.getLogger("aican.performance.memory")
        self._cache_registries: List[weakref.ReferenceType] = []
    
    def register_cache(self, cache_obj):
        """Register a cache for potential cleanup"""
        self._cache_registries.append(weakref.ref(cache_obj))
    
    async def optimize_memory(self):
        """Perform memory optimization"""
        self.logger.info("Starting memory optimization")
        
        # 1. Clear expired caches
        await self._clear_expired_caches()
        
        # 2. Force garbage collection
        self._force_garbage_collection()
        
        # 3. Clear weak references
        self._cleanup_weak_references()
        
        self.logger.info("Memory optimization completed")
    
    async def _clear_expired_caches(self):
        """Clear expired cache entries"""
        cleared_count = 0
        
        for cache_ref in self._cache_registries[:]:  # Copy list to avoid modification during iteration
            cache = cache_ref()
            if cache is None:
                # Cache object was garbage collected, remove reference
                self._cache_registries.remove(cache_ref)
                continue
            
            if hasattr(cache, 'clear_expired'):
                try:
                    cleared = await cache.clear_expired()
                    cleared_count += cleared
                except Exception as e:
                    self.logger.error(f"Error clearing cache: {str(e)}")
        
        if cleared_count > 0:
            self.logger.info(f"Cleared {cleared_count} expired cache entries")
    
    def _force_garbage_collection(self):
        """Force Python garbage collection"""
        before = len(gc.get_objects())
        collected = gc.collect()
        after = len(gc.get_objects())
        
        self.logger.info(f"Garbage collection: {collected} objects collected, {before - after} objects freed")
    
    def _cleanup_weak_references(self):
        """Clean up dead weak references"""
        initial_count = len(self._cache_registries)
        self._cache_registries = [ref for ref in self._cache_registries if ref() is not None]
        cleaned = initial_count - len(self._cache_registries)
        
        if cleaned > 0:
            self.logger.info(f"Cleaned up {cleaned} dead weak references")

class ConnectionPool:
    """Efficient connection pooling to reduce resource overhead"""
    
    def __init__(self, max_connections: int = 10, timeout_seconds: int = 300):
        self.max_connections = max_connections
        self.timeout_seconds = timeout_seconds
        self._pool: queue.Queue = queue.Queue(maxsize=max_connections)
        self._active_connections: Dict[str, Any] = {}
        self._connection_factory: Optional[Callable] = None
        self._lock = threading.Lock()
        self.logger = logging.getLogger("aican.performance.pool")
    
    def set_connection_factory(self, factory: Callable):
        """Set the factory function for creating new connections"""
        self._connection_factory = factory
    
    @asynccontextmanager
    async def get_connection(self, connection_id: str = "default"):
        """Get a connection from the pool"""
        connection = None
        try:
            # Try to get existing connection from pool
            try:
                connection = self._pool.get_nowait()
            except queue.Empty:
                # Create new connection if pool is empty and we haven't hit the limit
                if len(self._active_connections) < self.max_connections:
                    if self._connection_factory:
                        connection = await self._create_connection()
                    else:
                        raise RuntimeError("No connection factory set")
                else:
                    # Wait for a connection to become available
                    connection = await asyncio.get_event_loop().run_in_executor(
                        None, self._pool.get, True, self.timeout_seconds
                    )
            
            # Track active connection
            with self._lock:
                self._active_connections[connection_id] = connection
            
            yield connection
            
        finally:
            # Return connection to pool
            if connection:
                with self._lock:
                    if connection_id in self._active_connections:
                        del self._active_connections[connection_id]
                
                try:
                    self._pool.put_nowait(connection)
                except queue.Full:
                    # Pool is full, close the connection
                    await self._close_connection(connection)
    
    async def _create_connection(self):
        """Create a new connection using the factory"""
        if asyncio.iscoroutinefunction(self._connection_factory):
            return await self._connection_factory()
        else:
            return self._connection_factory()
    
    async def _close_connection(self, connection):
        """Close a connection"""
        try:
            if hasattr(connection, 'close'):
                if asyncio.iscoroutinefunction(connection.close):
                    await connection.close()
                else:
                    connection.close()
        except Exception as e:
            self.logger.error(f"Error closing connection: {str(e)}")
    
    async def close_all(self):
        """Close all connections in the pool"""
        connections_to_close = []
        
        # Drain the pool
        while not self._pool.empty():
            try:
                connection = self._pool.get_nowait()
                connections_to_close.append(connection)
            except queue.Empty:
                break
        
        # Close active connections
        with self._lock:
            connections_to_close.extend(self._active_connections.values())
            self._active_connections.clear()
        
        # Close all connections
        for connection in connections_to_close:
            await self._close_connection(connection)
        
        self.logger.info(f"Closed {len(connections_to_close)} connections")

class PerformanceOptimizer:
    """Main performance optimization coordinator"""
    
    def __init__(self):
        self.logger = logging.getLogger("aican.performance.optimizer")
        self.resource_monitor = ResourceMonitor()
        self.memory_optimizer = MemoryOptimizer()
        self.connection_pools: Dict[str, ConnectionPool] = {}
        
        # Register optimization callbacks
        self.resource_monitor.register_memory_callback(self.memory_optimizer.optimize_memory)
        self.resource_monitor.register_cpu_callback(self._optimize_cpu_usage)
    
    async def start(self):
        """Start performance optimization"""
        await self.resource_monitor.start_monitoring()
        self.logger.info("Performance optimization started")
    
    async def stop(self):
        """Stop performance optimization"""
        await self.resource_monitor.stop_monitoring()
        
        # Close all connection pools
        for pool in self.connection_pools.values():
            await pool.close_all()
        
        self.logger.info("Performance optimization stopped")
    
    async def _optimize_cpu_usage(self):
        """Optimize CPU usage"""
        self.logger.info("Optimizing CPU usage")
        
        # Add small delays to reduce CPU spinning
        await asyncio.sleep(0.1)
        
        # Could implement additional CPU optimization strategies here
        # such as reducing task concurrency temporarily
    
    def create_connection_pool(self, pool_name: str, factory: Callable, 
                             max_connections: int = 10) -> ConnectionPool:
        """Create a new connection pool"""
        pool = ConnectionPool(max_connections=max_connections)
        pool.set_connection_factory(factory)
        self.connection_pools[pool_name] = pool
        self.logger.info(f"Created connection pool: {pool_name}")
        return pool
    
    def get_connection_pool(self, pool_name: str) -> Optional[ConnectionPool]:
        """Get an existing connection pool"""
        return self.connection_pools.get(pool_name)
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get comprehensive performance summary"""
        metrics_summary = self.resource_monitor.get_metrics_summary()
        current_metrics = self.resource_monitor.get_current_metrics()
        
        return {
            'current_metrics': {
                'memory_percent': current_metrics.memory_percent if current_metrics else 0,
                'cpu_percent': current_metrics.cpu_percent if current_metrics else 0,
                'memory_mb': current_metrics.memory_mb if current_metrics else 0
            },
            'historical_summary': metrics_summary,
            'connection_pools': {
                name: {
                    'max_connections': pool.max_connections,
                    'active_connections': len(pool._active_connections)
                }
                for name, pool in self.connection_pools.items()
            },
            'optimization_status': 'active' if self.resource_monitor._monitoring else 'inactive'
        }

# Global performance optimizer instance
global_performance_optimizer = PerformanceOptimizer()

# Convenience functions
async def start_performance_optimization():
    """Start global performance optimization"""
    await global_performance_optimizer.start()

async def stop_performance_optimization():
    """Stop global performance optimization"""
    await global_performance_optimizer.stop()

def get_performance_summary() -> Dict[str, Any]:
    """Get performance summary"""
    return global_performance_optimizer.get_performance_summary()

def create_connection_pool(pool_name: str, factory: Callable, max_connections: int = 10) -> ConnectionPool:
    """Create a connection pool"""
    return global_performance_optimizer.create_connection_pool(pool_name, factory, max_connections)

# Decorator for automatic performance monitoring
def monitor_performance(func):
    """Decorator to monitor function performance"""
    @wraps(func)
    async def async_wrapper(*args, **kwargs):
        start_time = time.time()
        start_memory = psutil.Process().memory_info().rss / 1024 / 1024
        
        try:
            result = await func(*args, **kwargs)
            return result
        finally:
            end_time = time.time()
            end_memory = psutil.Process().memory_info().rss / 1024 / 1024
            
            execution_time = end_time - start_time
            memory_delta = end_memory - start_memory
            
            if execution_time > 1.0 or memory_delta > 10.0:  # Log slow or memory-intensive operations
                logger = logging.getLogger("aican.performance.monitor")
                logger.info(f"{func.__name__}: {execution_time:.2f}s, {memory_delta:.1f}MB")
    
    @wraps(func)
    def sync_wrapper(*args, **kwargs):
        start_time = time.time()
        start_memory = psutil.Process().memory_info().rss / 1024 / 1024
        
        try:
            result = func(*args, **kwargs)
            return result
        finally:
            end_time = time.time()
            end_memory = psutil.Process().memory_info().rss / 1024 / 1024
            
            execution_time = end_time - start_time
            memory_delta = end_memory - start_memory
            
            if execution_time > 1.0 or memory_delta > 10.0:
                logger = logging.getLogger("aican.performance.monitor")
                logger.info(f"{func.__name__}: {execution_time:.2f}s, {memory_delta:.1f}MB")
    
    return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper