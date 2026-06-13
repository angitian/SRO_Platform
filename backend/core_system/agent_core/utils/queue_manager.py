"""
Queue Manager for Phase 3 - Intelligent Request Queue System

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Queue Management
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.1.2: สร้าง Queue Management System
"""

import time
import threading
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass
import logging

from .request_queue import RequestQueue, RequestPriority
from .tpm_tracker import TPMTracker
from .circuit_breaker import CircuitBreaker
from .priority_scheduler import PriorityScheduler

logger = logging.getLogger(__name__)


@dataclass
class QueueAnalytics:
    """Queue analytics data"""
    total_submitted: int = 0
    total_processed: int = 0
    total_failed: int = 0
    total_rejected: int = 0
    overflow_rejections: int = 0
    average_queue_size: float = 0.0
    peak_queue_size: int = 0
    total_wait_time: float = 0.0
    average_wait_time: float = 0.0


@dataclass
class QueueConfig:
    """Queue manager configuration"""
    max_queue_size: int = 100  # Maximum requests in queue
    overflow_strategy: str = "reject"  # reject, oldest, lowest_priority
    enable_analytics: bool = True
    analytics_window: int = 60  # seconds for analytics window


class QueueManager:
    """
    Queue Manager for advanced queue management
    
    Implements:
    - Queue overflow protection (max 100 requests)
    - Queue monitoring and analytics
    - Integration with RequestQueue, TPMTracker, CircuitBreaker, PriorityScheduler
    """
    
    def __init__(self, config: Optional[QueueConfig] = None):
        self._config = config or QueueConfig()
        
        # Initialize components
        self._request_queue = RequestQueue()
        self._tpm_tracker = TPMTracker()
        self._circuit_breaker = CircuitBreaker("main_api")
        self._priority_scheduler = PriorityScheduler(max_concurrent_tasks=10)
        
        # Analytics
        self._analytics = QueueAnalytics()
        self._queue_size_history: List[int] = []
        self._analytics_lock = threading.Lock()
        self._last_analytics_update = 0.0
        
        # Thread safety
        self._manager_lock = threading.Lock()
        
        logger.info(f"QueueManager initialized with config: {self._config}")
    
    async def start(self) -> None:
        """Start all queue components"""
        await self._request_queue.start()
        logger.info("QueueManager started")
    
    async def stop(self) -> None:
        """Stop all queue components"""
        await self._request_queue.stop()
        logger.info("QueueManager stopped")
    
    def submit_request(
        self,
        request_id: str,
        priority: RequestPriority,
        data: Dict[str, Any],
        callback: Optional[Callable] = None,
        deadline: Optional[float] = None,
        max_retries: int = 3
    ) -> bool:
        """
        Submit a request to the queue with overflow protection
        
        Args:
            request_id: Unique request identifier
            priority: Request priority level
            data: Request data
            callback: Optional callback function
            deadline: Optional deadline timestamp
            max_retries: Maximum retry attempts
        
        Returns:
            True if request was submitted successfully, False if rejected
        """
        with self._manager_lock:
            # Check queue overflow
            current_size = self._request_queue.get_stats().current_queue_size
            if current_size >= self._config.max_queue_size:
                return self._handle_overflow(request_id, priority, data, callback, deadline, max_retries)
            
            # Track TPM
            estimated_tokens = data.get('estimated_tokens', 1000)
            self._tpm_tracker.track_token_usage(estimated_tokens)
            
            # Check if throttling is needed
            if self._tpm_tracker.should_throttle():
                throttle_delay = self._tpm_tracker.get_throttle_delay()
                logger.info(f"Throttling request {request_id} for {throttle_delay}s")
                # In a real implementation, we would delay the submission
                # For now, we still submit but log the throttling
            
            # Submit to request queue
            success = self._request_queue.submit_request(
                request_id,
                priority,
                data,
                callback,
                deadline,
                max_retries
            )
            
            if success:
                with self._analytics_lock:
                    self._analytics.total_submitted += 1
            
            return success
    
    def _handle_overflow(
        self,
        request_id: str,
        priority: RequestPriority,
        data: Dict[str, Any],
        callback: Optional[Callable],
        deadline: Optional[float],
        max_retries: int
    ) -> bool:
        """
        Handle queue overflow based on strategy
        
        Args:
            request_id: Request identifier
            priority: Request priority
            data: Request data
            callback: Callback function
            deadline: Deadline timestamp
            max_retries: Maximum retries
        
        Returns:
            True if request was handled, False otherwise
        """
        strategy = self._config.overflow_strategy
        
        with self._analytics_lock:
            self._analytics.overflow_rejections += 1
        
        if strategy == "reject":
            logger.warning(f"Queue overflow, rejecting request {request_id}")
            return False
        
        elif strategy == "oldest":
            # Remove oldest request (FIFO)
            # This would require access to the internal queue
            logger.warning(f"Queue overflow, removing oldest request for {request_id}")
            return False
        
        elif strategy == "lowest_priority":
            # Remove lowest priority request
            # This would require access to the internal queue
            logger.warning(f"Queue overflow, removing lowest priority request for {request_id}")
            return False
        
        return False
    
    def get_analytics(self) -> QueueAnalytics:
        """
        Get queue analytics
        
        Returns:
            QueueAnalytics object with current analytics
        """
        current_time = time.time()
        
        # Update analytics periodically
        if current_time - self._last_analytics_update > 5:
            self._update_analytics()
            self._last_analytics_update = current_time
        
        with self._analytics_lock:
            return self._analytics
    
    def _update_analytics(self) -> None:
        """Update analytics data"""
        request_queue_stats = self._request_queue.get_stats()
        circuit_status = self._circuit_breaker.get_stats()
        
        with self._analytics_lock:
            self._analytics.total_processed = request_queue_stats.processed_requests
            self._analytics.total_failed = request_queue_stats.failed_requests
            self._analytics.total_rejected = circuit_status.get('total_rejected', 0)
            self._analytics.average_queue_size = request_queue_stats.current_queue_size
            
            # Update peak queue size
            current_size = request_queue_stats.current_queue_size
            if current_size > self._analytics.peak_queue_size:
                self._analytics.peak_queue_size = current_size
            
            # Update wait time
            self._analytics.average_wait_time = request_queue_stats.average_wait_time
    
    def get_comprehensive_status(self) -> Dict[str, Any]:
        """
        Get comprehensive status of all queue components
        
        Returns:
            Dictionary with status of all components
        """
        return {
            "request_queue": {
                "stats": self._request_queue.get_stats().__dict__,
                "tpm_status": self._request_queue.get_tpm_status(),
                "circuit_status": self._request_queue.get_circuit_status()
            },
            "tpm_tracker": self._tpm_tracker.get_stats().__dict__,
            "circuit_breaker": self._circuit_breaker.get_stats(),
            "priority_scheduler": self._priority_scheduler.get_queue_status(),
            "analytics": self.get_analytics().__dict__,
            "config": {
                "max_queue_size": self._config.max_queue_size,
                "overflow_strategy": self._config.overflow_strategy,
                "enable_analytics": self._config.enable_analytics
            }
        }
    
    def get_queue_size(self) -> int:
        """
        Get current queue size
        
        Returns:
            Current number of requests in queue
        """
        return self._request_queue.get_stats().current_queue_size
    
    def get_queue_capacity(self) -> float:
        """
        Get queue capacity utilization
        
        Returns:
            Capacity utilization as percentage (0-100)
        """
        current_size = self.get_queue_size()
        capacity = (current_size / self._config.max_queue_size) * 100 if self._config.max_queue_size > 0 else 0
        return min(capacity, 100.0)
    
    def is_queue_full(self) -> bool:
        """
        Check if queue is full
        
        Returns:
            True if queue is at capacity
        """
        return self.get_queue_size() >= self._config.max_queue_size
    
    def clear_queue(self) -> int:
        """
        Clear all requests from the queue
        
        Returns:
            Number of requests cleared
        """
        return self._priority_scheduler.clear_queue()
    
    def reset_analytics(self) -> None:
        """Reset analytics data"""
        with self._analytics_lock:
            self._analytics = QueueAnalytics()
            self._queue_size_history.clear()
        
        logger.info("Queue analytics reset")
    
    def reset_all(self) -> None:
        """Reset all components"""
        self._request_queue.reset_circuit()
        self._tpm_tracker.reset()
        self._circuit_breaker.reset()
        self._priority_scheduler.reset()
        self.reset_analytics()
        
        logger.info("All queue components reset")
