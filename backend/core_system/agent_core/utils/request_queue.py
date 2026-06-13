"""
Global Request Queue for Phase 3 - Intelligent Request Queue System

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Request Queue System, TPM Management, Circuit Breaker
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.1.1: สร้าง Global Request Queue
"""

import asyncio
import time
import threading
from typing import Dict, List, Optional, Any, Callable
from enum import Enum
from dataclasses import dataclass, field
from collections import deque
import logging

logger = logging.getLogger(__name__)


class RequestPriority(str, Enum):
    """Request priority levels"""
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class CircuitState(str, Enum):
    """Circuit breaker states"""
    CLOSED = "CLOSED"  # Normal operation
    OPEN = "OPEN"  # Circuit is open, blocking requests
    HALF_OPEN = "HALF_OPEN"  # Testing if service is recovered


@dataclass
class Request:
    """Request data structure"""
    id: str
    priority: RequestPriority
    data: Dict[str, Any]
    callback: Optional[Callable] = None
    created_at: float = field(default_factory=time.time)
    deadline: Optional[float] = None
    retry_count: int = 0
    max_retries: int = 3


@dataclass
class QueueStats:
    """Queue statistics"""
    total_requests: int = 0
    processed_requests: int = 0
    failed_requests: int = 0
    current_queue_size: int = 0
    average_wait_time: float = 0.0
    average_processing_time: float = 0.0


class RequestQueue:
    """
    Global Request Queue Singleton
    
    Implements:
    - Sliding window TPM tracking (60-second windows)
    - Priority-based scheduling (HIGH/MEDIUM/LOW)
    - Circuit breaker pattern for 429 prevention
    - Thread-safe processing for concurrent operations
    - Global Singleton Pattern
    """
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if hasattr(self, '_initialized'):
            return
        
        self._initialized = True
        self._queue: deque[Request] = deque()
        self._processing_lock = threading.Lock()
        self._queue_lock = threading.Lock()
        
        # TPM tracking (sliding window - 60 seconds)
        self._tpm_window: deque[float] = deque()
        self._tpm_lock = threading.Lock()
        self._tpm_window_size = 60  # 60 seconds
        self._tpm_target = 3200000  # 80% of 4M tokens/minute
        
        # Circuit breaker
        self._circuit_state = CircuitState.CLOSED
        self._circuit_failures = 0
        self._circuit_failure_threshold = 5
        self._circuit_recovery_timeout = 60  # seconds
        self._circuit_last_failure_time = 0
        
        # Statistics
        self._stats = QueueStats()
        self._wait_times: List[float] = []
        self._processing_times: List[float] = []
        
        # Processing
        self._is_running = False
        self._processing_task: Optional[asyncio.Task] = None
        
        logger.info("RequestQueue initialized as singleton")
    
    async def start(self) -> None:
        """Start the request queue processing"""
        if self._is_running:
            return
        
        self._is_running = True
        self._processing_task = asyncio.create_task(self._process_queue())
        logger.info("RequestQueue started")
    
    async def stop(self) -> None:
        """Stop the request queue processing"""
        self._is_running = False
        if self._processing_task:
            self._processing_task.cancel()
            try:
                await self._processing_task
            except asyncio.CancelledError:
                pass
        logger.info("RequestQueue stopped")
    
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
        Submit a request to the queue
        
        Args:
            request_id: Unique request identifier
            priority: Request priority level
            data: Request data
            callback: Optional callback function
            deadline: Optional deadline timestamp
            max_retries: Maximum retry attempts
        
        Returns:
            True if request was queued, False if circuit is open
        """
        # Check circuit breaker
        if self._circuit_state == CircuitState.OPEN:
            if time.time() - self._circuit_last_failure_time > self._circuit_recovery_timeout:
                # Try to recover
                self._circuit_state = CircuitState.HALF_OPEN
                logger.info("Circuit breaker entering HALF_OPEN state")
            else:
                logger.warning(f"Circuit breaker is OPEN, rejecting request {request_id}")
                return False
        
        request = Request(
            id=request_id,
            priority=priority,
            data=data,
            callback=callback,
            deadline=deadline,
            max_retries=max_retries
        )
        
        with self._queue_lock:
            # Insert based on priority (HIGH first)
            if priority == RequestPriority.HIGH:
                self._queue.appendleft(request)
            elif priority == RequestPriority.MEDIUM:
                # Insert after HIGH priority requests
                insert_pos = 0
                for i, req in enumerate(self._queue):
                    if req.priority != RequestPriority.HIGH:
                        insert_pos = i
                        break
                self._queue.insert(insert_pos, request)
            else:  # LOW
                self._queue.append(request)
            
            self._stats.total_requests += 1
            self._stats.current_queue_size = len(self._queue)
        
        logger.debug(f"Request {request_id} queued with priority {priority}")
        return True
    
    async def _process_queue(self) -> None:
        """Process requests from the queue"""
        while self._is_running:
            try:
                request = None
                
                with self._queue_lock:
                    if self._queue:
                        request = self._queue.popleft()
                        self._stats.current_queue_size = len(self._queue)
                
                if request:
                    await self._process_request(request)
                else:
                    await asyncio.sleep(0.1)  # No requests, wait a bit
            
            except Exception as e:
                logger.error(f"Error processing queue: {e}")
                await asyncio.sleep(0.5)
    
    async def _process_request(self, request: Request) -> None:
        """Process a single request"""
        start_time = time.time()
        wait_time = start_time - request.created_at
        
        try:
            # Check if deadline exceeded
            if request.deadline and time.time() > request.deadline:
                logger.warning(f"Request {request.id} exceeded deadline")
                self._stats.failed_requests += 1
                return
            
            # Execute callback if provided
            if request.callback:
                result = await self._execute_callback(request.callback, request.data)
                
                # Track TPM usage
                tokens_used = result.get('tokens_used', 0) if isinstance(result, dict) else 0
                self._track_tpm(tokens_used)
                
                # Check for 429 errors
                if isinstance(result, dict) and result.get('status') == 429:
                    await self._handle_429_error(request)
                    return
            
            # Update statistics
            processing_time = time.time() - start_time
            self._stats.processed_requests += 1
            self._wait_times.append(wait_time)
            self._processing_times.append(processing_time)
            
            # Keep only last 100 measurements
            if len(self._wait_times) > 100:
                self._wait_times = self._wait_times[-100:]
            if len(self._processing_times) > 100:
                self._processing_times = self._processing_times[-100:]
            
            # Update averages
            self._stats.average_wait_time = sum(self._wait_times) / len(self._wait_times)
            self._stats.average_processing_time = sum(self._processing_times) / len(self._processing_times)
            
            logger.debug(f"Request {request.id} processed in {processing_time:.2f}s")
            
            # Reset circuit failures on success
            if self._circuit_state == CircuitState.HALF_OPEN:
                self._circuit_state = CircuitState.CLOSED
                self._circuit_failures = 0
                logger.info("Circuit breaker recovered, entering CLOSED state")
        
        except Exception as e:
            logger.error(f"Error processing request {request.id}: {e}")
            self._stats.failed_requests += 1
            self._handle_failure(request)
    
    async def _execute_callback(self, callback: Callable, data: Dict[str, Any]) -> Any:
        """Execute the callback function"""
        if asyncio.iscoroutinefunction(callback):
            return await callback(data)
        else:
            return callback(data)
    
    def _track_tpm(self, tokens_used: int) -> None:
        """Track TPM usage in sliding window"""
        with self._tpm_lock:
            current_time = time.time()
            
            # Remove old entries outside the window
            while self._tpm_window and current_time - self._tpm_window[0] > self._tpm_window_size:
                self._tpm_window.popleft()
            
            # Add current usage
            self._tpm_window.append(tokens_used)
            
            # Calculate current TPM
            current_tpm = sum(self._tpm_window)
            
            if current_tpm > self._tpm_target:
                logger.warning(f"TPM limit approaching: {current_tpm}/{self._tpm_target} tokens/minute")
    
    async def _handle_429_error(self, request: Request) -> None:
        """Handle 429 rate limit errors"""
        self._handle_failure(request)
        
        # Exponential backoff for retry
        backoff_time = min(2 ** request.retry_count, 30)
        logger.info(f"Request {request.id} hit 429, retrying in {backoff_time}s")
        
        await asyncio.sleep(backoff_time)
        
        if request.retry_count < request.max_retries:
            request.retry_count += 1
            self.submit_request(
                request.id,
                request.priority,
                request.data,
                request.callback,
                request.deadline,
                request.max_retries
            )
    
    def _handle_failure(self, request: Request) -> None:
        """Handle request failure"""
        self._circuit_failures += 1
        self._circuit_last_failure_time = time.time()
        
        if self._circuit_failures >= self._circuit_failure_threshold:
            self._circuit_state = CircuitState.OPEN
            logger.error(f"Circuit breaker opened after {self._circuit_failures} failures")
    
    def get_stats(self) -> QueueStats:
        """Get queue statistics"""
        return self._stats
    
    def get_tpm_status(self) -> Dict[str, Any]:
        """Get TPM status"""
        with self._tpm_lock:
            current_tpm = sum(self._tpm_window)
            return {
                "current_tpm": current_tpm,
                "tpm_target": self._tpm_target,
                "tpm_utilization": current_tpm / self._tpm_target if self._tpm_target > 0 else 0,
                "window_size": len(self._tpm_window)
            }
    
    def get_circuit_status(self) -> Dict[str, Any]:
        """Get circuit breaker status"""
        return {
            "state": self._circuit_state.value,
            "failures": self._circuit_failures,
            "last_failure_time": self._circuit_last_failure_time,
            "recovery_timeout": self._circuit_recovery_timeout
        }
    
    def reset_circuit(self) -> None:
        """Reset circuit breaker to CLOSED state"""
        self._circuit_state = CircuitState.CLOSED
        self._circuit_failures = 0
        self._circuit_last_failure_time = 0
        logger.info("Circuit breaker manually reset to CLOSED state")
