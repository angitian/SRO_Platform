"""
Context Buffer for Phase 3 - Enhanced Debate Engine

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Context Buffer
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.3.3: สร้าง Context Management System
"""

import time
from typing import Dict, Any, Optional, List, Tuple
from collections import deque
import logging

logger = logging.getLogger(__name__)


class ContextBuffer:
    """
    Context Buffer with sliding window management
    
    Implements:
    - Sliding window context management
    - Context compression
    - Relevance scoring
    - Context optimization
    """
    
    def __init__(self, buffer_id: str, max_size: int = 100, window_size: int = 20):
        self._buffer_id = buffer_id
        self._max_size = max_size
        self._window_size = window_size
        
        # Context storage
        self._buffer: deque = deque(maxlen=max_size)
        self._context_metadata: Dict[str, Dict[str, Any]] = {}
        
        # Relevance scoring
        self._relevance_scores: Dict[str, float] = {}
        
        # Compression stats
        self._compression_stats = {
            'original_size': 0,
            'compressed_size': 0,
            'compression_ratio': 0.0
        }
        
        logger.info(f"ContextBuffer '{buffer_id}' initialized with max_size={max_size}, window_size={window_size}")
    
    def get_buffer_id(self) -> str:
        """Get buffer ID"""
        return self._buffer_id
    
    def add_context(self, context_id: str, context_data: Dict[str, Any], relevance: float = 0.5) -> bool:
        """
        Add context to buffer
        
        Args:
            context_id: Context identifier
            context_data: Context data
            relevance: Initial relevance score (0-1)
        
        Returns:
            True if context was added
        """
        if len(self._buffer) >= self._max_size:
            # Remove oldest context
            oldest_id = self._buffer[0]
            self._buffer.popleft()
            del self._context_metadata[oldest_id]
            if oldest_id in self._relevance_scores:
                del self._relevance_scores[oldest_id]
        
        # Add to buffer
        self._buffer.append(context_id)
        
        # Store metadata
        self._context_metadata[context_id] = {
            'data': context_data,
            'added_at': time.time(),
            'size': self._estimate_size(context_data)
        }
        
        # Store relevance score
        self._relevance_scores[context_id] = relevance
        
        logger.debug(f"Added context '{context_id}' to buffer '{self._buffer_id}'")
        
        return True
    
    def get_context(self, context_id: str) -> Optional[Dict[str, Any]]:
        """
        Get context by ID
        
        Args:
            context_id: Context identifier
        
        Returns:
            Context data or None if not found
        """
        metadata = self._context_metadata.get(context_id)
        if metadata:
            return metadata['data']
        return None
    
    def get_sliding_window(self) -> List[Dict[str, Any]]:
        """
        Get sliding window of contexts
        
        Returns:
            List of context data in sliding window
        """
        window_ids = list(self._buffer)[-self._window_size:]
        contexts = []
        
        for context_id in window_ids:
            context = self.get_context(context_id)
            if context:
                contexts.append(context)
        
        return contexts
    
    def get_sliding_window_with_scores(self) -> List[Tuple[Dict[str, Any], float]]:
        """
        Get sliding window with relevance scores
        
        Returns:
            List of (context, score) tuples
        """
        window_ids = list(self._buffer)[-self._window_size:]
        contexts = []
        
        for context_id in window_ids:
            context = self.get_context(context_id)
            score = self._relevance_scores.get(context_id, 0.5)
            if context:
                contexts.append((context, score))
        
        return contexts
    
    def update_relevance(self, context_id: str, new_score: float) -> bool:
        """
        Update relevance score for context
        
        Args:
            context_id: Context identifier
            new_score: New relevance score (0-1)
        
        Returns:
            True if score was updated
        """
        if context_id in self._relevance_scores:
            self._relevance_scores[context_id] = max(0.0, min(1.0, new_score))
            logger.debug(f"Updated relevance for context '{context_id}' to {new_score}")
            return True
        return False
    
    def get_relevance_score(self, context_id: str) -> float:
        """
        Get relevance score for context
        
        Args:
            context_id: Context identifier
        
        Returns:
            Relevance score
        """
        return self._relevance_scores.get(context_id, 0.5)
    
    def compress_context(self) -> Dict[str, Any]:
        """
        Compress context buffer
        
        Returns:
            Compression result
        """
        if not self._buffer:
            return {
                'success': False,
                'error': 'Buffer is empty'
            }
        
        original_size = sum(
            self._context_metadata[cid]['size']
            for cid in self._buffer
        )
        
        # Simple compression: remove low relevance contexts
        threshold = 0.3
        to_remove = [
            cid for cid in self._buffer
            if self._relevance_scores.get(cid, 0.5) < threshold
        ]
        
        for cid in to_remove:
            if cid in self._buffer:
                self._buffer.remove(cid)
            if cid in self._context_metadata:
                del self._context_metadata[cid]
            if cid in self._relevance_scores:
                del self._relevance_scores[cid]
        
        compressed_size = sum(
            self._context_metadata[cid]['size']
            for cid in self._buffer
        )
        
        compression_ratio = compressed_size / original_size if original_size > 0 else 1.0
        
        self._compression_stats = {
            'original_size': original_size,
            'compressed_size': compressed_size,
            'compression_ratio': compression_ratio,
            'removed_count': len(to_remove)
        }
        
        logger.info(f"Compressed buffer '{self._buffer_id}': removed {len(to_remove)} contexts, ratio={compression_ratio:.2f}")
        
        return {
            'success': True,
            'original_size': original_size,
            'compressed_size': compressed_size,
            'compression_ratio': compression_ratio,
            'removed_count': len(to_remove)
        }
    
    def optimize_context(self, max_tokens: Optional[int] = None) -> Dict[str, Any]:
        """
        Optimize context for token usage
        
        Args:
            max_tokens: Maximum tokens to keep
        
        Returns:
            Optimization result
        """
        if not self._buffer:
            return {
                'success': False,
                'error': 'Buffer is empty'
            }
        
        # Sort by relevance
        sorted_contexts = sorted(
            self._buffer,
            key=lambda cid: self._relevance_scores.get(cid, 0.5),
            reverse=True
        )
        
        removed_count = 0
        
        if max_tokens:
            # Estimate tokens and remove if over limit
            current_tokens = 0
            kept_ids = []
            
            for cid in sorted_contexts:
                size = self._context_metadata[cid]['size']
                estimated_tokens = size // 4  # Rough estimate: 4 chars per token
                
                if current_tokens + estimated_tokens <= max_tokens:
                    kept_ids.append(cid)
                    current_tokens += estimated_tokens
                else:
                    removed_count += 1
            
            # Rebuild buffer with kept contexts
            self._buffer = deque(kept_ids, maxlen=self._max_size)
        
        logger.info(f"Optimized buffer '{self._buffer_id}': removed {removed_count} contexts")
        
        return {
            'success': True,
            'removed_count': removed_count,
            'remaining_count': len(self._buffer)
        }
    
    def _estimate_size(self, data: Dict[str, Any]) -> int:
        """
        Estimate size of context data in bytes
        
        Args:
            data: Context data
        
        Returns:
            Estimated size
        """
        # Simple estimation based on string length
        return len(str(data))
    
    def get_buffer_stats(self) -> Dict[str, Any]:
        """Get buffer statistics"""
        total_size = sum(
            self._context_metadata[cid]['size']
            for cid in self._buffer
        )
        
        avg_relevance = 0.0
        if self._relevance_scores:
            avg_relevance = sum(self._relevance_scores.values()) / len(self._relevance_scores)
        
        return {
            'buffer_id': self._buffer_id,
            'context_count': len(self._buffer),
            'max_size': self._max_size,
            'window_size': self._window_size,
            'total_size_bytes': total_size,
            'average_relevance': avg_relevance,
            'compression_stats': self._compression_stats
        }
    
    def clear_buffer(self) -> None:
        """Clear all contexts from buffer"""
        self._buffer.clear()
        self._context_metadata.clear()
        self._relevance_scores.clear()
        logger.info(f"Cleared buffer '{self._buffer_id}'")
    
    def remove_context(self, context_id: str) -> bool:
        """
        Remove context from buffer
        
        Args:
            context_id: Context identifier
        
        Returns:
            True if context was removed
        """
        if context_id in self._buffer:
            self._buffer.remove(context_id)
        if context_id in self._context_metadata:
            del self._context_metadata[context_id]
        if context_id in self._relevance_scores:
            del self._relevance_scores[context_id]
        
        logger.debug(f"Removed context '{context_id}' from buffer '{self._buffer_id}'")
        return True
