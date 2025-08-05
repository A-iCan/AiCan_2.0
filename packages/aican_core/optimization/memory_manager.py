"""
Memory Optimization and Resource Management System

Addresses critical memory pressure issues identified in production deployment.
Implements automatic cleanup, pooling, and garbage collection strategies.
"""

import gc
import os
import psutil
import asyncio
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from pathlib import Path
from contextlib import contextmanager
from collections import defaultdict
import weakref
import threading

logger = logging.getLogger(__name__)


class MemoryManager:
    """Centralized memory management system with automatic optimization."""
    
    def __init__(self):
        self.start_time = datetime.now()
        self.cleanup_interval = 300  # 5 minutes
        self.gc_threshold = 75.0  # Trigger GC at 75% memory usage
        self.critical_threshold = 85.0  # Critical memory threshold
        self.last_cleanup = datetime.now()
        self.cleanup_stats = defaultdict(int)
        self.resource_pools = {}
        self.weak_refs = weakref.WeakValueDictionary()
        self._running = False
        self._cleanup_task = None
        
    async def start(self):
        """Start the memory management service."""
        self._running = True
        self._cleanup_task = asyncio.create_task(self._periodic_cleanup())
        logger.info("Memory manager started with cleanup interval: %d seconds", self.cleanup_interval)
        
    async def stop(self):
        """Stop the memory management service."""
        self._running = False
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
        logger.info("Memory manager stopped")
        
    async def _periodic_cleanup(self):
        """Run periodic memory cleanup."""
        while self._running:
            try:
                await asyncio.sleep(self.cleanup_interval)
                await self.optimize_memory()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Error in periodic cleanup: %s", e)
                
    async def optimize_memory(self) -> Dict[str, Any]:
        """Perform comprehensive memory optimization."""
        start_memory = self.get_memory_usage()
        results = {
            "timestamp": datetime.now().isoformat(),
            "before_memory_percent": start_memory["percent"],
            "optimizations": []
        }
        
        # Check if optimization is needed
        if start_memory["percent"] < 70:
            results["status"] = "skipped"
            results["reason"] = "Memory usage below threshold"
            return results
            
        # Run garbage collection
        gc_result = self._run_garbage_collection()
        results["optimizations"].append(gc_result)
        
        # Clear caches
        cache_result = await self._clear_caches()
        results["optimizations"].append(cache_result)
        
        # Clean up pools
        pool_result = self._cleanup_resource_pools()
        results["optimizations"].append(pool_result)
        
        # Release weak references
        weak_ref_result = self._cleanup_weak_refs()
        results["optimizations"].append(weak_ref_result)
        
        # Final memory check
        end_memory = self.get_memory_usage()
        results["after_memory_percent"] = end_memory["percent"]
        
        # Fix: Use available memory increase instead of used memory decrease
        # Python GC can expand heap during collection, so "used" may increase
        # Available memory increase is the true indicator of freed memory
        memory_freed_bytes = end_memory["available"] - start_memory["available"]
        results["memory_freed_mb"] = max(0, memory_freed_bytes / (1024 * 1024))
        results["status"] = "completed"
        
        # Log results
        logger.info(
            "Memory optimization completed: %.1f%% -> %.1f%% (freed %.1f MB)",
            start_memory["percent"],
            end_memory["percent"],
            results["memory_freed_mb"]
        )
        
        # Update stats
        self.cleanup_stats["total_runs"] += 1
        self.cleanup_stats["total_memory_freed_mb"] += results["memory_freed_mb"]
        self.last_cleanup = datetime.now()
        
        return results
        
    def _run_garbage_collection(self) -> Dict[str, Any]:
        """Force garbage collection."""
        before = len(gc.get_objects())
        collected = gc.collect()
        after = len(gc.get_objects())
        
        return {
            "operation": "garbage_collection",
            "objects_before": before,
            "objects_after": after,
            "objects_collected": collected
        }
        
    async def _clear_caches(self) -> Dict[str, Any]:
        """Clear application caches."""
        cleared = 0
        
        # Clear Python's internal caches
        try:
            import functools
            functools._lru_cache_clear_all()
            cleared += 1
        except:
            pass
            
        # Clear compiled regex cache
        try:
            import re
            re.purge()
            cleared += 1
        except:
            pass
            
        # Clear logging cache
        try:
            logging._handlers.clear()
            logging._handlerList.clear()
            cleared += 1
        except:
            pass
            
        return {
            "operation": "cache_clearing",
            "caches_cleared": cleared
        }
        
    def _cleanup_resource_pools(self) -> Dict[str, Any]:
        """Clean up resource pools."""
        pools_cleaned = 0
        connections_closed = 0
        
        for pool_name, pool in list(self.resource_pools.items()):
            try:
                if hasattr(pool, 'close_all'):
                    closed = pool.close_all()
                    connections_closed += closed
                    pools_cleaned += 1
                elif hasattr(pool, 'clear'):
                    pool.clear()
                    pools_cleaned += 1
            except Exception as e:
                logger.error("Error cleaning pool %s: %s", pool_name, e)
                
        return {
            "operation": "pool_cleanup",
            "pools_cleaned": pools_cleaned,
            "connections_closed": connections_closed
        }
        
    def _cleanup_weak_refs(self) -> Dict[str, Any]:
        """Clean up weak references."""
        before = len(self.weak_refs)
        # Accessing the dictionary triggers cleanup of dead references
        _ = list(self.weak_refs.keys())
        after = len(self.weak_refs)
        
        return {
            "operation": "weak_ref_cleanup",
            "refs_before": before,
            "refs_after": after,
            "refs_cleaned": before - after
        }
        
    def get_memory_usage(self) -> Dict[str, Any]:
        """Get current memory usage statistics."""
        memory = psutil.virtual_memory()
        process = psutil.Process()
        
        return {
            "percent": memory.percent,
            "used": memory.used,
            "available": memory.available,
            "total": memory.total,
            "process_rss": process.memory_info().rss,
            "process_percent": process.memory_percent()
        }
        
    def register_pool(self, name: str, pool: Any):
        """Register a resource pool for management."""
        self.resource_pools[name] = pool
        logger.info("Registered resource pool: %s", name)
        
    def unregister_pool(self, name: str):
        """Unregister a resource pool."""
        if name in self.resource_pools:
            del self.resource_pools[name]
            logger.info("Unregistered resource pool: %s", name)
            
    def track_object(self, key: str, obj: Any):
        """Track an object with weak reference."""
        self.weak_refs[key] = obj
        
    @contextmanager
    def memory_limit(self, limit_mb: int):
        """Context manager to enforce memory limits."""
        import resource
        
        # Get current limits
        soft, hard = resource.getrlimit(resource.RLIMIT_AS)
        
        # Set new limit
        limit_bytes = limit_mb * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (limit_bytes, hard))
        
        try:
            yield
        finally:
            # Restore original limits
            resource.setrlimit(resource.RLIMIT_AS, (soft, hard))
            
    def get_stats(self) -> Dict[str, Any]:
        """Get memory management statistics."""
        memory = self.get_memory_usage()
        
        return {
            "current_memory": memory,
            "cleanup_stats": dict(self.cleanup_stats),
            "last_cleanup": self.last_cleanup.isoformat(),
            "resource_pools": list(self.resource_pools.keys()),
            "weak_refs_count": len(self.weak_refs),
            "uptime": str(datetime.now() - self.start_time)
        }


class ConnectionPool:
    """Generic connection pool with automatic cleanup."""
    
    def __init__(self, factory, max_size: int = 10, max_idle_time: int = 300):
        self.factory = factory
        self.max_size = max_size
        self.max_idle_time = max_idle_time
        self.pool = []
        self.in_use = set()
        self.lock = threading.Lock()
        self.created = 0
        
    def acquire(self):
        """Acquire a connection from the pool."""
        with self.lock:
            # Try to get from pool
            while self.pool:
                conn, last_used = self.pool.pop()
                if (datetime.now() - last_used).seconds < self.max_idle_time:
                    self.in_use.add(conn)
                    return conn
                else:
                    # Connection too old, close it
                    self._close_connection(conn)
                    self.created -= 1
                    
            # Create new connection if under limit
            if self.created < self.max_size:
                conn = self.factory()
                self.created += 1
                self.in_use.add(conn)
                return conn
                
            raise Exception("Connection pool exhausted")
            
    def release(self, conn):
        """Release a connection back to the pool."""
        with self.lock:
            if conn in self.in_use:
                self.in_use.remove(conn)
                self.pool.append((conn, datetime.now()))
                
    def close_all(self) -> int:
        """Close all connections in the pool."""
        closed = 0
        with self.lock:
            # Close pooled connections
            while self.pool:
                conn, _ = self.pool.pop()
                self._close_connection(conn)
                closed += 1
                
            # Close in-use connections
            for conn in list(self.in_use):
                self._close_connection(conn)
                closed += 1
                
            self.in_use.clear()
            self.created = 0
            
        return closed
        
    def _close_connection(self, conn):
        """Close a single connection."""
        try:
            if hasattr(conn, 'close'):
                conn.close()
            elif hasattr(conn, 'disconnect'):
                conn.disconnect()
        except Exception as e:
            logger.error("Error closing connection: %s", e)
            
    def get_stats(self) -> Dict[str, Any]:
        """Get pool statistics."""
        with self.lock:
            return {
                "created": self.created,
                "available": len(self.pool),
                "in_use": len(self.in_use),
                "max_size": self.max_size
            }


# Global memory manager instance
memory_manager = MemoryManager()


async def initialize_memory_management():
    """Initialize the memory management system."""
    await memory_manager.start()
    logger.info("Memory management system initialized")
    
    # Register cleanup handler
    import atexit
    atexit.register(lambda: asyncio.run(memory_manager.stop()))
    
    return memory_manager