"""
Cache Manager for SRO App V2
Redis-based caching system with PostgreSQL integration

Reference: KRU_Architecture_Summary.md - Database Schema, API Endpoints, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
import asyncio
import json
import pickle
import hashlib
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, field
from enum import Enum
from collections import OrderedDict
from functools import wraps
import time

logger = logging.getLogger(__name__)


class CacheStrategy(Enum):
    """Cache strategies"""
    LRU = "lru"
    FIFO = "fifo"
    LFU = "lfu"
    TTL = "ttl"
    WRITE_THROUGH = "write_through"
    WRITE_BEHIND = "write_behind"
    CACHE_ASIDE = "cache_aside"


class CacheInvalidationStrategy(Enum):
    """Cache invalidation strategies"""
    TTL_BASED = "ttl_based"
    EVENT_BASED = "event_based"
    MANUAL = "manual"
    WRITE_INVALIDATE = "write_invalidate"
    READ_THROUGH = "read_through"


@dataclass
class CacheEntry:
    """Cache entry with metadata"""
    key: str
    value: Any
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: Optional[datetime] = None
    access_count: int = 0
    last_accessed: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    size_bytes: int = 0
    tags: List[str] = field(default_factory=list)
    source: str = "memory"


@dataclass
class CacheStats:
    """Cache statistics"""
    hits: int = 0
    misses: int = 0
    evictions: int = 0
    total_size_bytes: int = 0
    entry_count: int = 0
    hit_rate: float = 0.0
    avg_access_time_ms: float = 0.0
    total_requests: int = 0


class CacheManager:
    """Redis-based caching system with PostgreSQL integration"""
    
    def __init__(
        self,
        max_size: int = 10000,
        default_ttl: int = 3600,
        strategy: CacheStrategy = CacheStrategy.LRU,
        invalidation_strategy: CacheInvalidationStrategy = CacheInvalidationStrategy.TTL_BASED
    ):
        self.max_size = max_size
        self.default_ttl = default_ttl
        self.strategy = strategy
        self.invalidation_strategy = invalidation_strategy
        
        # In-memory cache (fallback when Redis unavailable)
        self._cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self._stats = CacheStats()
        
        # Configuration
        self.redis_enabled = False
        self.redis_client = None
        self.postgresql_sync_enabled = False
        
        # Callbacks
        self._invalidation_callbacks: List[Callable] = []
        self._eviction_callbacks: List[Callable] = []
        
        # Background tasks
        self._cleanup_task: Optional[asyncio.Task] = None
        self._sync_task: Optional[asyncio.Task] = None
        
        logger.info("CacheManager initialized")
    
    async def start(self) -> None:
        """Start cache manager"""
        try:
            # Initialize Redis connection if available
            try:
                import redis.asyncio as redis
                self.redis_client = redis.Redis(host='localhost', port=6379, decode_responses=True)
                await self.redis_client.ping()
                self.redis_enabled = True
                logger.info("Redis cache enabled")
            except Exception as e:
                logger.warning(f"Redis unavailable, using in-memory cache: {e}")
            
            # Start background tasks
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
            if self.postgresql_sync_enabled:
                self._sync_task = asyncio.create_task(self._sync_loop())
            
            logger.info("CacheManager started")
        
        except Exception as e:
            logger.error(f"Failed to start CacheManager: {e}")
            raise
    
    async def stop(self) -> None:
        """Stop cache manager"""
        try:
            if self._cleanup_task:
                self._cleanup_task.cancel()
                try:
                    await self._cleanup_task
                except asyncio.CancelledError:
                    pass
            
            if self._sync_task:
                self._sync_task.cancel()
                try:
                    await self._sync_task
                except asyncio.CancelledError:
                    pass
            
            if self.redis_client:
                await self.redis_client.close()
            
            logger.info("CacheManager stopped")
        
        except Exception as e:
            logger.error(f"Error stopping CacheManager: {e}")
    
    async def get(self, key: str, default: Any = None) -> Any:
        """Get value from cache"""
        start_time = time.time()
        
        try:
            # Check Redis first
            if self.redis_enabled:
                value = await self._get_from_redis(key)
                if value is not None:
                    self._stats.hits += 1
                    self._stats.total_requests += 1
                    self._update_hit_rate()
                    return value
            
            # Check in-memory cache
            if key in self._cache:
                entry = self._cache[key]
                
                # Check if expired
                if entry.expires_at and entry.expires_at < datetime.now(timezone.utc):
                    await self.delete(key)
                    self._stats.misses += 1
                    self._stats.total_requests += 1
                    self._update_hit_rate()
                    return default
                
                # Update access stats
                entry.access_count += 1
                entry.last_accessed = datetime.now(timezone.utc)
                
                # Move to end for LRU
                if self.strategy == CacheStrategy.LRU:
                    self._cache.move_to_end(key)
                
                self._stats.hits += 1
                self._stats.total_requests += 1
                self._update_hit_rate()
                
                return entry.value
            
            self._stats.misses += 1
            self._stats.total_requests += 1
            self._update_hit_rate()
            return default
        
        except Exception as e:
            logger.error(f"Error getting from cache: {e}")
            return default
        finally:
            access_time = (time.time() - start_time) * 1000
            self._update_avg_access_time(access_time)
    
    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
        tags: Optional[List[str]] = None
    ) -> bool:
        """Set value in cache"""
        try:
            # Calculate expiration
            expires_at = None
            if ttl or self.default_ttl:
                expires_at = datetime.now(timezone.utc) + timedelta(seconds=(ttl or self.default_ttl))
            
            # Calculate size
            size_bytes = len(pickle.dumps(value))
            
            # Create entry
            entry = CacheEntry(
                key=key,
                value=value,
                expires_at=expires_at,
                size_bytes=size_bytes,
                tags=tags or []
            )
            
            # Check if we need to evict
            await self._ensure_capacity(size_bytes)
            
            # Store in memory
            self._cache[key] = entry
            self._stats.total_size_bytes += size_bytes
            self._stats.entry_count = len(self._cache)
            
            # Store in Redis if enabled
            if self.redis_enabled:
                await self._set_in_redis(key, value, ttl)
            
            # Write-through to PostgreSQL if enabled
            if self.postgresql_sync_enabled and self.invalidation_strategy == CacheInvalidationStrategy.WRITE_THROUGH:
                await self._sync_to_postgresql(key, value)
            
            logger.debug(f"Cache set: {key}")
            return True
        
        except Exception as e:
            logger.error(f"Error setting cache: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete from cache"""
        try:
            if key in self._cache:
                entry = self._cache.pop(key)
                self._stats.total_size_bytes -= entry.size_bytes
                self._stats.entry_count = len(self._cache)
            
            if self.redis_enabled:
                await self.redis_client.delete(key)
            
            logger.debug(f"Cache deleted: {key}")
            return True
        
        except Exception as e:
            logger.error(f"Error deleting from cache: {e}")
            return False
    
    async def invalidate_by_tags(self, tags: List[str]) -> int:
        """Invalidate cache entries by tags"""
        try:
            invalidated = 0
            keys_to_remove = []
            
            for key, entry in self._cache.items():
                if any(tag in entry.tags for tag in tags):
                    keys_to_remove.append(key)
            
            for key in keys_to_remove:
                await self.delete(key)
                invalidated += 1
            
            logger.info(f"Invalidated {invalidated} cache entries by tags: {tags}")
            return invalidated
        
        except Exception as e:
            logger.error(f"Error invalidating by tags: {e}")
            return 0
    
    async def clear(self) -> bool:
        """Clear all cache"""
        try:
            self._cache.clear()
            self._stats.total_size_bytes = 0
            self._stats.entry_count = 0
            
            if self.redis_enabled:
                await self.redis_client.flushdb()
            
            logger.info("Cache cleared")
            return True
        
        except Exception as e:
            logger.error(f"Error clearing cache: {e}")
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        return {
            "hits": self._stats.hits,
            "misses": self._stats.misses,
            "evictions": self._stats.evictions,
            "total_size_bytes": self._stats.total_size_bytes,
            "entry_count": self._stats.entry_count,
            "hit_rate": self._stats.hit_rate,
            "avg_access_time_ms": self._stats.avg_access_time_ms,
            "total_requests": self._stats.total_requests,
            "max_size": self.max_size,
            "strategy": self.strategy.value,
            "redis_enabled": self.redis_enabled,
            "postgresql_sync_enabled": self.postgresql_sync_enabled
        }
    
    def cache_decorator(self, ttl: Optional[int] = None, tags: Optional[List[str]] = None):
        """Decorator for caching function results"""
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            async def wrapper(*args, **kwargs):
                # Generate cache key
                key = self._generate_cache_key(func.__name__, args, kwargs)
                
                # Try to get from cache
                cached_value = await self.get(key)
                if cached_value is not None:
                    return cached_value
                
                # Execute function
                result = await func(*args, **kwargs)
                
                # Store in cache
                await self.set(key, result, ttl, tags)
                
                return result
            
            return wrapper
        return decorator
    
    async def _get_from_redis(self, key: str) -> Optional[Any]:
        """Get value from Redis"""
        try:
            value = await self.redis_client.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.error(f"Redis get error: {e}")
            return None
    
    async def _set_in_redis(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in Redis"""
        try:
            serialized = json.dumps(value, default=str)
            await self.redis_client.setex(key, ttl or self.default_ttl, serialized)
            return True
        except Exception as e:
            logger.error(f"Redis set error: {e}")
            return False
    
    async def _sync_to_postgresql(self, key: str, value: Any) -> bool:
        """Sync cache to PostgreSQL"""
        try:
            # This would integrate with PostgreSQL
            logger.debug(f"Sync to PostgreSQL: {key}")
            return True
        except Exception as e:
            logger.error(f"PostgreSQL sync error: {e}")
            return False
    
    async def _ensure_capacity(self, new_size: int) -> None:
        """Ensure cache has capacity for new entry"""
        while (len(self._cache) >= self.max_size or 
               self._stats.total_size_bytes + new_size > self.max_size * 1024):
            await self._evict_entry()
    
    async def _evict_entry(self) -> None:
        """Evict entry based on strategy"""
        if not self._cache:
            return
        
        key_to_remove = None
        
        if self.strategy == CacheStrategy.LRU:
            # Remove least recently used
            key_to_remove = next(iter(self._cache))
        elif self.strategy == CacheStrategy.LFU:
            # Remove least frequently used
            min_access = min(entry.access_count for entry in self._cache.values())
            for key, entry in self._cache.items():
                if entry.access_count == min_access:
                    key_to_remove = key
                    break
        elif self.strategy == CacheStrategy.FIFO:
            # Remove first in
            key_to_remove = next(iter(self._cache))
        else:
            # Default to LRU
            key_to_remove = next(iter(self._cache))
        
        if key_to_remove:
            entry = self._cache.pop(key_to_remove)
            self._stats.total_size_bytes -= entry.size_bytes
            self._stats.evictions += 1
            
            # Notify eviction callbacks
            for callback in self._eviction_callbacks:
                try:
                    await callback(key_to_remove, entry)
                except Exception:
                    pass
    
    def _generate_cache_key(self, prefix: str, args: tuple, kwargs: dict) -> str:
        """Generate cache key from function arguments"""
        key_data = {
            "prefix": prefix,
            "args": args,
            "kwargs": kwargs
        }
        key_string = json.dumps(key_data, sort_keys=True, default=str)
        return hashlib.md5(key_string.encode()).hexdigest()
    
    def _update_hit_rate(self) -> None:
        """Update cache hit rate"""
        if self._stats.total_requests > 0:
            self._stats.hit_rate = self._stats.hits / self._stats.total_requests
    
    def _update_avg_access_time(self, access_time_ms: float) -> None:
        """Update average access time"""
        if self._stats.total_requests > 0:
            self._stats.avg_access_time_ms = (
                (self._stats.avg_access_time_ms * (self._stats.total_requests - 1) + access_time_ms)
                / self._stats.total_requests
            )
    
    async def _cleanup_loop(self) -> None:
        """Background cleanup loop"""
        while True:
            try:
                await asyncio.sleep(60)  # Run every minute
                
                # Remove expired entries
                now = datetime.now(timezone.utc)
                expired_keys = [
                    key for key, entry in self._cache.items()
                    if entry.expires_at and entry.expires_at < now
                ]
                
                for key in expired_keys:
                    await self.delete(key)
                
                if expired_keys:
                    logger.info(f"Cleaned up {len(expired_keys)} expired cache entries")
            
            except Exception as e:
                logger.error(f"Error in cleanup loop: {e}")
    
    async def _sync_loop(self) -> None:
        """Background PostgreSQL sync loop"""
        while True:
            try:
                await asyncio.sleep(300)  # Run every 5 minutes
                
                # Sync cache to PostgreSQL
                for key, entry in list(self._cache.items()):
                    if entry.source != "postgresql":
                        await self._sync_to_postgresql(key, entry.value)
            
            except Exception as e:
                logger.error(f"Error in sync loop: {e}")


class DistributedCacheManager(CacheManager):
    """Distributed cache manager with PostgreSQL scalability"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.distributed_nodes: List[str] = []
        self.consistent_hash = None
        
        logger.info("DistributedCacheManager initialized")
    
    async def add_node(self, node_id: str) -> bool:
        """Add distributed cache node"""
        try:
            self.distributed_nodes.append(node_id)
            logger.info(f"Added cache node: {node_id}")
            return True
        except Exception as e:
            logger.error(f"Error adding cache node: {e}")
            return False
    
    async def remove_node(self, node_id: str) -> bool:
        """Remove distributed cache node"""
        try:
            if node_id in self.distributed_nodes:
                self.distributed_nodes.remove(node_id)
                logger.info(f"Removed cache node: {node_id}")
                return True
            return False
        except Exception as e:
            logger.error(f"Error removing cache node: {e}")
            return False
    
    def get_node_for_key(self, key: str) -> Optional[str]:
        """Get cache node for key using consistent hashing"""
        if not self.distributed_nodes:
            return None
        
        # Simple hash-based distribution
        hash_value = int(hashlib.md5(key.encode()).hexdigest(), 16)
        node_index = hash_value % len(self.distributed_nodes)
        return self.distributed_nodes[node_index]
