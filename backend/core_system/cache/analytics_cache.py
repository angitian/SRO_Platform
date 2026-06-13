"""
Analytics Cache for SRO App V2
Analytics result caching from PostgreSQL

Reference: KRU_Architecture_Summary.md - Database Schema, API Endpoints, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
from typing import Dict, Optional, Any

from .cache_manager import CacheManager, CacheStrategy, CacheInvalidationStrategy

logger = logging.getLogger(__name__)


class AnalyticsCache:
    """Analytics result caching from PostgreSQL"""
    
    def __init__(self, cache_manager: Optional[CacheManager] = None):
        self.cache_manager = cache_manager or CacheManager(
            max_size=2000,
            default_ttl=3600,
            strategy=CacheStrategy.TTL,
            invalidation_strategy=CacheInvalidationStrategy.TTL_BASED
        )
        logger.info("AnalyticsCache initialized")
    
    async def start(self) -> None:
        """Start analytics cache"""
        await self.cache_manager.start()
        logger.info("AnalyticsCache started")
    
    async def stop(self) -> None:
        """Stop analytics cache"""
        await self.cache_manager.stop()
        logger.info("AnalyticsCache stopped")
    
    async def cache_analytics_result(
        self,
        project_id: str,
        analysis_type: str,
        result: Dict[str, Any],
        ttl: Optional[int] = None
    ) -> bool:
        """Cache analytics result"""
        try:
            key = f"analytics:result:{project_id}:{analysis_type}"
            tags = ["analytics", f"project:{project_id}", f"type:{analysis_type}"]
            return await self.cache_manager.set(key, result, ttl, tags)
        except Exception as e:
            logger.error(f"Error caching analytics result: {e}")
            return False
    
    async def get_analytics_result(
        self,
        project_id: str,
        analysis_type: str
    ) -> Optional[Dict[str, Any]]:
        """Get cached analytics result"""
        try:
            key = f"analytics:result:{project_id}:{analysis_type}"
            return await self.cache_manager.get(key)
        except Exception as e:
            logger.error(f"Error getting analytics result from cache: {e}")
            return None
    
    async def cache_report(
        self,
        report_id: str,
        report_data: Dict[str, Any],
        ttl: Optional[int] = None
    ) -> bool:
        """Cache generated report"""
        try:
            key = f"analytics:report:{report_id}"
            tags = ["analytics", "report"]
            return await self.cache_manager.set(key, report_data, ttl, tags)
        except Exception as e:
            logger.error(f"Error caching report: {e}")
            return False
    
    async def get_report(self, report_id: str) -> Optional[Dict[str, Any]]:
        """Get cached report"""
        try:
            key = f"analytics:report:{report_id}"
            return await self.cache_manager.get(key)
        except Exception as e:
            logger.error(f"Error getting report from cache: {e}")
            return None
    
    async def cache_performance_metrics(
        self,
        project_id: str,
        metrics: Dict[str, Any],
        ttl: Optional[int] = None
    ) -> bool:
        """Cache performance metrics"""
        try:
            key = f"analytics:metrics:{project_id}"
            tags = ["analytics", "metrics", f"project:{project_id}"]
            return await self.cache_manager.set(key, metrics, ttl or 300, tags)
        except Exception as e:
            logger.error(f"Error caching performance metrics: {e}")
            return False
    
    async def get_performance_metrics(
        self,
        project_id: str
    ) -> Optional[Dict[str, Any]]:
        """Get cached performance metrics"""
        try:
            key = f"analytics:metrics:{project_id}"
            return await self.cache_manager.get(key)
        except Exception as e:
            logger.error(f"Error getting performance metrics from cache: {e}")
            return None
    
    async def cache_student_analytics(
        self,
        student_id: str,
        analytics: Dict[str, Any],
        ttl: Optional[int] = None
    ) -> bool:
        """Cache student analytics"""
        try:
            key = f"analytics:student:{student_id}"
            tags = ["analytics", "student", f"student:{student_id}"]
            return await self.cache_manager.set(key, analytics, ttl or 1800, tags)
        except Exception as e:
            logger.error(f"Error caching student analytics: {e}")
            return False
    
    async def get_student_analytics(
        self,
        student_id: str
    ) -> Optional[Dict[str, Any]]:
        """Get cached student analytics"""
        try:
            key = f"analytics:student:{student_id}"
            return await self.cache_manager.get(key)
        except Exception as e:
            logger.error(f"Error getting student analytics from cache: {e}")
            return None
    
    async def cache_class_analytics(
        self,
        class_id: str,
        analytics: Dict[str, Any],
        ttl: Optional[int] = None
    ) -> bool:
        """Cache class analytics"""
        try:
            key = f"analytics:class:{class_id}"
            tags = ["analytics", "class", f"class:{class_id}"]
            return await self.cache_manager.set(key, analytics, ttl or 1800, tags)
        except Exception as e:
            logger.error(f"Error caching class analytics: {e}")
            return False
    
    async def get_class_analytics(
        self,
        class_id: str
    ) -> Optional[Dict[str, Any]]:
        """Get cached class analytics"""
        try:
            key = f"analytics:class:{class_id}"
            return await self.cache_manager.get(key)
        except Exception as e:
            logger.error(f"Error getting class analytics from cache: {e}")
            return None
    
    async def invalidate_project_analytics(self, project_id: str) -> int:
        """Invalidate all analytics for a project"""
        try:
            tags = [f"project:{project_id}"]
            return await self.cache_manager.invalidate_by_tags(tags)
        except Exception as e:
            logger.error(f"Error invalidating project analytics: {e}")
            return 0
    
    async def invalidate_student_analytics(self, student_id: str) -> bool:
        """Invalidate student analytics cache"""
        try:
            key = f"analytics:student:{student_id}"
            return await self.cache_manager.delete(key)
        except Exception as e:
            logger.error(f"Error invalidating student analytics: {e}")
            return False
    
    async def invalidate_all_analytics(self) -> bool:
        """Invalidate all analytics cache"""
        try:
            tags = ["analytics"]
            await self.cache_manager.invalidate_by_tags(tags)
            return True
        except Exception as e:
            logger.error(f"Error invalidating all analytics: {e}")
            return False
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get analytics cache statistics"""
        return self.cache_manager.get_stats()
