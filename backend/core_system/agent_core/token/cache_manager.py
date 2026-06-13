"""
Cache Manager for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Cache Manager
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.7.2: สร้าง Request Optimization
"""

import time
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from collections import OrderedDict
import logging

logger = logging.getLogger(__name__)


@dataclass
class CacheEntry:
    """Cache entry"""
    key: str
    value: Any
    created_at: float
    last_accessed: float
    access_count: int
    ttl: float


class CacheManager:
    """
    Cache Manager for multi-level caching
    
    Implements:
    - Multi-level caching
    - Cache invalidation
    - Cache warming
    - Cache analytics
    """
    
    def __init__(self, manager_id: str):
        self._manager_id = manager_id
        
        # Multi-level cache (L1: in-memory, L2: persistent)
        self._l1_cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self._l2_cache: Dict[str, CacheEntry] = {}
        
        # Cache configuration
        self._l1_max_size = 100
        self._l2_max_size = 1000
        self._default_ttl = 3600.0  # 1 hour
        
        # Cache statistics
        self._statistics = {
            'hits': 0,
            'misses': 0,
            'evictions': 0,
            'invalidations': 0,
            'warming_count': 0
        }
        
        logger.info(f"CacheManager '{manager_id}' initialized")
    
    def get_manager_id(self) -> str:
        """Get manager ID"""
        return self._manager_id
    
    def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache (multi-level lookup)
        
        Args:
            key: Cache key
        
        Returns:
            Cached value or None
        """
        # Check L1 cache
        entry = self._l1_cache.get(key)
        
        if entry:
            # Check if expired
            if time.time() - entry.created_at < entry.ttl:
                # Update access
                entry.last_accessed = time.time()
                entry.access_count += 1
                # Move to end (LRU)
                self._l1_cache.move_to_end(key)
                self._statistics['hits'] += 1
                return entry.value
            else:
                # Expired
                del self._l1_cache[key]
                self._statistics['invalidations'] += 1
        
        # Check L2 cache
        entry = self._l2_cache.get(key)
        
        if entry:
            # Check if expired
            if time.time() - entry.created_at < entry.ttl:
                # Promote to L1
                self._promote_to_l1(key, entry)
                self._statistics['hits'] += 1
                return entry.value
            else:
                # Expired
                del self._l2_cache[key]
                self._statistics['invalidations'] += 1
        
        # Cache miss
        self._statistics['misses'] += 1
        return None
    
    def set(self, key: str, value: Any, ttl: Optional[float] = None) -> None:
        """
        Set value in cache
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds
        """
        ttl = ttl or self._default_ttl
        
        entry = CacheEntry(
            key=key,
            value=value,
            created_at=time.time(),
            last_accessed=time.time(),
            access_count=0,
            ttl=ttl
        )
        
        # Add to L1
        self._add_to_l1(key, entry)
        
        # Also add to L2 for persistence
        self._l2_cache[key] = entry
        
        logger.debug(f"Cached key '{key}' with TTL {ttl}s")
    
    def delete(self, key: str) -> bool:
        """
        Delete key from all cache levels
        
        Args:
            key: Cache key
        
        Returns:
            True if key was deleted
        """
        deleted = False
        
        if key in self._l1_cache:
            del self._l1_cache[key]
            deleted = True
        
        if key in self._l2_cache:
            del self._l2_cache[key]
            deleted = True
        
        if deleted:
            self._statistics['invalidations'] += 1
            logger.debug(f"Deleted cache key '{key}'")
        
        return deleted
    
    def invalidate_pattern(self, pattern: str) -> int:
        """
        Invalidate keys matching pattern
        
        Args:
            pattern: Pattern to match (simple prefix match)
        
        Returns:
            Number of keys invalidated
        """
        count = 0
        
        # L1 cache
        keys_to_delete = [k for k in self._l1_cache.keys() if k.startswith(pattern)]
        for key in keys_to_delete:
            del self._l1_cache[key]
            count += 1
        
        # L2 cache
        keys_to_delete = [k for k in self._l2_cache.keys() if k.startswith(pattern)]
        for key in keys_to_delete:
            del self._l2_cache[key]
            count += 1
        
        if count > 0:
            self._statistics['invalidations'] += count
            logger.info(f"Invalidated {count} keys matching pattern '{pattern}'")
        
        return count
    
    def _add_to_l1(self, key: str, entry: CacheEntry) -> None:
        """
        Add entry to L1 cache with LRU eviction
        
        Args:
            key: Cache key
            entry: Cache entry
        """
        # Check if at capacity
        if len(self._l1_cache) >= self._l1_max_size:
            # Evict oldest
            oldest_key = next(iter(self._l1_cache))
            del self._l1_cache[oldest_key]
            self._statistics['evictions'] += 1
        
        self._l1_cache[key] = entry
        self._l1_cache.move_to_end(key)
    
    def _promote_to_l1(self, key: str, entry: CacheEntry) -> None:
        """
        Promote entry from L2 to L1
        
        Args:
            key: Cache key
            entry: Cache entry
        """
        entry.last_accessed = time.time()
        entry.access_count += 1
        self._add_to_l1(key, entry)
    
    def warm_cache(self, keys: List[str], values: List[Any]) -> int:
        """
        Warm cache with pre-loaded values
        
        Args:
            keys: List of cache keys
            values: List of values corresponding to keys
        
        Returns:
            Number of keys warmed
        """
        count = 0
        
        for key, value in zip(keys, values):
            if key not in self._l1_cache and key not in self._l2_cache:
                self.set(key, value)
                count += 1
        
        self._statistics['warming_count'] += count
        logger.info(f"Warmed {count} cache entries")
        
        return count
    
    def clear(self, level: Optional[str] = None) -> None:
        """
        Clear cache
        
        Args:
            level: Cache level to clear ('l1', 'l2', or None for all)
        """
        if level == 'l1' or level is None:
            self._l1_cache.clear()
        
        if level == 'l2' or level is None:
            self._l2_cache.clear()
        
        logger.info(f"Cleared cache (level: {level or 'all'})")
    
    def get_analytics(self) -> Dict[str, Any]:
        """Get cache analytics"""
        total = self._statistics['hits'] + self._statistics['misses']
        hit_rate = self._statistics['hits'] / total if total > 0 else 0.0
        
        return {
            'hit_rate': hit_rate,
            'hits': self._statistics['hits'],
            'misses': self._statistics['misses'],
            'evictions': self._statistics['evictions'],
            'invalidations': self._statistics['invalidations'],
            'warming_count': self._statistics['warming_count'],
            'l1_size': len(self._l1_cache),
            'l2_size': len(self._l2_cache),
            'l1_max_size': self._l1_max_size,
            'l2_max_size': self._l2_max_size
        }
    
    def set_l1_max_size(self, size: int) -> None:
        """
        Set L1 cache max size
        
        Args:
            size: Maximum size
        """
        self._l1_max_size = size
        logger.debug(f"Set L1 max size to {size}")
    
    def set_l2_max_size(self, size: int) -> None:
        """
        Set L2 cache max size
        
        Args:
            size: Maximum size
        """
        self._l2_max_size = size
        logger.debug(f"Set L2 max size to {size}")
    
    def set_default_ttl(self, ttl: float) -> None:
        """
        Set default TTL
        
        Args:
            ttl: Time to live in seconds
        """
        self._default_ttl = ttl
        logger.debug(f"Set default TTL to {ttl}s")
