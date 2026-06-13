"""
Context Optimizer for Phase 3 - Enhanced Debate Engine

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Context Optimizer
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.3.3: สร้าง Context Management System
"""

from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)


class ContextOptimizer:
    """
    Context Optimizer
    
    Implements:
    - Intelligent context pruning
    - Semantic compression
    - Token optimization
    - Quality preservation
    """
    
    def __init__(self, optimizer_id: str, target_tokens: int = 4000):
        self._optimizer_id = optimizer_id
        self._target_tokens = target_tokens
        
        # Optimization statistics
        self._optimization_stats = {
            'total_optimizations': 0,
            'tokens_saved': 0,
            'quality_preserved': 0,
            'average_compression_ratio': 0.0
        }
        
        # Pruning strategies
        self._pruning_strategies = {
            'relevance': self._prune_by_relevance,
            'recency': self._prune_by_recency,
            'importance': self._prune_by_importance
        }
        
        logger.info(f"ContextOptimizer '{optimizer_id}' initialized with target_tokens={target_tokens}")
    
    def get_optimizer_id(self) -> str:
        """Get optimizer ID"""
        return self._optimizer_id
    
    def optimize_context(
        self,
        context_data: List[Dict[str, Any]],
        strategy: str = "relevance"
    ) -> Dict[str, Any]:
        """
        Optimize context data
        
        Args:
            context_data: List of context items
            strategy: Pruning strategy to use
        
        Returns:
            Optimization result
        """
        if not context_data:
            return {
                'success': False,
                'error': 'No context data to optimize'
            }
        
        # Estimate current tokens
        current_tokens = self._estimate_tokens(context_data)
        
        if current_tokens <= self._target_tokens:
            return {
                'success': True,
                'optimized': False,
                'reason': 'Context already within target token limit',
                'current_tokens': current_tokens,
                'target_tokens': self._target_tokens
            }
        
        # Apply pruning strategy
        pruning_func = self._pruning_strategies.get(strategy, self._prune_by_relevance)
        pruned_data = pruning_func(context_data)
        
        # Apply semantic compression
        compressed_data = self._semantic_compress(pruned_data)
        
        # Estimate new tokens
        optimized_tokens = self._estimate_tokens(compressed_data)
        
        # Calculate compression ratio
        compression_ratio = optimized_tokens / current_tokens if current_tokens > 0 else 1.0
        
        # Update stats
        self._optimization_stats['total_optimizations'] += 1
        self._optimization_stats['tokens_saved'] += (current_tokens - optimized_tokens)
        self._optimization_stats['average_compression_ratio'] = (
            (self._optimization_stats['average_compression_ratio'] * (self._optimization_stats['total_optimizations'] - 1) + compression_ratio) 
            / self._optimization_stats['total_optimizations']
        )
        
        logger.info(f"Optimized context: {current_tokens} -> {optimized_tokens} tokens (ratio={compression_ratio:.2f})")
        
        return {
            'success': True,
            'optimized': True,
            'original_tokens': current_tokens,
            'optimized_tokens': optimized_tokens,
            'compression_ratio': compression_ratio,
            'tokens_saved': current_tokens - optimized_tokens,
            'strategy': strategy,
            'optimized_data': compressed_data
        }
    
    def _prune_by_relevance(self, context_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Prune context by relevance score
        
        Args:
            context_data: Context data to prune
        
        Returns:
            Pruned context data
        """
        # Sort by relevance (higher first)
        sorted_data = sorted(
            context_data,
            key=lambda x: x.get('relevance', 0.5),
            reverse=True
        )
        
        # Keep only high-relevance items
        threshold = 0.3
        pruned = [item for item in sorted_data if item.get('relevance', 0.5) >= threshold]
        
        return pruned
    
    def _prune_by_recency(self, context_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Prune context by recency
        
        Args:
            context_data: Context data to prune
        
        Returns:
            Pruned context data
        """
        # Sort by timestamp (newest first)
        sorted_data = sorted(
            context_data,
            key=lambda x: x.get('timestamp', 0),
            reverse=True
        )
        
        # Keep most recent items (50%)
        keep_count = max(1, len(sorted_data) // 2)
        pruned = sorted_data[:keep_count]
        
        return pruned
    
    def _prune_by_importance(self, context_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Prune context by importance score
        
        Args:
            context_data: Context data to prune
        
        Returns:
            Pruned context data
        """
        # Sort by importance (higher first)
        sorted_data = sorted(
            context_data,
            key=lambda x: x.get('importance', 0.5),
            reverse=True
        )
        
        # Keep top 70%
        keep_count = max(1, int(len(sorted_data) * 0.7))
        pruned = sorted_data[:keep_count]
        
        return pruned
    
    def _semantic_compress(self, context_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Apply semantic compression to context
        
        Args:
            context_data: Context data to compress
        
        Returns:
            Compressed context data
        """
        compressed = []
        
        for item in context_data:
            compressed_item = item.copy()
            
            # Compress text fields
            if 'text' in compressed_item:
                compressed_item['text'] = self._compress_text(compressed_item['text'])
            
            # Remove redundant metadata
            if 'metadata' in compressed_item:
                compressed_item['metadata'] = self._compress_metadata(compressed_item['metadata'])
            
            compressed.append(compressed_item)
        
        return compressed
    
    def _compress_text(self, text: str) -> str:
        """
        Compress text while preserving meaning
        
        Args:
            text: Text to compress
        
        Returns:
            Compressed text
        """
        # Simple compression: remove extra whitespace
        words = text.split()
        
        # If text is too long, truncate intelligently
        if len(words) > 100:
            # Keep first and last parts
            first_part = ' '.join(words[:40])
            last_part = ' '.join(words[-40:])
            return f"{first_part} ... {last_part}"
        
        return ' '.join(words)
    
    def _compress_metadata(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """
        Compress metadata
        
        Args:
            metadata: Metadata to compress
        
        Returns:
            Compressed metadata
        """
        compressed = {}
        
        # Keep only essential fields
        essential_fields = ['type', 'source', 'timestamp']
        for field in essential_fields:
            if field in metadata:
                compressed[field] = metadata[field]
        
        return compressed
    
    def _estimate_tokens(self, context_data: List[Dict[str, Any]]) -> int:
        """
        Estimate token count for context data
        
        Args:
            context_data: Context data
        
        Returns:
            Estimated token count
        """
        total_chars = 0
        
        for item in context_data:
            # Count characters from all string fields
            for value in item.values():
                if isinstance(value, str):
                    total_chars += len(value)
                elif isinstance(value, dict):
                    total_chars += len(str(value))
        
        # Rough estimate: 4 characters per token
        return total_chars // 4
    
    def optimize_for_target(self, context_data: List[Dict[str, Any]], target_tokens: int) -> Dict[str, Any]:
        """
        Optimize context to fit within target token limit
        
        Args:
            context_data: Context data to optimize
            target_tokens: Target token limit
        
        Returns:
            Optimization result
        """
        original_target = self._target_tokens
        self._target_tokens = target_tokens
        
        result = self.optimize_context(context_data)
        
        self._target_tokens = original_target
        
        return result
    
    def preserve_quality(self, context_data: List[Dict[str, Any]], quality_threshold: float = 0.8) -> Dict[str, Any]:
        """
        Optimize while preserving quality above threshold
        
        Args:
            context_data: Context data to optimize
            quality_threshold: Minimum quality to preserve
        
        Returns:
            Optimization result with quality info
        """
        # Calculate initial quality
        initial_quality = self._calculate_quality(context_data)
        
        # Optimize
        result = self.optimize_context(context_data)
        
        # Calculate final quality
        if result['success'] and result['optimized']:
            final_quality = self._calculate_quality(result['optimized_data'])
            
            if final_quality >= quality_threshold:
                self._optimization_stats['quality_preserved'] += 1
                result['quality_preserved'] = True
            else:
                result['quality_preserved'] = False
                result['final_quality'] = final_quality
        else:
            result['quality_preserved'] = True
            result['final_quality'] = initial_quality
        
        result['initial_quality'] = initial_quality
        
        return result
    
    def _calculate_quality(self, context_data: List[Dict[str, Any]]) -> float:
        """
        Calculate quality score for context data
        
        Args:
            context_data: Context data
        
        Returns:
            Quality score (0-1)
        """
        if not context_data:
            return 0.0
        
        # Simple quality calculation based on:
        # - Number of items
        # - Average relevance
        # - Information density
        
        item_count = len(context_data)
        relevance_scores = [item.get('relevance', 0.5) for item in context_data]
        avg_relevance = sum(relevance_scores) / len(relevance_scores) if relevance_scores else 0.0
        
        # Information density: average text length
        text_lengths = []
        for item in context_data:
            if 'text' in item:
                text_lengths.append(len(item['text']))
        
        avg_text_length = sum(text_lengths) / len(text_lengths) if text_lengths else 0.0
        normalized_density = min(avg_text_length / 500, 1.0)  # Normalize to 0-1
        
        # Combine factors
        quality = (avg_relevance * 0.5) + (normalized_density * 0.3) + (min(item_count / 10, 1.0) * 0.2)
        
        return quality
    
    def get_optimization_stats(self) -> Dict[str, Any]:
        """Get optimization statistics"""
        return self._optimization_stats.copy()
    
    def reset_stats(self) -> None:
        """Reset optimization statistics"""
        self._optimization_stats = {
            'total_optimizations': 0,
            'tokens_saved': 0,
            'quality_preserved': 0,
            'average_compression_ratio': 0.0
        }
        logger.info(f"Reset optimization stats for optimizer '{self._optimizer_id}'")
