"""
In-memory caching module with TTL support and memory management.
Thread-safe implementation for concurrent requests.
"""

import time
import threading
from typing import Any, Optional


class CacheEntry:
    """Represents a single cache entry with expiry tracking."""
    def __init__(self, value: Any, ttl: int):
        self.value = value
        self.created_at = time.time()
        self.expiry_time = self.created_at + ttl
    
    def is_expired(self) -> bool:
        """Check if this entry has expired."""
        return time.time() >= self.expiry_time
    
    def time_to_live(self) -> int:
        """Get remaining TTL in seconds."""
        remaining = int(self.expiry_time - time.time())
        return max(0, remaining)


class InMemoryCache:
    """
    Simple in-memory cache with TTL support, memory limits, and automatic cleanup.
    
    Features:
    - Automatic TTL-based expiry
    - Memory limit enforcement (LRU eviction)
    - Thread-safe operations
    - Cache statistics
    """
    
    def __init__(self, max_size: int = 1000, cleanup_interval: int = 300):
        """
        Initialize cache.
        
        Args:
            max_size: Maximum number of entries before LRU eviction
            cleanup_interval: Seconds between automatic cleanup runs
        """
        self.max_size = max_size
        self.cleanup_interval = cleanup_interval
        self._cache: dict = {}
        self._access_times: dict = {}  # Track last access for LRU
        self._lock = threading.RLock()
        self._stats = {
            "hits": 0,
            "misses": 0,
            "sets": 0,
            "evictions": 0,
            "cleanup_runs": 0,
        }
        self._last_cleanup = time.time()
    
    def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache if it exists and hasn't expired.
        Returns None if not found or expired.
        """
        with self._lock:
            # Clean up expired entries if needed
            if time.time() - self._last_cleanup > self.cleanup_interval:
                self._cleanup_expired()
            
            if key not in self._cache:
                self._stats["misses"] += 1
                return None
            
            entry = self._cache[key]
            if entry.is_expired():
                del self._cache[key]
                if key in self._access_times:
                    del self._access_times[key]
                self._stats["misses"] += 1
                return None
            
            # Update access time for LRU tracking
            self._access_times[key] = time.time()
            self._stats["hits"] += 1
            return entry.value
    
    def set(self, key: str, value: Any, ttl: int = 120):
        """
        Set value in cache with TTL.
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds (default 120)
        """
        with self._lock:
            # Clean up if at capacity
            if len(self._cache) >= self.max_size and key not in self._cache:
                self._evict_lru()
            
            self._cache[key] = CacheEntry(value, ttl)
            self._access_times[key] = time.time()
            self._stats["sets"] += 1
    
    def delete(self, key: str) -> bool:
        """Delete a specific key from cache."""
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                if key in self._access_times:
                    del self._access_times[key]
                return True
            return False
    
    def clear(self):
        """Clear entire cache."""
        with self._lock:
            self._cache.clear()
            self._access_times.clear()
    
    def _cleanup_expired(self):
        """Remove all expired entries."""
        with self._lock:
            expired_keys = [
                key for key, entry in self._cache.items()
                if entry.is_expired()
            ]
            for key in expired_keys:
                del self._cache[key]
                if key in self._access_times:
                    del self._access_times[key]
            
            if expired_keys:
                self._stats["cleanup_runs"] += 1
    
    def _evict_lru(self):
        """Evict least recently used entry."""
        if not self._access_times:
            return
        
        # Find key with oldest access time
        lru_key = min(self._access_times, key=self._access_times.get)
        del self._cache[lru_key]
        del self._access_times[lru_key]
        self._stats["evictions"] += 1
    
    def get_stats(self) -> dict:
        """Get cache statistics."""
        with self._lock:
            total_requests = self._stats["hits"] + self._stats["misses"]
            hit_rate = (
                self._stats["hits"] / total_requests
                if total_requests > 0 else 0
            )
            
            return {
                "size": len(self._cache),
                "max_size": self.max_size,
                "hits": self._stats["hits"],
                "misses": self._stats["misses"],
                "hit_rate": round(hit_rate, 3),
                "total_requests": total_requests,
                "sets": self._stats["sets"],
                "evictions": self._stats["evictions"],
                "cleanup_runs": self._stats["cleanup_runs"],
            }
    
    def get_entries(self) -> list:
        """Get list of all cache entries with details (for monitoring)."""
        with self._lock:
            entries = []
            for key, entry in self._cache.items():
                entries.append({
                    "key": key[:50],  # Truncate long keys
                    "ttl": entry.time_to_live(),
                    "age_seconds": int(time.time() - entry.created_at),
                })
            return entries


# Global cache instance
cache = InMemoryCache(max_size=1000, cleanup_interval=300)


# Convenience functions matching original API
def cache_get(key: str) -> Optional[Any]:
    """Get value from global cache."""
    return cache.get(key)


def cache_set(key: str, value: Any, ttl: int = 120):
    """Set value in global cache."""
    cache.set(key, value, ttl)


def cache_delete(key: str) -> bool:
    """Delete key from global cache."""
    return cache.delete(key)


def cache_clear():
    """Clear entire cache."""
    cache.clear()


def cache_stats() -> dict:
    """Get cache statistics."""
    return cache.get_stats()


def cache_entries() -> list:
    """Get list of cache entries."""
    return cache.get_entries()
