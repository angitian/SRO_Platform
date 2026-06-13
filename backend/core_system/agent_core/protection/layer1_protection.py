"""
Layer 1 Protection for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Layer 1 Protection
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.6.1: สร้าง Multi-Layer Protection
"""

import time
from typing import Dict, Any, Optional
from dataclasses import dataclass
from collections import deque
import logging

logger = logging.getLogger(__name__)


@dataclass
class SlidingWindowConfig:
    """Sliding window configuration"""
    window_size: float  # seconds
    max_requests: int
    cleanup_interval: float = 60.0  # seconds


@dataclass
class PriorityConfig:
    """Priority throttling configuration"""
    priority_levels: Dict[str, float]  # priority -> rate multiplier
    default_priority: str = "medium"


@dataclass
class QueueLimitConfig:
    """Queue limit configuration"""
    max_queue_size: int
    rejection_threshold: float = 0.9  # percentage


class Layer1Protection:
    """
    Layer 1 Protection - First line of defense against 429 errors
    
    Implements:
    - Sliding window algorithm
    - Priority throttling
    - Queue size limits
    - Real-time monitoring
    """
    
    def __init__(self, protection_id: str):
        self._protection_id = protection_id
        
        # Sliding window
        self._window_config = SlidingWindowConfig(
            window_size=60.0,
            max_requests=100
        )
        self._request_window: deque = deque()
        
        # Priority throttling
        self._priority_config = PriorityConfig(
            priority_levels={
                'critical': 2.0,
                'high': 1.5,
                'medium': 1.0,
                'low': 0.5
            },
            default_priority='medium'
        )
        
        # Queue limits
        self._queue_limit_config = QueueLimitConfig(
            max_queue_size=1000,
            rejection_threshold=0.9
        )
        self._current_queue_size = 0
        
        # Monitoring data
        self._monitoring_data = {
            'total_requests': 0,
            'allowed_requests': 0,
            'throttled_requests': 0,
            'rejected_requests': 0,
            'by_priority': {p: 0 for p in self._priority_config.priority_levels}
        }
        
        # Last cleanup time
        self._last_cleanup = time.time()
        
        logger.info(f"Layer1Protection '{protection_id}' initialized")
    
    def get_protection_id(self) -> str:
        """Get protection ID"""
        return self._protection_id
    
    def check_request_allowed(self, priority: Optional[str] = None) -> Dict[str, Any]:
        """
        Check if a request is allowed based on sliding window and priority
        
        Args:
            priority: Request priority
        
        Returns:
            Dictionary with allowed status and metadata
        """
        # Cleanup old requests
        self._cleanup_window()
        
        # Determine priority
        priority = priority or self._priority_config.default_priority
        
        # Get priority multiplier
        multiplier = self._priority_config.priority_levels.get(priority, 1.0)
        effective_limit = int(self._window_config.max_requests * multiplier)
        
        # Check sliding window
        current_count = len(self._request_window)
        
        # Update monitoring
        self._monitoring_data['total_requests'] += 1
        self._monitoring_data['by_priority'][priority] = self._monitoring_data['by_priority'].get(priority, 0) + 1
        
        # Check queue limits
        queue_ratio = self._current_queue_size / self._queue_limit_config.max_queue_size
        
        if queue_ratio >= self._queue_limit_config.rejection_threshold:
            self._monitoring_data['rejected_requests'] += 1
            return {
                'allowed': False,
                'reason': 'queue_full',
                'queue_size': self._current_queue_size,
                'max_queue_size': self._queue_limit_config.max_queue_size,
                'priority': priority
            }
        
        # Check sliding window limit
        if current_count >= effective_limit:
            self._monitoring_data['throttled_requests'] += 1
            return {
                'allowed': False,
                'reason': 'rate_limit',
                'current_count': current_count,
                'effective_limit': effective_limit,
                'window_size': self._window_config.window_size,
                'priority': priority
            }
        
        # Request allowed
        self._monitoring_data['allowed_requests'] += 1
        self._record_request()
        
        return {
            'allowed': True,
            'current_count': current_count + 1,
            'effective_limit': effective_limit,
            'window_size': self._window_config.window_size,
            'priority': priority
        }
    
    def _record_request(self) -> None:
        """Record a request in the sliding window"""
        self._request_window.append(time.time())
    
    def _cleanup_window(self) -> None:
        """Remove old requests from the sliding window"""
        current_time = time.time()
        cutoff_time = current_time - self._window_config.window_size
        
        # Remove old requests
        while self._request_window and self._request_window[0] < cutoff_time:
            self._request_window.popleft()
        
        # Periodic cleanup
        if current_time - self._last_cleanup >= self._window_config.cleanup_interval:
            self._last_cleanup = current_time
            logger.debug(f"Cleaned up sliding window, remaining: {len(self._request_window)}")
    
    def set_queue_size(self, size: int) -> None:
        """
        Set current queue size
        
        Args:
            size: Current queue size
        """
        self._current_queue_size = size
    
    def set_window_config(self, config: SlidingWindowConfig) -> None:
        """
        Set sliding window configuration
        
        Args:
            config: Window configuration
        """
        self._window_config = config
        logger.debug(f"Updated window config: size={config.window_size}s, max={config.max_requests}")
    
    def set_priority_config(self, config: PriorityConfig) -> None:
        """
        Set priority throttling configuration
        
        Args:
            config: Priority configuration
        """
        self._priority_config = config
        logger.debug(f"Updated priority config: {config.priority_levels}")
    
    def set_queue_limit_config(self, config: QueueLimitConfig) -> None:
        """
        Set queue limit configuration
        
        Args:
            config: Queue limit configuration
        """
        self._queue_limit_config = config
        logger.debug(f"Updated queue limit config: max={config.max_queue_size}, threshold={config.rejection_threshold}")
    
    def get_window_status(self) -> Dict[str, Any]:
        """Get sliding window status"""
        current_time = time.time()
        cutoff_time = current_time - self._window_config.window_size
        
        # Count requests in window
        in_window = sum(1 for t in self._request_window if t >= cutoff_time)
        
        return {
            'window_size': self._window_config.window_size,
            'max_requests': self._window_config.max_requests,
            'current_requests': in_window,
            'utilization': in_window / self._window_config.max_requests if self._window_config.max_requests > 0 else 0.0
        }
    
    def get_monitoring_data(self) -> Dict[str, Any]:
        """Get monitoring data"""
        total = self._monitoring_data['total_requests']
        
        if total == 0:
            return {
                'total_requests': 0,
                'allowed_rate': 0.0,
                'throttled_rate': 0.0,
                'rejected_rate': 0.0,
                'by_priority': self._monitoring_data['by_priority'].copy()
            }
        
        return {
            'total_requests': total,
            'allowed_requests': self._monitoring_data['allowed_requests'],
            'throttled_requests': self._monitoring_data['throttled_requests'],
            'rejected_requests': self._monitoring_data['rejected_requests'],
            'allowed_rate': self._monitoring_data['allowed_requests'] / total,
            'throttled_rate': self._monitoring_data['throttled_requests'] / total,
            'rejected_rate': self._monitoring_data['rejected_requests'] / total,
            'by_priority': self._monitoring_data['by_priority'].copy()
        }
    
    def reset_monitoring(self) -> None:
        """Reset monitoring data"""
        self._monitoring_data = {
            'total_requests': 0,
            'allowed_requests': 0,
            'throttled_requests': 0,
            'rejected_requests': 0,
            'by_priority': {p: 0 for p in self._priority_config.priority_levels}
        }
        logger.info("Reset monitoring data")
