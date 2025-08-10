#!/usr/bin/env python3
"""
Advanced Analysis Caching System for AiCan Coding Agents
Provides intelligent caching for file analysis to improve performance and reduce redundant work.
"""

import hashlib
import json
import logging
import os
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, Optional, Set, List, Tuple
from dataclasses import dataclass, asdict
import threading

logger = logging.getLogger(__name__)


@dataclass
class CacheEntry:
    """Represents a cached analysis result"""
    file_path: str
    file_hash: str
    analysis_result: Dict[str, Any]
    created_at: datetime
    last_accessed: datetime
    access_count: int = 0
    file_size: int = 0
    
    def is_expired(self, max_age_hours: int = 24) -> bool:
        """Check if cache entry is expired"""
        return datetime.now() - self.created_at > timedelta(hours=max_age_hours)
    
    def update_access(self):
        """Update access statistics"""
        self.last_accessed = datetime.now()
        self.access_count += 1


class IntelligentAnalysisCache:
    """
    Advanced caching system for code analysis results with:
    - File content hashing for invalidation
    - LRU eviction with smart cleanup
    - Persistent storage with compression
    - Thread-safe operations
    - Automatic memory management
    """
    
    def __init__(self, 
                 cache_dir: str = "/tmp/aican_analysis_cache",
                 max_entries: int = 10000,
                 max_memory_mb: int = 500,
                 max_age_hours: int = 24):
        """
        Initialize the intelligent analysis cache
        
        Args:
            cache_dir: Directory to store cache files
            max_entries: Maximum number of cache entries
            max_memory_mb: Maximum memory usage in MB
            max_age_hours: Maximum age of cache entries in hours
        """
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        self.max_entries = max_entries
        self.max_memory_mb = max_memory_mb
        self.max_age_hours = max_age_hours
        
        # In-memory cache for fast access
        self._cache: Dict[str, CacheEntry] = {}
        self._lock = threading.RLock()
        
        # Statistics
        self.stats = {
            "hits": 0,
            "misses": 0,
            "evictions": 0,
            "memory_cleanups": 0,
            "cache_saves": 0,
            "cache_loads": 0
        }
        
        # Load existing cache
        self._load_cache()
        
        logger.info(f"Analysis cache initialized with {len(self._cache)} entries")
    
    def get_cache_key(self, file_path: str, analysis_type: str = "full") -> str:
        """Generate cache key for file and analysis type"""
        return f"{file_path}:{analysis_type}"
    
    def get_file_hash(self, file_path: str) -> Optional[str]:
        """Calculate hash of file content for cache invalidation"""
        try:
            with open(file_path, 'rb') as f:
                content = f.read()
                return hashlib.sha256(content).hexdigest()
        except Exception as e:
            logger.warning(f"Could not hash file {file_path}: {e}")
            return None
    
    def get_analysis(self, file_path: str, analysis_type: str = "full") -> Optional[Dict[str, Any]]:
        """
        Get cached analysis result if valid
        
        Args:
            file_path: Path to the file
            analysis_type: Type of analysis (full, security, performance, etc.)
            
        Returns:
            Cached analysis result or None if not found/invalid
        """
        cache_key = self.get_cache_key(file_path, analysis_type)
        
        with self._lock:
            entry = self._cache.get(cache_key)
            
            if not entry:
                self.stats["misses"] += 1
                return None
            
            # Check if file has been modified
            current_hash = self.get_file_hash(file_path)
            if not current_hash or current_hash != entry.file_hash:
                # File modified, invalidate cache
                del self._cache[cache_key]
                self.stats["misses"] += 1
                logger.debug(f"Cache miss (file modified): {file_path}")
                return None
            
            # Check if entry is expired
            if entry.is_expired(self.max_age_hours):
                del self._cache[cache_key]
                self.stats["misses"] += 1
                logger.debug(f"Cache miss (expired): {file_path}")
                return None
            
            # Valid cache hit
            entry.update_access()
            self.stats["hits"] += 1
            logger.debug(f"Cache hit: {file_path}")
            return entry.analysis_result
    
    def store_analysis(self, file_path: str, analysis_result: Dict[str, Any], 
                      analysis_type: str = "full") -> bool:
        """
        Store analysis result in cache
        
        Args:
            file_path: Path to the file
            analysis_result: Analysis result to cache
            analysis_type: Type of analysis
            
        Returns:
            True if stored successfully
        """
        try:
            cache_key = self.get_cache_key(file_path, analysis_type)
            file_hash = self.get_file_hash(file_path)
            
            if not file_hash:
                return False
            
            # Get file size
            try:
                file_size = os.path.getsize(file_path)
            except OSError:
                file_size = 0
            
            entry = CacheEntry(
                file_path=file_path,
                file_hash=file_hash,
                analysis_result=analysis_result,
                created_at=datetime.now(),
                last_accessed=datetime.now(),
                access_count=1,
                file_size=file_size
            )
            
            with self._lock:
                self._cache[cache_key] = entry
                
                # Check if cleanup needed
                if len(self._cache) > self.max_entries:
                    self._cleanup_old_entries()
                
                if self._get_memory_usage_mb() > self.max_memory_mb:
                    self._cleanup_by_memory()
            
            logger.debug(f"Cached analysis: {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error storing cache entry: {e}")
            return False
    
    def invalidate_file(self, file_path: str) -> int:
        """
        Invalidate all cache entries for a specific file
        
        Args:
            file_path: Path to the file
            
        Returns:
            Number of entries invalidated
        """
        invalidated = 0
        
        with self._lock:
            keys_to_remove = [
                key for key in self._cache.keys()
                if key.startswith(f"{file_path}:")
            ]
            
            for key in keys_to_remove:
                del self._cache[key]
                invalidated += 1
        
        logger.debug(f"Invalidated {invalidated} cache entries for {file_path}")
        return invalidated
    
    def invalidate_directory(self, dir_path: str) -> int:
        """
        Invalidate all cache entries for files in a directory
        
        Args:
            dir_path: Path to the directory
            
        Returns:
            Number of entries invalidated
        """
        invalidated = 0
        dir_path = os.path.abspath(dir_path)
        
        with self._lock:
            keys_to_remove = []
            for key, entry in self._cache.items():
                if os.path.abspath(entry.file_path).startswith(dir_path):
                    keys_to_remove.append(key)
            
            for key in keys_to_remove:
                del self._cache[key]
                invalidated += 1
        
        logger.debug(f"Invalidated {invalidated} cache entries for directory {dir_path}")
        return invalidated
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        with self._lock:
            total_requests = self.stats["hits"] + self.stats["misses"]
            hit_rate = (self.stats["hits"] / total_requests * 100) if total_requests > 0 else 0
            
            return {
                "entries": len(self._cache),
                "memory_usage_mb": self._get_memory_usage_mb(),
                "hit_rate_percent": round(hit_rate, 2),
                "stats": self.stats.copy(),
                "max_entries": self.max_entries,
                "max_memory_mb": self.max_memory_mb
            }
    
    def _get_memory_usage_mb(self) -> float:
        """Estimate memory usage of cache"""
        try:
            total_size = 0
            for entry in self._cache.values():
                # Rough estimate of memory usage
                result_size = len(json.dumps(entry.analysis_result, default=str).encode('utf-8'))
                total_size += result_size + 1000  # Add overhead for entry structure
            
            return total_size / (1024 * 1024)  # Convert to MB
        except Exception:
            return 0.0
    
    def _cleanup_old_entries(self):
        """Remove old entries based on LRU"""
        if len(self._cache) <= self.max_entries:
            return
        
        # Sort by last access time
        entries = list(self._cache.items())
        entries.sort(key=lambda x: x[1].last_accessed)
        
        # Remove oldest entries
        to_remove = len(entries) - self.max_entries + 100  # Remove extra for buffer
        for key, _ in entries[:to_remove]:
            del self._cache[key]
            self.stats["evictions"] += 1
        
        logger.debug(f"Cleaned up {to_remove} old cache entries")
    
    def _cleanup_by_memory(self):
        """Remove entries to reduce memory usage"""
        # Remove largest entries first
        entries = list(self._cache.items())
        entries.sort(key=lambda x: len(json.dumps(x[1].analysis_result, default=str)), reverse=True)
        
        removed = 0
        for key, _ in entries:
            if self._get_memory_usage_mb() <= self.max_memory_mb * 0.8:  # Target 80% of max
                break
            del self._cache[key]
            removed += 1
        
        self.stats["memory_cleanups"] += 1
        logger.debug(f"Memory cleanup removed {removed} cache entries")
    
    def _load_cache(self):
        """Load cache from disk"""
        cache_file = self.cache_dir / "analysis_cache.json"
        
        if not cache_file.exists():
            return
        
        try:
            with open(cache_file, 'r') as f:
                data = json.load(f)
            
            for key, entry_data in data.items():
                # Convert datetime strings back to datetime objects
                entry_data['created_at'] = datetime.fromisoformat(entry_data['created_at'])
                entry_data['last_accessed'] = datetime.fromisoformat(entry_data['last_accessed'])
                
                entry = CacheEntry(**entry_data)
                
                # Only load if not expired
                if not entry.is_expired(self.max_age_hours):
                    self._cache[key] = entry
            
            self.stats["cache_loads"] += 1
            logger.info(f"Loaded {len(self._cache)} cache entries from disk")
            
        except Exception as e:
            logger.warning(f"Could not load cache from disk: {e}")
    
    def save_cache(self):
        """Save cache to disk"""
        cache_file = self.cache_dir / "analysis_cache.json"
        
        try:
            with self._lock:
                # Convert cache to serializable format
                serializable_cache = {}
                for key, entry in self._cache.items():
                    entry_dict = asdict(entry)
                    # Convert datetime objects to strings
                    entry_dict['created_at'] = entry.created_at.isoformat()
                    entry_dict['last_accessed'] = entry.last_accessed.isoformat()
                    serializable_cache[key] = entry_dict
            
            with open(cache_file, 'w') as f:
                json.dump(serializable_cache, f, indent=2)
            
            self.stats["cache_saves"] += 1
            logger.debug(f"Saved {len(serializable_cache)} cache entries to disk")
            
        except Exception as e:
            logger.error(f"Could not save cache to disk: {e}")
    
    def clear_cache(self):
        """Clear all cache entries"""
        with self._lock:
            cleared = len(self._cache)
            self._cache.clear()
        
        logger.info(f"Cleared {cleared} cache entries")
    
    def __del__(self):
        """Save cache when object is destroyed"""
        try:
            self.save_cache()
        except Exception:
            pass


# Global cache instance
_global_cache = None


def get_analysis_cache() -> IntelligentAnalysisCache:
    """Get the global analysis cache instance"""
    global _global_cache
    if _global_cache is None:
        _global_cache = IntelligentAnalysisCache()
    return _global_cache


def clear_global_cache():
    """Clear the global cache"""
    global _global_cache
    if _global_cache:
        _global_cache.clear_cache()
        _global_cache = None