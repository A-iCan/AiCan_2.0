#!/usr/bin/env python3
"""
Efficient Base Agent Architecture
Consolidates common patterns and provides optimal performance baseline
"""

import asyncio
import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Union, Callable
from contextlib import asynccontextmanager
import weakref
from functools import wraps, lru_cache
from concurrent.futures import ThreadPoolExecutor
import psutil
import json

# Performance monitoring decorator
def monitor_performance(func):
    """Decorator to monitor method performance"""
    @wraps(func)
    async def async_wrapper(self, *args, **kwargs):
        start_time = time.time()
        start_memory = psutil.Process().memory_info().rss / 1024 / 1024
        
        try:
            result = await func(self, *args, **kwargs)
            self._record_performance(func.__name__, time.time() - start_time, True)
            return result
        except Exception as e:
            self._record_performance(func.__name__, time.time() - start_time, False)
            raise
        finally:
            end_memory = psutil.Process().memory_info().rss / 1024 / 1024
            if hasattr(self, '_memory_usage'):
                self._memory_usage.append(end_memory - start_memory)
    
    @wraps(func)
    def sync_wrapper(self, *args, **kwargs):
        start_time = time.time()
        try:
            result = func(self, *args, **kwargs)
            self._record_performance(func.__name__, time.time() - start_time, True)
            return result
        except Exception as e:
            self._record_performance(func.__name__, time.time() - start_time, False)
            raise
    
    return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper

@dataclass
class AgentConfig:
    """Centralized agent configuration"""
    name: str
    max_concurrent_tasks: int = 5
    memory_limit_mb: int = 512
    timeout_seconds: int = 300
    retry_attempts: int = 3
    cache_ttl_seconds: int = 3600
    enable_monitoring: bool = True
    log_level: str = "INFO"

@dataclass
class TaskResult:
    """Standardized task result structure"""
    success: bool
    data: Any = None
    error: Optional[str] = None
    execution_time: float = 0.0
    memory_used: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)

class ResourceManager:
    """Efficient resource management with pooling and limits"""
    
    def __init__(self, config: AgentConfig):
        self.config = config
        self._semaphore = asyncio.Semaphore(config.max_concurrent_tasks)
        self._executor = ThreadPoolExecutor(max_workers=config.max_concurrent_tasks)
        self._connection_pool = {}
        self._cache = {}
        self._cache_timestamps = {}
        
    @asynccontextmanager
    async def acquire_resource(self):
        """Context manager for resource acquisition"""
        async with self._semaphore:
            yield self
            
    def get_cached(self, key: str) -> Optional[Any]:
        """Get cached value if not expired"""
        if key in self._cache:
            if time.time() - self._cache_timestamps[key] < self.config.cache_ttl_seconds:
                return self._cache[key]
            else:
                # Expired cache entry
                del self._cache[key]
                del self._cache_timestamps[key]
        return None
        
    def set_cache(self, key: str, value: Any):
        """Set cached value with timestamp"""
        self._cache[key] = value
        self._cache_timestamps[key] = time.time()
        
    def cleanup(self):
        """Cleanup resources"""
        self._executor.shutdown(wait=False)
        self._cache.clear()
        self._cache_timestamps.clear()

class EfficientBaseAgent(ABC):
    """
    Efficient base agent with optimized performance patterns
    Reduces memory usage and improves execution speed
    """
    
    def __init__(self, config: AgentConfig):
        self.config = config
        self.logger = self._setup_logging()
        self.resource_manager = ResourceManager(config)
        
        # Performance tracking
        self._performance_metrics = []
        self._memory_usage = []
        self._task_count = 0
        self._error_count = 0
        
        # Weak reference registry for cleanup
        self._registry = weakref.WeakValueDictionary()
        
    def _setup_logging(self) -> logging.Logger:
        """Setup optimized logging"""
        logger = logging.getLogger(f"aican.{self.config.name}")
        logger.setLevel(getattr(logging, self.config.log_level))
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            
        return logger
        
    def _record_performance(self, method: str, duration: float, success: bool):
        """Record performance metrics efficiently"""
        self._performance_metrics.append({
            'method': method,
            'duration': duration,
            'success': success,
            'timestamp': time.time()
        })
        
        # Keep only last 100 metrics to prevent memory growth
        if len(self._performance_metrics) > 100:
            self._performance_metrics = self._performance_metrics[-100:]
            
        if success:
            self._task_count += 1
        else:
            self._error_count += 1
    
    @abstractmethod
    async def execute_task(self, task_data: Dict[str, Any]) -> TaskResult:
        """Execute a specific task - must be implemented by subclasses"""
        pass
    
    @abstractmethod
    def get_capabilities(self) -> List[str]:
        """Return list of agent capabilities"""
        pass
    
    @monitor_performance
    async def process_request(self, request: Dict[str, Any]) -> TaskResult:
        """Main request processing with resource management"""
        async with self.resource_manager.acquire_resource():
            try:
                # Check cache first
                cache_key = self._generate_cache_key(request)
                cached_result = self.resource_manager.get_cached(cache_key)
                if cached_result:
                    return cached_result
                
                # Execute task
                result = await self.execute_task(request)
                
                # Cache successful results
                if result.success:
                    self.resource_manager.set_cache(cache_key, result)
                
                return result
                
            except Exception as e:
                self.logger.error(f"Task execution failed: {str(e)}")
                return TaskResult(
                    success=False,
                    error=str(e),
                    metadata={'agent': self.config.name}
                )
    
    def _generate_cache_key(self, request: Dict[str, Any]) -> str:
        """Generate cache key from request"""
        # Simple hash-based cache key
        import hashlib
        key_data = json.dumps(request, sort_keys=True)
        return hashlib.md5(key_data.encode()).hexdigest()
    
    @lru_cache(maxsize=128)
    def get_agent_info(self) -> Dict[str, Any]:
        """Cached agent information"""
        return {
            'name': self.config.name,
            'capabilities': self.get_capabilities(),
            'max_concurrent_tasks': self.config.max_concurrent_tasks,
            'memory_limit_mb': self.config.memory_limit_mb
        }
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get current performance metrics"""
        if not self._performance_metrics:
            return {}
            
        avg_duration = sum(m['duration'] for m in self._performance_metrics) / len(self._performance_metrics)
        success_rate = self._task_count / (self._task_count + self._error_count) if (self._task_count + self._error_count) > 0 else 0
        
        return {
            'avg_execution_time': avg_duration,
            'success_rate': success_rate,
            'total_tasks': self._task_count,
            'error_count': self._error_count,
            'avg_memory_usage': sum(self._memory_usage) / len(self._memory_usage) if self._memory_usage else 0,
            'cache_hit_ratio': len(self.resource_manager._cache) / max(self._task_count, 1)
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check"""
        process = psutil.Process()
        memory_info = process.memory_info()
        
        return {
            'status': 'healthy',
            'memory_usage_mb': memory_info.rss / 1024 / 1024,
            'memory_limit_mb': self.config.memory_limit_mb,
            'cpu_percent': process.cpu_percent(),
            'active_tasks': self.config.max_concurrent_tasks - self.resource_manager._semaphore._value,
            'cache_size': len(self.resource_manager._cache),
            'performance_metrics': self.get_performance_metrics()
        }
    
    async def shutdown(self):
        """Graceful shutdown with resource cleanup"""
        self.logger.info(f"Shutting down agent: {self.config.name}")
        self.resource_manager.cleanup()
        
        # Clear caches
        self.get_agent_info.cache_clear()
        self._performance_metrics.clear()
        self._memory_usage.clear()
        
    def __del__(self):
        """Ensure cleanup on deletion"""
        try:
            self.resource_manager.cleanup()
        except:
            pass  # Ignore cleanup errors during deletion

class AgentFactory:
    """Factory for creating optimized agent instances"""
    
    _agent_registry = {}
    
    @classmethod
    def register_agent_type(cls, agent_type: str, agent_class: type):
        """Register a new agent type"""
        cls._agent_registry[agent_type] = agent_class
    
    @classmethod
    def create_agent(cls, agent_type: str, config: AgentConfig) -> EfficientBaseAgent:
        """Create an agent instance"""
        if agent_type not in cls._agent_registry:
            raise ValueError(f"Unknown agent type: {agent_type}")
        
        agent_class = cls._agent_registry[agent_type]
        return agent_class(config)
    
    @classmethod
    def get_available_types(cls) -> List[str]:
        """Get list of available agent types"""
        return list(cls._agent_registry.keys())

# Example specialized agent implementations will inherit from EfficientBaseAgent
# This provides a clean, efficient foundation for all agents in the system