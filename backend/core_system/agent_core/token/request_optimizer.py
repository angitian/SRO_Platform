"""
Request Optimizer for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Request Optimizer
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.7.2: สร้าง Request Optimization
"""

import time
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class OptimizationResult:
    """Optimization result"""
    original_tokens: int
    optimized_tokens: int
    token_savings: int
    optimization_ratio: float
    methods_used: List[str]


class RequestOptimizer:
    """
    Request Optimizer for optimizing API requests
    
    Implements:
    - Batch processing
    - Intelligent caching
    - Request compression
    - Selective processing
    """
    
    def __init__(self, optimizer_id: str):
        self._optimizer_id = optimizer_id
        
        # Cache for intelligent caching
        self._request_cache: Dict[str, Any] = {}
        self._cache_ttl = 300.0  # 5 minutes
        
        # Optimization statistics
        self._statistics = {
            'total_requests': 0,
            'optimized_requests': 0,
            'cached_requests': 0,
            'total_tokens_saved': 0,
            'by_method': {}
        }
        
        logger.info(f"RequestOptimizer '{optimizer_id}' initialized")
    
    def get_optimizer_id(self) -> str:
        """Get optimizer ID"""
        return self._optimizer_id
    
    def optimize_request(
        self,
        request: Dict[str, Any],
        enable_caching: bool = True,
        enable_compression: bool = True
    ) -> OptimizationResult:
        """
        Optimize a single request
        
        Args:
            request: Request to optimize
            enable_caching: Enable intelligent caching
            enable_compression: Enable request compression
        
        Returns:
            Optimization result
        """
        self._statistics['total_requests'] += 1
        
        original_tokens = self._estimate_tokens(request)
        methods_used = []
        
        # Check cache
        if enable_caching:
            cache_key = self._generate_cache_key(request)
            cached_result = self._get_from_cache(cache_key)
            if cached_result:
                self._statistics['cached_requests'] += 1
                return OptimizationResult(
                    original_tokens=original_tokens,
                    optimized_tokens=0,
                    token_savings=original_tokens,
                    optimization_ratio=0.0,
                    methods_used=['cache']
                )
        
        # Apply optimizations
        optimized = request.copy()
        
        # Selective processing
        optimized = self._apply_selective_processing(optimized)
        methods_used.append('selective_processing')
        
        # Request compression
        if enable_compression:
            optimized = self._apply_compression(optimized)
            methods_used.append('compression')
        
        optimized_tokens = self._estimate_tokens(optimized)
        token_savings = original_tokens - optimized_tokens
        optimization_ratio = optimized_tokens / original_tokens if original_tokens > 0 else 1.0
        
        # Update statistics
        self._statistics['optimized_requests'] += 1
        self._statistics['total_tokens_saved'] += token_savings
        
        for method in methods_used:
            self._statistics['by_method'][method] = self._statistics['by_method'].get(method, 0) + 1
        
        # Cache result
        if enable_caching:
            self._add_to_cache(cache_key, optimized)
        
        logger.debug(f"Optimized request: saved {token_savings} tokens ({optimization_ratio:.2f} ratio)")
        
        return OptimizationResult(
            original_tokens=original_tokens,
            optimized_tokens=optimized_tokens,
            token_savings=token_savings,
            optimization_ratio=optimization_ratio,
            methods_used=methods_used
        )
    
    def batch_process(
        self,
        requests: List[Dict[str, Any]],
        enable_caching: bool = True,
        enable_compression: bool = True
    ) -> List[OptimizationResult]:
        """
        Process multiple requests in batch
        
        Args:
            requests: List of requests to process
            enable_caching: Enable intelligent caching
            enable_compression: Enable request compression
        
        Returns:
            List of optimization results
        """
        results = []
        
        for request in requests:
            result = self.optimize_request(request, enable_caching, enable_compression)
            results.append(result)
        
        return results
    
    def _estimate_tokens(self, data: Any) -> int:
        """
        Estimate token count for data
        
        Args:
            data: Data to estimate
        
        Returns:
            Estimated token count
        """
        if isinstance(data, str):
            return int(len(data) * 0.25)  # 4 chars per token
        elif isinstance(data, dict):
            total = 0
            for key, value in data.items():
                total += self._estimate_tokens(key)
                total += self._estimate_tokens(value)
            return total
        elif isinstance(data, list):
            total = 0
            for item in data:
                total += self._estimate_tokens(item)
            return total
        else:
            return int(str(data).__len__() * 0.25)
    
    def _generate_cache_key(self, request: Dict[str, Any]) -> str:
        """
        Generate cache key for request
        
        Args:
            request: Request to generate key for
        
        Returns:
            Cache key
        """
        # Simple hash-based key
        import hashlib
        import json
        request_str = json.dumps(request, sort_keys=True)
        return hashlib.md5(request_str.encode()).hexdigest()
    
    def _get_from_cache(self, cache_key: str) -> Optional[Any]:
        """
        Get data from cache
        
        Args:
            cache_key: Cache key
        
        Returns:
            Cached data or None
        """
        cache_entry = self._request_cache.get(cache_key)
        
        if cache_entry:
            if time.time() - cache_entry['timestamp'] < self._cache_ttl:
                return cache_entry['data']
            else:
                # Expired
                del self._request_cache[cache_key]
        
        return None
    
    def _add_to_cache(self, cache_key: str, data: Any) -> None:
        """
        Add data to cache
        
        Args:
            cache_key: Cache key
            data: Data to cache
        """
        self._request_cache[cache_key] = {
            'data': data,
            'timestamp': time.time()
        }
        
        # Limit cache size
        if len(self._request_cache) > 1000:
            oldest_key = min(
                self._request_cache.keys(),
                key=lambda k: self._request_cache[k]['timestamp']
            )
            del self._request_cache[oldest_key]
    
    def _apply_selective_processing(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """
        Apply selective processing to request
        
        Args:
            request: Request to process
        
        Returns:
            Processed request
        """
        # Remove null values
        processed = {k: v for k, v in request.items() if v is not None}
        
        # Truncate long strings
        for key, value in processed.items():
            if isinstance(value, str) and len(value) > 1000:
                processed[key] = value[:1000] + "..."
        
        return processed
    
    def _apply_compression(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """
        Apply compression to request
        
        Args:
            request: Request to compress
        
        Returns:
            Compressed request
        """
        # Remove redundant whitespace
        for key, value in request.items():
            if isinstance(value, str):
                compressed = ' '.join(value.split())
                request[key] = compressed
        
        return request
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get optimization statistics"""
        total = self._statistics['total_requests']
        
        if total == 0:
            return {
                'total_requests': 0,
                'optimization_rate': 0.0,
                'cache_hit_rate': 0.0,
                'total_tokens_saved': 0
            }
        
        return {
            'total_requests': total,
            'optimized_requests': self._statistics['optimized_requests'],
            'cached_requests': self._statistics['cached_requests'],
            'optimization_rate': self._statistics['optimized_requests'] / total,
            'cache_hit_rate': self._statistics['cached_requests'] / total,
            'total_tokens_saved': self._statistics['total_tokens_saved'],
            'by_method': self._statistics['by_method'].copy()
        }
    
    def clear_cache(self) -> None:
        """Clear request cache"""
        self._request_cache.clear()
        logger.info("Cleared request cache")
