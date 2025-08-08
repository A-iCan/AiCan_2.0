"""
AI/O System Improvements

High-impact improvements for the AI/O system focusing on error handling,
performance, and security enhancements.
"""

import asyncio
import functools
import time
from typing import Dict, Any, Optional, Type, Callable, Union
from dataclasses import dataclass, field
from collections import defaultdict
from contextlib import asynccontextmanager
import logging

# Import existing components
from .core import IOResult, IOContext, IOType, AIOInterface


# Enhanced Error Handling
class AIOError(Exception):
    """Base exception for AI/O operations"""
    def __init__(self, message: str, context: Optional[IOContext] = None, 
                 original_error: Optional[Exception] = None):
        super().__init__(message)
        self.context = context
        self.original_error = original_error
        self.timestamp = time.time()


class ValidationError(AIOError):
    """Validation-specific errors"""
    pass


class ProcessingError(AIOError):
    """Processing-specific errors"""
    pass


class ProtocolError(AIOError):
    """Protocol communication errors"""
    pass


class SecurityError(AIOError):
    """Security violation errors"""
    pass


# Performance Enhancements
@dataclass
class CacheEntry:
    """Cache entry with TTL support"""
    data: Any
    timestamp: float
    ttl: float
    hits: int = 0
    
    @property
    def is_expired(self) -> bool:
        return time.time() - self.timestamp > self.ttl


class AsyncCache:
    """Async-safe caching for I/O operations"""
    
    def __init__(self, max_size: int = 1000, default_ttl: float = 300):
        self._cache: Dict[str, CacheEntry] = {}
        self._max_size = max_size
        self._default_ttl = default_ttl
        self._lock = asyncio.Lock()
        self._stats = defaultdict(int)
    
    async def get(self, key: str) -> Optional[Any]:
        """Get cached value"""
        async with self._lock:
            entry = self._cache.get(key)
            if entry and not entry.is_expired:
                entry.hits += 1
                self._stats['hits'] += 1
                return entry.data
            elif entry:
                # Remove expired entry
                del self._cache[key]
            self._stats['misses'] += 1
            return None
    
    async def set(self, key: str, value: Any, ttl: Optional[float] = None) -> None:
        """Set cached value"""
        async with self._lock:
            # Evict oldest entries if at capacity
            if len(self._cache) >= self._max_size:
                oldest_key = min(self._cache.keys(), 
                               key=lambda k: self._cache[k].timestamp)
                del self._cache[oldest_key]
                self._stats['evictions'] += 1
            
            self._cache[key] = CacheEntry(
                data=value,
                timestamp=time.time(),
                ttl=ttl or self._default_ttl
            )
    
    def get_stats(self) -> Dict[str, int]:
        """Get cache statistics"""
        return dict(self._stats)


class ConnectionPool:
    """Connection pooling for protocol adapters"""
    
    def __init__(self, max_connections: int = 10):
        self._pools: Dict[str, asyncio.Queue] = {}
        self._max_connections = max_connections
        self._active: Dict[str, int] = defaultdict(int)
        self._lock = asyncio.Lock()
    
    @asynccontextmanager
    async def acquire(self, protocol: str, factory: Callable):
        """Acquire connection from pool"""
        async with self._lock:
            if protocol not in self._pools:
                self._pools[protocol] = asyncio.Queue(maxsize=self._max_connections)
        
        pool = self._pools[protocol]
        connection = None
        
        try:
            # Try to get existing connection
            try:
                connection = pool.get_nowait()
            except asyncio.QueueEmpty:
                # Create new if under limit
                if self._active[protocol] < self._max_connections:
                    connection = await factory()
                    self._active[protocol] += 1
                else:
                    # Wait for available connection
                    connection = await pool.get()
            
            yield connection
            
        finally:
            # Return to pool
            if connection:
                try:
                    pool.put_nowait(connection)
                except asyncio.QueueFull:
                    # Pool is full, close connection
                    if hasattr(connection, 'close'):
                        await connection.close()
                    self._active[protocol] -= 1


# Security Enhancements
class RateLimiter:
    """Rate limiting for I/O operations"""
    
    def __init__(self, max_requests: int = 100, window: float = 60.0):
        self._max_requests = max_requests
        self._window = window
        self._requests: Dict[str, list] = defaultdict(list)
        self._lock = asyncio.Lock()
    
    async def check_limit(self, key: str) -> bool:
        """Check if request is within rate limit"""
        async with self._lock:
            now = time.time()
            # Clean old requests
            self._requests[key] = [
                t for t in self._requests[key] 
                if now - t < self._window
            ]
            
            if len(self._requests[key]) >= self._max_requests:
                return False
            
            self._requests[key].append(now)
            return True
    
    async def wait_if_limited(self, key: str) -> None:
        """Wait if rate limited"""
        while not await self.check_limit(key):
            await asyncio.sleep(1.0)


# Enhanced Pipeline with Circuit Breaker
class CircuitBreaker:
    """Circuit breaker pattern for fault tolerance"""
    
    def __init__(self, failure_threshold: int = 5, recovery_timeout: float = 60.0):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self._failures = 0
        self._last_failure_time = 0
        self._state = "closed"  # closed, open, half-open
    
    async def call(self, func: Callable, *args, **kwargs):
        """Execute function with circuit breaker protection"""
        if self._state == "open":
            if time.time() - self._last_failure_time > self.recovery_timeout:
                self._state = "half-open"
            else:
                raise ProcessingError("Circuit breaker is open")
        
        try:
            result = await func(*args, **kwargs)
            if self._state == "half-open":
                self._state = "closed"
                self._failures = 0
            return result
            
        except Exception as e:
            self._failures += 1
            self._last_failure_time = time.time()
            
            if self._failures >= self.failure_threshold:
                self._state = "open"
            
            raise


# Retry Decorator with Exponential Backoff
def async_retry(max_attempts: int = 3, backoff_factor: float = 2.0, 
                exceptions: tuple = (Exception,)):
    """Async retry decorator with exponential backoff"""
    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(max_attempts):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < max_attempts - 1:
                        wait_time = backoff_factor ** attempt
                        await asyncio.sleep(wait_time)
            
            raise ProcessingError(
                f"Failed after {max_attempts} attempts",
                original_error=last_exception
            )
        
        return wrapper
    return decorator


# Enhanced Metrics Collection
@dataclass
class IOMetrics:
    """Comprehensive metrics for I/O operations"""
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    total_bytes_processed: int = 0
    processing_times: list = field(default_factory=list)
    error_counts: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    
    def record_request(self, success: bool, bytes_processed: int = 0, 
                      processing_time: float = 0, error_type: Optional[str] = None):
        """Record request metrics"""
        self.total_requests += 1
        if success:
            self.successful_requests += 1
        else:
            self.failed_requests += 1
            if error_type:
                self.error_counts[error_type] += 1
        
        self.total_bytes_processed += bytes_processed
        if processing_time > 0:
            self.processing_times.append(processing_time)
    
    @property
    def success_rate(self) -> float:
        """Calculate success rate"""
        if self.total_requests == 0:
            return 0.0
        return self.successful_requests / self.total_requests
    
    @property
    def avg_processing_time(self) -> float:
        """Calculate average processing time"""
        if not self.processing_times:
            return 0.0
        return sum(self.processing_times) / len(self.processing_times)


# Enhanced Base Classes
class EnhancedAIOInterface(AIOInterface):
    """Enhanced AIO interface with caching and metrics"""
    
    def __init__(self, name: str = "EnhancedAIO"):
        super().__init__(name)
        self.cache = AsyncCache()
        self.metrics = IOMetrics()
        self.rate_limiter = RateLimiter()
    
    @async_retry(max_attempts=3, exceptions=(ProcessingError,))
    async def process_with_retry(self, data: Any, context: IOContext) -> IOResult:
        """Process with automatic retry"""
        return await self.process(data, context)
    
    async def process_cached(self, data: Any, context: IOContext, 
                           cache_key: Optional[str] = None) -> IOResult:
        """Process with caching support"""
        if cache_key:
            cached = await self.cache.get(cache_key)
            if cached:
                return cached
        
        result = await self.process(data, context)
        
        if cache_key and result.success:
            await self.cache.set(cache_key, result)
        
        return result


# Testing Improvements
class MockIOContext:
    """Mock context for testing"""
    @staticmethod
    def create(io_type: IOType = IOType.TEXT, **kwargs) -> IOContext:
        """Create mock IO context"""
        from .core import IOMetadata, SecurityLevel
        
        metadata = IOMetadata(
            io_type=io_type,
            security_level=kwargs.get('security_level', SecurityLevel.MEDIUM),
            **{k: v for k, v in kwargs.items() if k != 'security_level'}
        )
        
        return IOContext(
            metadata=metadata,
            agent_id="test_agent",
            tu_approved=kwargs.get('tu_approved', True)
        )


class AsyncTestHelper:
    """Helper for async testing"""
    
    @staticmethod
    async def assert_completes_within(coro, timeout: float = 5.0):
        """Assert coroutine completes within timeout"""
        try:
            return await asyncio.wait_for(coro, timeout=timeout)
        except asyncio.TimeoutError:
            raise AssertionError(f"Coroutine did not complete within {timeout}s")
    
    @staticmethod
    async def gather_with_errors(*coros):
        """Gather results including errors"""
        results = []
        for coro in coros:
            try:
                result = await coro
                results.append(('success', result))
            except Exception as e:
                results.append(('error', e))
        return results