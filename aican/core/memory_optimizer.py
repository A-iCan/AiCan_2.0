#!/usr/bin/env python3
"""
Enterprise Memory Optimization System
Implements object pooling, garbage collection optimization, and memory management
following 2025 enterprise AI agent best practices
"""

import asyncio
import gc
import weakref
import psutil
import logging
from typing import Dict, List, Any, Optional, Set
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import json
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent.parent))

logger = logging.getLogger(__name__)

@dataclass
class MemoryMetrics:
    """Memory usage metrics tracking"""
    timestamp: datetime
    total_memory_mb: float
    used_memory_mb: float
    available_memory_mb: float
    memory_percent: float
    agent_objects_count: int
    pool_utilization: Dict[str, int] = field(default_factory=dict)
    gc_collections: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp.isoformat(),
            "total_memory_mb": self.total_memory_mb,
            "used_memory_mb": self.used_memory_mb,
            "available_memory_mb": self.available_memory_mb,
            "memory_percent": self.memory_percent,
            "agent_objects_count": self.agent_objects_count,
            "pool_utilization": self.pool_utilization,
            "gc_collections": self.gc_collections
        }

class ObjectPool:
    """Enterprise-grade object pooling for agent instances"""
    
    def __init__(self, object_type: type, max_size: int = 100, initial_size: int = 10):
        self.object_type = object_type
        self.max_size = max_size
        self.pool = []
        self.in_use = set()
        self.created_count = 0
        self.reused_count = 0
        self._lock = threading.Lock()
        
        # Pre-populate pool
        for _ in range(initial_size):
            try:
                obj = self._create_object()
                self.pool.append(obj)
            except Exception as e:
                logger.warning(f"Failed to pre-populate pool with {object_type.__name__}: {e}")
    
    def _create_object(self):
        """Create new object instance"""
        self.created_count += 1
        return self.object_type()
    
    def acquire(self):
        """Acquire object from pool"""
        with self._lock:
            if self.pool:
                obj = self.pool.pop()
                self.in_use.add(id(obj))
                self.reused_count += 1
                return obj
            elif len(self.in_use) < self.max_size:
                obj = self._create_object()
                self.in_use.add(id(obj))
                return obj
            else:
                raise MemoryError(f"Object pool for {self.object_type.__name__} is exhausted")
    
    def release(self, obj):
        """Release object back to pool"""
        with self._lock:
            obj_id = id(obj)
            if obj_id in self.in_use:
                self.in_use.remove(obj_id)
                
                # Reset object state if possible
                if hasattr(obj, 'reset'):
                    obj.reset()
                
                # Return to pool if under capacity
                if len(self.pool) < self.max_size:
                    self.pool.append(obj)
                else:
                    # Let object be garbage collected
                    del obj
    
    def get_stats(self) -> Dict[str, int]:
        """Get pool utilization statistics"""
        with self._lock:
            return {
                "pool_size": len(self.pool),
                "in_use": len(self.in_use),
                "created_total": self.created_count,
                "reused_total": self.reused_count,
                "efficiency": (self.reused_count / max(self.created_count, 1)) * 100
            }

class MemoryOptimizer:
    """Enterprise memory optimization system"""
    
    def __init__(self, target_memory_percent: float = 60.0):
        self.target_memory_percent = target_memory_percent
        self.object_pools: Dict[str, ObjectPool] = {}
        self.weak_refs: Set[weakref.ref] = set()
        self.metrics_history: List[MemoryMetrics] = []
        self.monitoring_active = False
        self.optimization_active = False
        self._executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="MemOpt")
        
        # Memory optimization thresholds
        self.warning_threshold = 70.0  # Start gentle optimization
        self.critical_threshold = 80.0  # Aggressive optimization
        self.emergency_threshold = 90.0  # Emergency cleanup
        
        # Statistics
        self.optimizations_performed = 0
        self.memory_freed_mb = 0.0
        
        logger.info(f"Memory optimizer initialized with target: {target_memory_percent}%")
    
    def register_object_pool(self, name: str, object_type: type, max_size: int = 100):
        """Register object pool for specific type"""
        self.object_pools[name] = ObjectPool(object_type, max_size)
        logger.info(f"Registered object pool '{name}' for {object_type.__name__}")
    
    def get_object(self, pool_name: str):
        """Acquire object from named pool"""
        if pool_name not in self.object_pools:
            raise ValueError(f"Object pool '{pool_name}' not registered")
        return self.object_pools[pool_name].acquire()
    
    def return_object(self, pool_name: str, obj):
        """Return object to named pool"""
        if pool_name in self.object_pools:
            self.object_pools[pool_name].release(obj)
    
    def track_object(self, obj):
        """Track object with weak reference for cleanup"""
        def cleanup_callback(ref):
            self.weak_refs.discard(ref)
        
        weak_ref = weakref.ref(obj, cleanup_callback)
        self.weak_refs.add(weak_ref)
    
    def get_memory_metrics(self) -> MemoryMetrics:
        """Get current memory metrics"""
        memory = psutil.virtual_memory()
        
        # Count live objects
        agent_objects = 0
        for ref in list(self.weak_refs):
            if ref() is not None:
                agent_objects += 1
        
        # Pool utilization
        pool_util = {}
        for name, pool in self.object_pools.items():
            stats = pool.get_stats()
            pool_util[name] = stats["in_use"]
        
        return MemoryMetrics(
            timestamp=datetime.now(),
            total_memory_mb=memory.total / (1024 * 1024),
            used_memory_mb=memory.used / (1024 * 1024),
            available_memory_mb=memory.available / (1024 * 1024),
            memory_percent=memory.percent,
            agent_objects_count=agent_objects,
            pool_utilization=pool_util,
            gc_collections=sum(gc.get_stats())
        )
    
    async def optimize_memory(self, force: bool = False) -> bool:
        """Perform memory optimization"""
        metrics = self.get_memory_metrics()
        self.metrics_history.append(metrics)
        
        # Keep only recent metrics
        if len(self.metrics_history) > 100:
            self.metrics_history = self.metrics_history[-100:]
        
        memory_percent = metrics.memory_percent
        optimization_performed = False
        
        if force or memory_percent > self.warning_threshold:
            logger.info(f"Starting memory optimization - Usage: {memory_percent:.1f}%")
            
            initial_memory = memory_percent
            
            # Level 1: Gentle optimization
            if memory_percent > self.warning_threshold:
                await self._gentle_optimization()
                optimization_performed = True
            
            # Level 2: Aggressive optimization
            if memory_percent > self.critical_threshold:
                await self._aggressive_optimization()
                optimization_performed = True
            
            # Level 3: Emergency cleanup
            if memory_percent > self.emergency_threshold:
                await self._emergency_cleanup()
                optimization_performed = True
            
            # Measure improvement
            final_metrics = self.get_memory_metrics()
            final_memory = final_metrics.memory_percent
            
            if optimization_performed:
                self.optimizations_performed += 1
                memory_freed = initial_memory - final_memory
                self.memory_freed_mb += memory_freed * (metrics.total_memory_mb / 100)
                
                logger.info(f"Memory optimization complete - "
                          f"Before: {initial_memory:.1f}% After: {final_memory:.1f}% "
                          f"Freed: {memory_freed:.1f}%")
        
        return optimization_performed
    
    async def _gentle_optimization(self):
        """Gentle memory optimization - garbage collection and pool cleanup"""
        logger.debug("Performing gentle memory optimization")
        
        # Force garbage collection
        collected = gc.collect()
        logger.debug(f"Garbage collection freed {collected} objects")
        
        # Clean up weak references
        dead_refs = [ref for ref in self.weak_refs if ref() is None]
        for ref in dead_refs:
            self.weak_refs.discard(ref)
        
        # Optimize object pools
        for name, pool in self.object_pools.items():
            if len(pool.pool) > 20:  # Reduce pool size if too large
                excess = len(pool.pool) - 10
                for _ in range(excess):
                    if pool.pool:
                        pool.pool.pop()
        
        await asyncio.sleep(0.1)  # Allow other tasks to run
    
    async def _aggressive_optimization(self):
        """Aggressive memory optimization"""
        logger.debug("Performing aggressive memory optimization")
        
        # Multiple GC passes
        for i in range(3):
            collected = gc.collect()
            if i == 0:
                logger.debug(f"GC pass {i+1}: collected {collected} objects")
            await asyncio.sleep(0.05)
        
        # Reduce all object pools
        for name, pool in self.object_pools.items():
            target_size = max(5, len(pool.pool) // 2)
            while len(pool.pool) > target_size:
                pool.pool.pop()
        
        # Clear metrics history except recent
        if len(self.metrics_history) > 20:
            self.metrics_history = self.metrics_history[-20:]
    
    async def _emergency_cleanup(self):
        """Emergency memory cleanup"""
        logger.warning("Performing emergency memory cleanup")
        
        # Aggressive garbage collection
        for _ in range(5):
            gc.collect()
            await asyncio.sleep(0.01)
        
        # Clear all object pools except minimum
        for name, pool in self.object_pools.items():
            while len(pool.pool) > 2:
                pool.pool.pop()
        
        # Clear most metrics history
        self.metrics_history = self.metrics_history[-10:]
        
        # Clear weak references
        self.weak_refs.clear()
        
        logger.warning("Emergency cleanup complete")
    
    async def start_monitoring(self, interval: int = 30):
        """Start background memory monitoring"""
        if self.monitoring_active:
            return
        
        self.monitoring_active = True
        logger.info(f"Starting memory monitoring - interval: {interval}s")
        
        async def monitor_loop():
            while self.monitoring_active:
                try:
                    metrics = self.get_memory_metrics()
                    
                    # Auto-optimize if needed
                    if metrics.memory_percent > self.warning_threshold:
                        await self.optimize_memory()
                    
                    # Log status periodically
                    if len(self.metrics_history) % 10 == 0:
                        logger.info(f"Memory status: {metrics.memory_percent:.1f}% "
                                  f"({metrics.agent_objects_count} agent objects)")
                    
                    await asyncio.sleep(interval)
                    
                except Exception as e:
                    logger.error(f"Memory monitoring error: {e}")
                    await asyncio.sleep(interval)
        
        # Start monitoring in background
        asyncio.create_task(monitor_loop())
    
    def stop_monitoring(self):
        """Stop memory monitoring"""
        self.monitoring_active = False
        logger.info("Memory monitoring stopped")
    
    def get_optimization_stats(self) -> Dict[str, Any]:
        """Get memory optimization statistics"""
        current_metrics = self.get_memory_metrics()
        
        # Pool statistics
        pool_stats = {}
        for name, pool in self.object_pools.items():
            pool_stats[name] = pool.get_stats()
        
        # Memory trend
        trend = "stable"
        if len(self.metrics_history) >= 2:
            recent_avg = sum(m.memory_percent for m in self.metrics_history[-5:]) / min(5, len(self.metrics_history))
            older_avg = sum(m.memory_percent for m in self.metrics_history[-10:-5]) / min(5, len(self.metrics_history) - 5)
            
            if recent_avg > older_avg + 2:
                trend = "increasing"
            elif recent_avg < older_avg - 2:
                trend = "decreasing"
        
        return {
            "current_memory_percent": current_metrics.memory_percent,
            "target_memory_percent": self.target_memory_percent,
            "optimizations_performed": self.optimizations_performed,
            "memory_freed_mb": self.memory_freed_mb,
            "agent_objects_count": current_metrics.agent_objects_count,
            "pool_statistics": pool_stats,
            "memory_trend": trend,
            "monitoring_active": self.monitoring_active,
            "weak_refs_count": len(self.weak_refs)
        }
    
    def save_metrics_report(self, file_path: str):
        """Save memory metrics report to file"""
        report = {
            "generation_time": datetime.now().isoformat(),
            "optimization_stats": self.get_optimization_stats(),
            "recent_metrics": [m.to_dict() for m in self.metrics_history[-20:]],
            "system_info": {
                "total_memory_gb": psutil.virtual_memory().total / (1024**3),
                "cpu_count": psutil.cpu_count(),
                "python_version": sys.version
            }
        }
        
        with open(file_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        logger.info(f"Memory metrics report saved to {file_path}")

# Global memory optimizer instance
_memory_optimizer = None

def get_memory_optimizer() -> MemoryOptimizer:
    """Get global memory optimizer instance"""
    global _memory_optimizer
    if _memory_optimizer is None:
        _memory_optimizer = MemoryOptimizer()
    return _memory_optimizer

async def optimize_system_memory():
    """Convenient function to optimize system memory"""
    optimizer = get_memory_optimizer()
    return await optimizer.optimize_memory()

async def main():
    """Demo and testing of memory optimizer"""
    logging.basicConfig(level=logging.INFO)
    
    optimizer = MemoryOptimizer(target_memory_percent=60.0)
    
    # Register some object pools
    class DummyAgent:
        def __init__(self):
            self.data = [0] * 1000
        def reset(self):
            self.data = [0] * 1000
    
    optimizer.register_object_pool("agents", DummyAgent, max_size=50)
    
    # Start monitoring
    await optimizer.start_monitoring(interval=5)
    
    print("Memory Optimizer Demo")
    print("=" * 50)
    
    # Test object pooling
    agents = []
    for i in range(10):
        agent = optimizer.get_object("agents")
        optimizer.track_object(agent)
        agents.append(agent)
    
    # Show initial metrics
    metrics = optimizer.get_memory_metrics()
    print(f"Initial Memory Usage: {metrics.memory_percent:.1f}%")
    
    # Force optimization
    await optimizer.optimize_memory(force=True)
    
    # Return objects
    for agent in agents:
        optimizer.return_object("agents", agent)
    
    # Final metrics
    final_metrics = optimizer.get_memory_metrics()
    print(f"Final Memory Usage: {final_metrics.memory_percent:.1f}%")
    
    # Show statistics
    stats = optimizer.get_optimization_stats()
    print("\nOptimization Statistics:")
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    # Save report
    optimizer.save_metrics_report("/tmp/memory_report.json")
    
    optimizer.stop_monitoring()

if __name__ == "__main__":
    asyncio.run(main())