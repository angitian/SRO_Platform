"""
SRO Cache for SRO App V2
SRO result caching from PostgreSQL

Reference: KRU_Architecture_Summary.md - Database Schema, API Endpoints, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
from typing import Dict, List, Optional, Any

from .cache_manager import CacheManager, CacheStrategy, CacheInvalidationStrategy

logger = logging.getLogger(__name__)


class SROCache:
    """SRO result caching from PostgreSQL"""
    
    def __init__(self, cache_manager: Optional[CacheManager] = None):
        self.cache_manager = cache_manager or CacheManager(
            max_size=5000,
            default_ttl=1800,
            strategy=CacheStrategy.LRU,
            invalidation_strategy=CacheInvalidationStrategy.WRITE_INVALIDATE
        )
        logger.info("SROCache initialized")
    
    async def start(self) -> None:
        """Start SRO cache"""
        await self.cache_manager.start()
        logger.info("SROCache started")
    
    async def stop(self) -> None:
        """Stop SRO cache"""
        await self.cache_manager.stop()
        logger.info("SROCache stopped")
    
    async def cache_sro_result(
        self,
        sro_id: str,
        result: Dict[str, Any],
        ttl: Optional[int] = None
    ) -> bool:
        """Cache SRO extraction result"""
        try:
            key = f"sro:result:{sro_id}"
            tags = ["sro", "result"]
            return await self.cache_manager.set(key, result, ttl, tags)
        except Exception as e:
            logger.error(f"Error caching SRO result: {e}")
            return False
    
    async def get_sro_result(self, sro_id: str) -> Optional[Dict[str, Any]]:
        """Get cached SRO result"""
        try:
            key = f"sro:result:{sro_id}"
            return await self.cache_manager.get(key)
        except Exception as e:
            logger.error(f"Error getting SRO result from cache: {e}")
            return None
    
    async def cache_sro_list(
        self,
        project_id: str,
        sros: List[Dict[str, Any]],
        filters: Optional[Dict[str, Any]] = None,
        ttl: Optional[int] = None
    ) -> bool:
        """Cache SRO list for project"""
        try:
            filter_hash = self._hash_filters(filters or {})
            key = f"sro:list:{project_id}:{filter_hash}"
            tags = ["sro", "list", f"project:{project_id}"]
            return await self.cache_manager.set(key, sros, ttl, tags)
        except Exception as e:
            logger.error(f"Error caching SRO list: {e}")
            return False
    
    async def get_sro_list(
        self,
        project_id: str,
        filters: Optional[Dict[str, Any]] = None
    ) -> Optional[List[Dict[str, Any]]]:
        """Get cached SRO list"""
        try:
            filter_hash = self._hash_filters(filters or {})
            key = f"sro:list:{project_id}:{filter_hash}"
            return await self.cache_manager.get(key)
        except Exception as e:
            logger.error(f"Error getting SRO list from cache: {e}")
            return None
    
    async def cache_sro_analytics(
        self,
        project_id: str,
        analytics: Dict[str, Any],
        ttl: Optional[int] = None
    ) -> bool:
        """Cache SRO analytics"""
        try:
            key = f"sro:analytics:{project_id}"
            tags = ["sro", "analytics", f"project:{project_id}"]
            return await self.cache_manager.set(key, analytics, ttl, tags)
        except Exception as e:
            logger.error(f"Error caching SRO analytics: {e}")
            return False
    
    async def get_sro_analytics(self, project_id: str) -> Optional[Dict[str, Any]]:
        """Get cached SRO analytics"""
        try:
            key = f"sro:analytics:{project_id}"
            return await self.cache_manager.get(key)
        except Exception as e:
            logger.error(f"Error getting SRO analytics from cache: {e}")
            return None
    
    async def invalidate_project_cache(self, project_id: str) -> int:
        """Invalidate all SRO cache for project"""
        try:
            tags = [f"project:{project_id}"]
            return await self.cache_manager.invalidate_by_tags(tags)
        except Exception as e:
            logger.error(f"Error invalidating project cache: {e}")
            return 0
    
    async def invalidate_sro_cache(self, sro_id: str) -> bool:
        """Invalidate specific SRO cache"""
        try:
            key = f"sro:result:{sro_id}"
            return await self.cache_manager.delete(key)
        except Exception as e:
            logger.error(f"Error invalidating SRO cache: {e}")
            return False
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get SRO cache statistics"""
        return self.cache_manager.get_stats()
    
    def _hash_filters(self, filters: Dict[str, Any]) -> str:
        """Hash filter parameters for cache key"""
        import hashlib
        import json
        filter_str = json.dumps(filters, sort_keys=True, default=str)
        return hashlib.md5(filter_str.encode()).hexdigest()[:8]
