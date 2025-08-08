"""
Cache management system for Tu Agent.

This module provides intelligent caching capabilities with TTL support,
performance metrics, and configurable eviction policies.
"""

from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass, field
import json
import threading
from collections import OrderedDict

from .config import Config, LoggerMixin, generate_cache_key


@dataclass
class CacheEntry:
    """Cache entry with metadata and TTL support."""
    
    value: Any
    created_at: datetime
    expires_at: datetime
    access_count: int = 0
    last_accessed: Optional[datetime] = None
    size_bytes: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        """Calculate entry size and set initial access time."""
        self.last_accessed = self.created_at
        self.size_bytes = self._calculate_size()
    
    def _calculate_size(self) -> int:
        """Estimate memory size of cached value."""
        try:
            return len(json.dumps(self.value, default=str).encode('utf-8'))
        except (TypeError, ValueError):
            # Fallback for non-serializable objects
            return len(str(self.value).encode('utf-8'))
    
    @property
    def is_expired(self) -> bool:
        """Check if cache entry has expired."""
        return datetime.now() > self.expires_at
    
    @property
    def age_seconds(self) -> float:
        """Get age of cache entry in seconds."""
        return (datetime.now() - self.created_at).total_seconds()


@dataclass
class CacheStats:
    """Cache performance statistics."""
    
    hits: int = 0
    misses: int = 0
    evictions: int = 0
    expired_removals: int = 0
    total_size_bytes: int = 0
    entry_count: int = 0
    
    @property
    def hit_rate(self) -> float:
        """Calculate cache hit rate."""
        total = self.hits + self.misses
        return self.hits / max(1, total)
    
    @property
    def miss_rate(self) -> float:
        """Calculate cache miss rate."""
        return 1.0 - self.hit_rate


class CacheManager(LoggerMixin):
    """
    Advanced cache manager with TTL, size limits, and performance tracking.
    
    Features:
    - TTL-based expiration
    - LRU eviction policy
    - Size-based limits
    - Performance metrics
    - Thread-safe operations
    """
    
    def __init__(self, 
                 default_ttl: int = Config.CACHE_TTL_SECONDS,
                 max_size_mb: int = 10,
                 max_entries: int = 1000):
        """
        Initialize cache manager.
        
        Args:
            default_ttl: Default TTL for cache entries in seconds
            max_size_mb: Maximum cache size in megabytes
            max_entries: Maximum number of cache entries
        """
        self.default_ttl = default_ttl
        self.max_size_bytes = max_size_mb * 1024 * 1024
        self.max_entries = max_entries
        
        # Thread-safe cache storage using OrderedDict for LRU
        self._cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self._lock = threading.RLock()
        
        # Performance statistics
        self.stats = CacheStats()
    
    def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache if not expired.
        
        Args:
            key: Cache key
        
        Returns:
            Cached value if found and not expired, None otherwise
        """
        with self._lock:
            if key in self._cache:
                entry = self._cache[key]
                
                if entry.is_expired:
                    # Remove expired entry
                    self._remove_entry(key, reason="expired")
                    self.stats.expired_removals += 1
                    self.stats.misses += 1
                    self.logger.debug(f"Cache expired: {key}")
                    return None
                
                # Update access statistics
                entry.access_count += 1
                entry.last_accessed = datetime.now()
                
                # Move to end for LRU ordering
                self._cache.move_to_end(key)
                
                self.stats.hits += 1
                self.logger.debug(f"Cache hit: {key}")
                return entry.value
            
            self.stats.misses += 1
            self.logger.debug(f"Cache miss: {key}")
            return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None, 
            metadata: Optional[Dict[str, Any]] = None) -> bool:
        """
        Set value in cache with TTL.
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds (uses default if None)
            metadata: Optional metadata for the entry
        
        Returns:
            True if successfully cached, False otherwise
        """
        ttl = ttl or self.default_ttl
        expires = datetime.now() + timedelta(seconds=ttl)
        
        entry = CacheEntry(
            value=value,
            created_at=datetime.now(),
            expires_at=expires,
            metadata=metadata or {}
        )
        
        with self._lock:
            # Check if adding this entry would exceed limits
            if not self._can_add_entry(entry, key):
                self._evict_entries()
                
                # Check again after eviction
                if not self._can_add_entry(entry, key):
                    self.logger.warning(f"Cannot cache entry {key}: size limits exceeded")
                    return False
            
            # Remove existing entry if updating
            if key in self._cache:
                self._remove_entry(key, reason="update")
            
            # Add new entry
            self._cache[key] = entry
            self.stats.entry_count += 1
            self.stats.total_size_bytes += entry.size_bytes
            
            self.logger.debug(f"Cache set: {key} (TTL: {ttl}s)")
            return True
    
    def delete(self, key: str) -> bool:
        """
        Delete entry from cache.
        
        Args:
            key: Cache key to delete
        
        Returns:
            True if entry was deleted, False if not found
        """
        with self._lock:
            if key in self._cache:
                self._remove_entry(key, reason="manual_delete")
                self.logger.debug(f"Cache deleted: {key}")
                return True
            return False
    
    def clear(self) -> None:
        """Clear all cache entries."""
        with self._lock:
            cleared_count = len(self._cache)
            self._cache.clear()
            self.stats = CacheStats()  # Reset stats
            self.logger.info(f"Cache cleared: {cleared_count} entries removed")
    
    def cleanup_expired(self) -> int:
        """
        Remove all expired entries.
        
        Returns:
            Number of entries removed
        """
        with self._lock:
            expired_keys = [
                key for key, entry in self._cache.items()
                if entry.is_expired
            ]
            
            for key in expired_keys:
                self._remove_entry(key, reason="cleanup_expired")
                self.stats.expired_removals += 1
            
            if expired_keys:
                self.logger.debug(f"Cleanup removed {len(expired_keys)} expired entries")
            
            return len(expired_keys)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get comprehensive cache statistics."""
        with self._lock:
            return {
                "performance": {
                    "hits": self.stats.hits,
                    "misses": self.stats.misses,
                    "hit_rate": self.stats.hit_rate,
                    "miss_rate": self.stats.miss_rate
                },
                "capacity": {
                    "entry_count": self.stats.entry_count,
                    "max_entries": self.max_entries,
                    "total_size_bytes": self.stats.total_size_bytes,
                    "max_size_bytes": self.max_size_bytes,
                    "size_utilization": self.stats.total_size_bytes / max(1, self.max_size_bytes)
                },
                "maintenance": {
                    "evictions": self.stats.evictions,
                    "expired_removals": self.stats.expired_removals
                }
            }
    
    def get_entry_info(self, key: str) -> Optional[Dict[str, Any]]:
        """Get information about a specific cache entry."""
        with self._lock:
            if key in self._cache:
                entry = self._cache[key]
                return {
                    "key": key,
                    "created_at": entry.created_at.isoformat(),
                    "expires_at": entry.expires_at.isoformat(),
                    "age_seconds": entry.age_seconds,
                    "access_count": entry.access_count,
                    "last_accessed": entry.last_accessed.isoformat() if entry.last_accessed else None,
                    "size_bytes": entry.size_bytes,
                    "is_expired": entry.is_expired,
                    "metadata": entry.metadata
                }
            return None
    
    def _can_add_entry(self, entry: CacheEntry, key: str) -> bool:
        """Check if entry can be added without exceeding limits."""
        # Account for potential update
        current_size = self.stats.total_size_bytes
        if key in self._cache:
            current_size -= self._cache[key].size_bytes
        
        # Check size limit
        if current_size + entry.size_bytes > self.max_size_bytes:
            return False
        
        # Check entry count limit
        current_count = self.stats.entry_count
        if key not in self._cache and current_count >= self.max_entries:
            return False
        
        return True
    
    def _evict_entries(self) -> None:
        """Evict entries using LRU policy to make space."""
        target_size = self.max_size_bytes * 0.8  # Leave 20% headroom
        target_count = int(self.max_entries * 0.8)
        
        # First, remove expired entries
        self.cleanup_expired()
        
        # Then evict LRU entries if still over limits
        while (self.stats.total_size_bytes > target_size or 
               self.stats.entry_count > target_count) and self._cache:
            
            # Remove least recently used (first in OrderedDict)
            oldest_key = next(iter(self._cache))
            self._remove_entry(oldest_key, reason="lru_eviction")
            self.stats.evictions += 1
    
    def _remove_entry(self, key: str, reason: str = "unknown") -> None:
        """Remove entry and update statistics."""
        if key in self._cache:
            entry = self._cache.pop(key)
            self.stats.entry_count -= 1
            self.stats.total_size_bytes -= entry.size_bytes
            self.logger.debug(f"Cache entry removed: {key} (reason: {reason})")


# Factory function for creating cache manager
def create_cache_manager(default_ttl: int = Config.CACHE_TTL_SECONDS,
                        max_size_mb: int = 10,
                        max_entries: int = 1000) -> CacheManager:
    """
    Create and configure a cache manager.
    
    Args:
        default_ttl: Default TTL in seconds
        max_size_mb: Maximum cache size in megabytes
        max_entries: Maximum number of entries
    
    Returns:
        Configured cache manager instance
    """
    return CacheManager(
        default_ttl=default_ttl,
        max_size_mb=max_size_mb,
        max_entries=max_entries
    )