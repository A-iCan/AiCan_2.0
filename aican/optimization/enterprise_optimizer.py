"""
Enterprise Performance Optimizer
Based on Google's Borg, AWS Auto Scaling, and Microsoft Azure patterns
"""

import asyncio
import logging
import time
import psutil
import gc
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import threading
from concurrent.futures import ThreadPoolExecutor
import weakref

logger = logging.getLogger(__name__)


class OptimizationStrategy(Enum):
    LAZY_LOADING = "lazy_loading"
    CACHING = "caching"
    CONNECTION_POOLING = "connection_pooling"
    MEMORY_OPTIMIZATION = "memory_optimization"
    CPU_OPTIMIZATION = "cpu_optimization"
    I_O_OPTIMIZATION = "io_optimization"


@dataclass
class PerformanceMetrics:
    """Performance metrics tracking"""
    cpu_usage: float = 0.0
    memory_usage: float = 0.0
    memory_available: float = 0.0
    disk_io_read: int = 0
    disk_io_write: int = 0
    network_io_sent: int = 0
    network_io_recv: int = 0
    active_connections: int = 0
    cache_hit_ratio: float = 0.0
    response_time_avg: float = 0.0
    throughput: float = 0.0
    timestamp: float = field(default_factory=time.time)


@dataclass
class OptimizationRule:
    """Optimization rule configuration"""
    name: str
    strategy: OptimizationStrategy
    condition: Callable[[PerformanceMetrics], bool]
    action: Callable[[], None]
    priority: int = 0
    enabled: bool = True


class LazyLoader:
    """Lazy loading implementation for agents and services"""
    
    def __init__(self):
        self._loaded_objects = {}
        self._loading_lock = threading.Lock()
    
    def get_or_load(self, key: str, loader_func: Callable[[], Any]) -> Any:
        """Get object or load it lazily"""
        if key in self._loaded_objects:
            return self._loaded_objects[key]
        
        with self._loading_lock:
            if key not in self._loaded_objects:
                self._loaded_objects[key] = loader_func()
        
        return self._loaded_objects[key]
    
    def unload(self, key: str):
        """Unload object to free memory"""
        if key in self._loaded_objects:
            del self._loaded_objects[key]
            gc.collect()


class IntelligentCache:
    """Intelligent caching system with LRU and TTL"""
    
    def __init__(self, max_size: int = 1000, default_ttl: float = 3600):
        self.max_size = max_size
        self.default_ttl = default_ttl
        self._cache = {}
        self._access_times = {}
        self._expiry_times = {}
        self._hit_count = 0
        self._miss_count = 0
        self._lock = threading.RLock()
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        with self._lock:
            if key in self._cache:
                # Check expiry
                if time.time() > self._expiry_times.get(key, 0):
                    self._remove(key)
                    self._miss_count += 1
                    return None
                
                # Update access time
                self._access_times[key] = time.time()
                self._hit_count += 1
                return self._cache[key]
            
            self._miss_count += 1
            return None
    
    def set(self, key: str, value: Any, ttl: Optional[float] = None):
        """Set value in cache"""
        with self._lock:
            # Remove oldest if at capacity
            if len(self._cache) >= self.max_size and key not in self._cache:
                self._evict_lru()
            
            self._cache[key] = value
            self._access_times[key] = time.time()
            self._expiry_times[key] = time.time() + (ttl or self.default_ttl)
    
    def _evict_lru(self):
        """Evict least recently used item"""
        if not self._access_times:
            return
        
        lru_key = min(self._access_times.keys(), key=lambda k: self._access_times[k])
        self._remove(lru_key)
    
    def _remove(self, key: str):
        """Remove item from cache"""
        self._cache.pop(key, None)
        self._access_times.pop(key, None)
        self._expiry_times.pop(key, None)
    
    def get_hit_ratio(self) -> float:
        """Get cache hit ratio"""
        total = self._hit_count + self._miss_count
        return self._hit_count / total if total > 0 else 0.0
    
    def clear(self):
        """Clear all cache entries"""
        with self._lock:
            self._cache.clear()
            self._access_times.clear()
            self._expiry_times.clear()


class ConnectionPool:
    """Connection pool for database and external services"""
    
    def __init__(self, max_connections: int = 10, max_idle_time: float = 300):
        self.max_connections = max_connections
        self.max_idle_time = max_idle_time
        self._connections = []
        self._in_use = set()
        self._lock = threading.Lock()
        self._last_used = {}
    
    async def get_connection(self, connection_factory: Callable[[], Any]) -> Any:
        """Get connection from pool"""
        with self._lock:
            # Try to reuse existing connection
            for conn in self._connections:
                if conn not in self._in_use:
                    # Check if connection is still valid
                    if self._is_connection_valid(conn):
                        self._in_use.add(conn)
                        self._last_used[conn] = time.time()
                        return conn
            
            # Create new connection if under limit
            if len(self._connections) < self.max_connections:
                conn = await connection_factory()
                self._connections.append(conn)
                self._in_use.add(conn)
                self._last_used[conn] = time.time()
                return conn
            
            # Wait for connection to become available
            return await self._wait_for_connection(connection_factory)
    
    def return_connection(self, conn: Any):
        """Return connection to pool"""
        with self._lock:
            if conn in self._in_use:
                self._in_use.remove(conn)
                self._last_used[conn] = time.time()
    
    def _is_connection_valid(self, conn: Any) -> bool:
        """Check if connection is still valid"""
        # This would be implemented based on connection type
        return True
    
    async def _wait_for_connection(self, connection_factory: Callable[[], Any]) -> Any:
        """Wait for connection to become available"""
        # Simple implementation - in production would use proper waiting
        await asyncio.sleep(0.01)
        return await self.get_connection(connection_factory)
    
    def cleanup_idle_connections(self):
        """Clean up idle connections"""
        with self._lock:
            current_time = time.time()
            to_remove = []
            
            for conn in self._connections:
                if (conn not in self._in_use and 
                    current_time - self._last_used.get(conn, 0) > self.max_idle_time):
                    to_remove.append(conn)
            
            for conn in to_remove:
                self._connections.remove(conn)
                self._last_used.pop(conn, None)
                # Close connection
                if hasattr(conn, 'close'):
                    conn.close()


class MemoryOptimizer:
    """Memory optimization utilities"""
    
    def __init__(self):
        self._weak_refs = weakref.WeakValueDictionary()
        self._memory_threshold = 0.8  # 80% memory usage threshold
    
    def optimize_memory(self):
        """Optimize memory usage"""
        # Force garbage collection
        collected = gc.collect()
        logger.info(f"Garbage collected {collected} objects")
        
        # Clear weak references
        self._weak_refs.clear()
        
        # Log memory usage
        memory_info = psutil.virtual_memory()
        logger.info(f"Memory usage: {memory_info.percent}%")
    
    def should_optimize_memory(self) -> bool:
        """Check if memory optimization is needed"""
        memory_info = psutil.virtual_memory()
        return memory_info.percent / 100.0 > self._memory_threshold
    
    def get_memory_usage(self) -> Dict[str, float]:
        """Get detailed memory usage information"""
        memory_info = psutil.virtual_memory()
        return {
            "total": memory_info.total,
            "available": memory_info.available,
            "used": memory_info.used,
            "percent": memory_info.percent,
            "free": memory_info.free
        }


class EnterpriseOptimizer:
    """Main enterprise optimizer"""
    
    def __init__(self):
        self.lazy_loader = LazyLoader()
        self.cache = IntelligentCache()
        self.connection_pool = ConnectionPool()
        self.memory_optimizer = MemoryOptimizer()
        self.metrics_history = []
        self.optimization_rules = []
        self.monitoring_interval = 30  # seconds
        self._monitoring_task = None
        self._cleanup_task = None
        
        # Setup default optimization rules
        self._setup_default_rules()
    
    async def start(self):
        """Start the optimizer"""
        logger.info("Starting enterprise optimizer...")
        self._monitoring_task = asyncio.create_task(self._monitoring_loop())
        self._cleanup_task = asyncio.create_task(self._cleanup_loop())
        logger.info("Enterprise optimizer started")
    
    async def stop(self):
        """Stop the optimizer"""
        logger.info("Stopping enterprise optimizer...")
        if self._monitoring_task:
            self._monitoring_task.cancel()
        if self._cleanup_task:
            self._cleanup_task.cancel()
        logger.info("Enterprise optimizer stopped")
    
    def _setup_default_rules(self):
        """Setup default optimization rules"""
        # Memory optimization rule
        self.add_rule(OptimizationRule(
            name="memory_optimization",
            strategy=OptimizationStrategy.MEMORY_OPTIMIZATION,
            condition=lambda m: m.memory_usage > 0.8,
            action=self.memory_optimizer.optimize_memory,
            priority=1
        ))
        
        # Cache optimization rule
        self.add_rule(OptimizationRule(
            name="cache_optimization",
            strategy=OptimizationStrategy.CACHING,
            condition=lambda m: m.cache_hit_ratio < 0.7,
            action=self._optimize_cache,
            priority=2
        ))
    
    def add_rule(self, rule: OptimizationRule):
        """Add optimization rule"""
        self.optimization_rules.append(rule)
        self.optimization_rules.sort(key=lambda r: r.priority)
    
    def remove_rule(self, name: str):
        """Remove optimization rule"""
        self.optimization_rules = [r for r in self.optimization_rules if r.name != name]
    
    async def _monitoring_loop(self):
        """Continuous monitoring loop"""
        while True:
            try:
                await self._collect_metrics()
                await self._apply_optimizations()
                await asyncio.sleep(self.monitoring_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Monitoring error: {e}")
                await asyncio.sleep(5)
    
    async def _cleanup_loop(self):
        """Cleanup loop for maintenance tasks"""
        while True:
            try:
                await self._perform_cleanup()
                await asyncio.sleep(300)  # 5 minutes
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Cleanup error: {e}")
                await asyncio.sleep(60)
    
    async def _collect_metrics(self):
        """Collect performance metrics"""
        try:
            # System metrics
            cpu_percent = psutil.cpu_percent(interval=1)
            memory_info = psutil.virtual_memory()
            disk_io = psutil.disk_io_counters()
            network_io = psutil.net_io_counters()
            
            # Application metrics
            cache_hit_ratio = self.cache.get_hit_ratio()
            
            metrics = PerformanceMetrics(
                cpu_usage=cpu_percent,
                memory_usage=memory_info.percent / 100.0,
                memory_available=memory_info.available,
                disk_io_read=disk_io.read_bytes if disk_io else 0,
                disk_io_write=disk_io.write_bytes if disk_io else 0,
                network_io_sent=network_io.bytes_sent if network_io else 0,
                network_io_recv=network_io.bytes_recv if network_io else 0,
                active_connections=len(self.connection_pool._in_use),
                cache_hit_ratio=cache_hit_ratio
            )
            
            self.metrics_history.append(metrics)
            
            # Keep only last 100 metrics
            if len(self.metrics_history) > 100:
                self.metrics_history = self.metrics_history[-100:]
            
        except Exception as e:
            logger.error(f"Error collecting metrics: {e}")
    
    async def _apply_optimizations(self):
        """Apply optimization rules"""
        if not self.metrics_history:
            return
        
        current_metrics = self.metrics_history[-1]
        
        for rule in self.optimization_rules:
            if not rule.enabled:
                continue
            
            try:
                if rule.condition(current_metrics):
                    logger.info(f"Applying optimization rule: {rule.name}")
                    rule.action()
            except Exception as e:
                logger.error(f"Error applying rule {rule.name}: {e}")
    
    async def _perform_cleanup(self):
        """Perform cleanup tasks"""
        # Cleanup connection pool
        self.connection_pool.cleanup_idle_connections()
        
        # Cleanup old metrics
        if len(self.metrics_history) > 50:
            self.metrics_history = self.metrics_history[-50:]
        
        # Memory optimization if needed
        if self.memory_optimizer.should_optimize_memory():
            self.memory_optimizer.optimize_memory()
    
    def _optimize_cache(self):
        """Optimize cache settings"""
        # Adjust cache size based on hit ratio
        current_ratio = self.cache.get_hit_ratio()
        
        if current_ratio < 0.5:
            # Increase cache size
            self.cache.max_size = min(self.cache.max_size * 2, 10000)
            logger.info(f"Increased cache size to {self.cache.max_size}")
        elif current_ratio > 0.9:
            # Decrease cache size
            self.cache.max_size = max(self.cache.max_size // 2, 100)
            logger.info(f"Decreased cache size to {self.cache.max_size}")
    
    def get_performance_report(self) -> Dict[str, Any]:
        """Get performance optimization report"""
        if not self.metrics_history:
            return {"error": "No metrics available"}
        
        current = self.metrics_history[-1]
        avg_metrics = self._calculate_average_metrics()
        
        return {
            "current_metrics": {
                "cpu_usage": current.cpu_usage,
                "memory_usage": current.memory_usage,
                "cache_hit_ratio": current.cache_hit_ratio,
                "active_connections": current.active_connections
            },
            "average_metrics": avg_metrics,
            "optimization_rules": [
                {
                    "name": rule.name,
                    "strategy": rule.strategy.value,
                    "enabled": rule.enabled,
                    "priority": rule.priority
                }
                for rule in self.optimization_rules
            ],
            "cache_stats": {
                "max_size": self.cache.max_size,
                "current_size": len(self.cache._cache),
                "hit_ratio": self.cache.get_hit_ratio()
            }
        }
    
    def _calculate_average_metrics(self) -> Dict[str, float]:
        """Calculate average metrics over history"""
        if not self.metrics_history:
            return {}
        
        avg_cpu = sum(m.cpu_usage for m in self.metrics_history) / len(self.metrics_history)
        avg_memory = sum(m.memory_usage for m in self.metrics_history) / len(self.metrics_history)
        avg_cache_hit = sum(m.cache_hit_ratio for m in self.metrics_history) / len(self.metrics_history)
        
        return {
            "cpu_usage": avg_cpu,
            "memory_usage": avg_memory,
            "cache_hit_ratio": avg_cache_hit
        }


# Global optimizer instance
enterprise_optimizer = EnterpriseOptimizer()


async def get_enterprise_optimizer() -> EnterpriseOptimizer:
    """Get the global enterprise optimizer instance"""
    return enterprise_optimizer
