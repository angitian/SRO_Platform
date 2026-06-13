"""
Plugin Cache for SRO App V2
Plugin response caching with PostgreSQL sync

Reference: KRU_Architecture_Summary.md - Database Schema, API Endpoints, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
from typing import Dict, List, Optional, Any

from .cache_manager import CacheManager, CacheStrategy, CacheInvalidationStrategy

logger = logging.getLogger(__name__)


class PluginCache:
    """Plugin response caching with PostgreSQL sync"""
    
    def __init__(self, cache_manager: Optional[CacheManager] = None):
        self.cache_manager = cache_manager or CacheManager(
            max_size=3000,
            default_ttl=600,
            strategy=CacheStrategy.LFU,
            invalidation_strategy=CacheInvalidationStrategy.EVENT_BASED
        )
        logger.info("PluginCache initialized")
    
    async def start(self) -> None:
        """Start plugin cache"""
        await self.cache_manager.start()
        logger.info("PluginCache started")
    
    async def stop(self) -> None:
        """Stop plugin cache"""
        await self.cache_manager.stop()
        logger.info("PluginCache stopped")
    
    async def cache_plugin_response(
        self,
        plugin_name: str,
        operation: str,
        params: Dict[str, Any],
        response: Any,
        ttl: Optional[int] = None
    ) -> bool:
        """Cache plugin operation response"""
        try:
            params_hash = self._hash_params(params)
            key = f"plugin:{plugin_name}:{operation}:{params_hash}"
            tags = ["plugin", f"plugin:{plugin_name}", f"operation:{operation}"]
            return await self.cache_manager.set(key, response, ttl, tags)
        except Exception as e:
            logger.error(f"Error caching plugin response: {e}")
            return False
    
    async def get_plugin_response(
        self,
        plugin_name: str,
        operation: str,
        params: Dict[str, Any]
    ) -> Optional[Any]:
        """Get cached plugin response"""
        try:
            params_hash = self._hash_params(params)
            key = f"plugin:{plugin_name}:{operation}:{params_hash}"
            return await self.cache_manager.get(key)
        except Exception as e:
            logger.error(f"Error getting plugin response from cache: {e}")
            return None
    
    async def cache_plugin_status(
        self,
        plugin_name: str,
        status: Dict[str, Any],
        ttl: Optional[int] = None
    ) -> bool:
        """Cache plugin status"""
        try:
            key = f"plugin:status:{plugin_name}"
            tags = ["plugin", "status", f"plugin:{plugin_name}"]
            return await self.cache_manager.set(key, status, ttl or 60, tags)
        except Exception as e:
            logger.error(f"Error caching plugin status: {e}")
            return False
    
    async def get_plugin_status(self, plugin_name: str) -> Optional[Dict[str, Any]]:
        """Get cached plugin status"""
        try:
            key = f"plugin:status:{plugin_name}"
            return await self.cache_manager.get(key)
        except Exception as e:
            logger.error(f"Error getting plugin status from cache: {e}")
            return None
    
    async def cache_plugin_list(
        self,
        plugins: List[Dict[str, Any]],
        filters: Optional[Dict[str, Any]] = None,
        ttl: Optional[int] = None
    ) -> bool:
        """Cache plugin list"""
        try:
            filter_hash = self._hash_params(filters or {})
            key = f"plugin:list:{filter_hash}"
            tags = ["plugin", "list"]
            return await self.cache_manager.set(key, plugins, ttl, tags)
        except Exception as e:
            logger.error(f"Error caching plugin list: {e}")
            return False
    
    async def get_plugin_list(
        self,
        filters: Optional[Dict[str, Any]] = None
    ) -> Optional[List[Dict[str, Any]]]:
        """Get cached plugin list"""
        try:
            filter_hash = self._hash_params(filters or {})
            key = f"plugin:list:{filter_hash}"
            return await self.cache_manager.get(key)
        except Exception as e:
            logger.error(f"Error getting plugin list from cache: {e}")
            return None
    
    async def invalidate_plugin_cache(self, plugin_name: str) -> int:
        """Invalidate all cache for a plugin"""
        try:
            tags = [f"plugin:{plugin_name}"]
            return await self.cache_manager.invalidate_by_tags(tags)
        except Exception as e:
            logger.error(f"Error invalidating plugin cache: {e}")
            return 0
    
    async def invalidate_all_plugins(self) -> bool:
        """Invalidate all plugin cache"""
        try:
            tags = ["plugin"]
            await self.cache_manager.invalidate_by_tags(tags)
            return True
        except Exception as e:
            logger.error(f"Error invalidating all plugin cache: {e}")
            return False
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get plugin cache statistics"""
        return self.cache_manager.get_stats()
    
    def _hash_params(self, params: Dict[str, Any]) -> str:
        """Hash parameters for cache key"""
        import hashlib
        import json
        params_str = json.dumps(params, sort_keys=True, default=str)
        return hashlib.md5(params_str.encode()).hexdigest()[:8]
