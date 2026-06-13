"""
Base Agent for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Base Agent
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.2.1: สร้าง Enhanced Base Agent
"""

import time
import asyncio
import threading
from typing import Dict, Optional, Any, Callable
from enum import Enum
from dataclasses import dataclass
import logging

from ..utils.tpm_tracker import TPMTracker
from ..utils.request_queue import RequestQueue, RequestPriority
from ..utils.circuit_breaker import CircuitBreaker

logger = logging.getLogger(__name__)


class AgentState(str, Enum):
    """Agent lifecycle states"""
    INITIALIZING = "INITIALIZING"
    IDLE = "IDLE"
    PROCESSING = "PROCESSING"
    WAITING = "WAITING"
    ERROR = "ERROR"
    SHUTTING_DOWN = "SHUTTING_DOWN"
    TERMINATED = "TERMINATED"


@dataclass
class AgentMetrics:
    """Agent performance metrics"""
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    total_tokens_used: int = 0
    average_response_time: float = 0.0
    total_processing_time: float = 0.0
    error_rate: float = 0.0
    last_request_time: float = 0.0


@dataclass
class ResourceUsage:
    """Resource usage statistics"""
    cpu_percent: float = 0.0
    memory_percent: float = 0.0
    memory_mb: float = 0.0
    thread_count: int = 0


class BaseAgent:
    """
    Base Agent with TPM awareness
    
    Implements:
    - TPM awareness
    - Agent lifecycle management
    - Resource monitoring and optimization
    - Performance tracking
    - Error recovery mechanisms
    """
    
    def __init__(
        self,
        agent_id: str,
        agent_type: str,
        tpm_tracker: Optional[TPMTracker] = None,
        request_queue: Optional[RequestQueue] = None,
        circuit_breaker: Optional[CircuitBreaker] = None
    ):
        self._agent_id = agent_id
        self._agent_type = agent_type
        self._state = AgentState.INITIALIZING
        
        # TPM awareness
        self._tpm_tracker = tpm_tracker or TPMTracker()
        self._request_queue = request_queue or RequestQueue()
        self._circuit_breaker = circuit_breaker or CircuitBreaker(f"{agent_type}_agent")
        
        # Metrics
        self._metrics = AgentMetrics()
        self._resource_usage = ResourceUsage()
        
        # Lifecycle
        self._is_running = False
        self._created_at = time.time()
        self._last_heartbeat = time.time()
        
        # Thread safety
        self._lock = threading.Lock()
        
        # Error recovery
        self._error_count = 0
        self._max_errors = 10
        self._recovery_attempts = 0
        
        logger.info(f"BaseAgent '{agent_id}' of type '{agent_type}' initialized")
    
    async def initialize(self) -> None:
        """Initialize the agent"""
        with self._lock:
            self._state = AgentState.IDLE
        
        await self._request_queue.start()
        logger.info(f"Agent '{self._agent_id}' initialized")
    
    async def shutdown(self) -> None:
        """Shutdown the agent"""
        with self._lock:
            self._state = AgentState.SHUTTING_DOWN
            self._is_running = False
        
        await self._request_queue.stop()
        
        with self._lock:
            self._state = AgentState.TERMINATED
        
        logger.info(f"Agent '{self._agent_id}' shutdown")
    
    def get_state(self) -> AgentState:
        """Get current agent state"""
        with self._lock:
            return self._state
    
    def get_agent_id(self) -> str:
        """Get agent ID"""
        return self._agent_id
    
    def get_agent_type(self) -> str:
        """Get agent type"""
        return self._agent_type
    
    async def process_request(
        self,
        request_data: Dict[str, Any],
        callback: Optional[Callable] = None
    ) -> Optional[Any]:
        """
        Process a request with TPM awareness
        
        Args:
            request_data: Request data
            callback: Optional callback function
        
        Returns:
            Processing result
        """
        with self._lock:
            if self._state not in [AgentState.IDLE, AgentState.PROCESSING]:
                logger.warning(f"Agent '{self._agent_id}' is not ready to process (state: {self._state})")
                return None
            
            self._state = AgentState.PROCESSING
        
        start_time = time.time()
        
        try:
            # Check TPM before processing
            if self._tpm_tracker.should_throttle():
                throttle_delay = self._tpm_tracker.get_throttle_delay()
                logger.info(f"Agent '{self._agent_id}' throttling for {throttle_delay}s")
                await asyncio.sleep(throttle_delay)
            
            # Submit to request queue
            request_id = f"{self._agent_id}_{int(time.time() * 1000)}"
            
            def process_callback(data: Dict[str, Any]) -> Dict[str, Any]:
                """Internal processing callback"""
                result = self._execute_processing(data)
                return result
            
            # Submit with circuit breaker protection
            result = self._circuit_breaker.call(
                lambda: self._request_queue.submit_request(
                    request_id,
                    RequestPriority.MEDIUM,
                    request_data,
                    process_callback
                )
            )
            
            # Update metrics
            with self._lock:
                self._metrics.total_requests += 1
                self._metrics.last_request_time = time.time()
            
            # Execute the actual processing
            if callback:
                if asyncio.iscoroutinefunction(callback):
                    result = await callback(request_data)
                else:
                    result = callback(request_data)
            else:
                result = await self._execute_processing_async(request_data)
            
            # Track TPM usage
            tokens_used = result.get('tokens_used', 0) if isinstance(result, dict) else 1000
            self._tpm_tracker.track_token_usage(tokens_used)
            
            # Update success metrics
            with self._lock:
                self._metrics.successful_requests += 1
                self._metrics.total_tokens_used += tokens_used
                self._error_count = 0  # Reset error count on success
            
            processing_time = time.time() - start_time
            self._update_performance_metrics(processing_time)
            
            logger.debug(f"Agent '{self._agent_id}' processed request in {processing_time:.2f}s")
            
            return result
        
        except Exception as e:
            logger.error(f"Agent '{self._agent_id}' error processing request: {e}")
            self._handle_error(e)
            
            with self._lock:
                self._metrics.failed_requests += 1
            
            return None
        
        finally:
            with self._lock:
                if self._state == AgentState.PROCESSING:
                    self._state = AgentState.IDLE
    
    def _execute_processing(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute processing (synchronous)
        
        Args:
            data: Processing data
        
        Returns:
            Processing result
        """
        # Base implementation - override in subclasses
        return {
            "status": "success",
            "message": "Request processed",
            "tokens_used": 1000
        }
    
    async def _execute_processing_async(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute processing (asynchronous)
        
        Args:
            data: Processing data
        
        Returns:
            Processing result
        """
        # Base implementation - override in subclasses
        await asyncio.sleep(0.1)  # Simulate processing
        return {
            "status": "success",
            "message": "Request processed",
            "tokens_used": 1000
        }
    
    def _update_performance_metrics(self, processing_time: float) -> None:
        """
        Update performance metrics
        
        Args:
            processing_time: Time taken to process request
        """
        with self._lock:
            self._metrics.total_processing_time += processing_time
            
            if self._metrics.total_requests > 0:
                self._metrics.average_response_time = \
                    self._metrics.total_processing_time / self._metrics.total_requests
            
            # Calculate error rate
            total = self._metrics.total_requests
            failed = self._metrics.failed_requests
            self._metrics.error_rate = failed / total if total > 0 else 0
    
    def _handle_error(self, error: Exception) -> None:
        """
        Handle error with recovery mechanisms
        
        Args:
            error: Exception that occurred
        """
        with self._lock:
            self._error_count += 1
            self._recovery_attempts += 1
        
        logger.warning(f"Agent '{self._agent_id}' error count: {self._error_count}/{self._max_errors}")
        
        # Check if error threshold exceeded
        if self._error_count >= self._max_errors:
            logger.error(f"Agent '{self._agent_id}' error threshold exceeded, entering ERROR state")
            with self._lock:
                self._state = AgentState.ERROR
            self._attempt_recovery()
    
    def _attempt_recovery(self) -> None:
        """Attempt to recover from error state"""
        logger.info(f"Agent '{self._agent_id}' attempting recovery")
        
        # Reset error count
        with self._lock:
            self._error_count = 0
            self._state = AgentState.IDLE
        
        logger.info(f"Agent '{self._agent_id}' recovered successfully")
    
    def update_resource_usage(self) -> None:
        """Update resource usage statistics"""
        try:
            import psutil
            process = psutil.Process()
            
            with self._lock:
                self._resource_usage.cpu_percent = process.cpu_percent(interval=0.1)
                memory_info = process.memory_info()
                self._resource_usage.memory_mb = memory_info.rss / (1024 * 1024)
                self._resource_usage.memory_percent = process.memory_percent()
                self._resource_usage.thread_count = process.num_threads()
        
        except ImportError:
            # psutil not available, use default values
            with self._lock:
                self._resource_usage.cpu_percent = 50.0
                self._resource_usage.memory_percent = 50.0
                self._resource_usage.memory_mb = 100.0
                self._resource_usage.thread_count = 1
        
        except Exception as e:
            logger.warning(f"Error updating resource usage: {e}")
    
    def get_metrics(self) -> AgentMetrics:
        """Get agent metrics"""
        with self._lock:
            return self._metrics
    
    def get_resource_usage(self) -> ResourceUsage:
        """Get resource usage"""
        with self._lock:
            return self._resource_usage
    
    def get_tpm_status(self) -> Dict[str, Any]:
        """Get TPM status"""
        return self._tpm_tracker.get_stats().__dict__
    
    def heartbeat(self) -> bool:
        """
        Send heartbeat to indicate agent is alive
        
        Returns:
            True if heartbeat successful
        """
        self._last_heartbeat = time.time()
        self.update_resource_usage()
        
        logger.debug(f"Agent '{self._agent_id}' heartbeat")
        return True
    
    def is_healthy(self) -> bool:
        """
        Check if agent is healthy
        
        Returns:
            True if agent is healthy
        """
        with self._lock:
            # Check state
            if self._state in [AgentState.ERROR, AgentState.TERMINATED]:
                return False
            
            # Check error count
            if self._error_count >= self._max_errors:
                return False
            
            # Check heartbeat (within last 60 seconds)
            if time.time() - self._last_heartbeat > 60:
                return False
        
        return True
    
    def reset_metrics(self) -> None:
        """Reset agent metrics"""
        with self._lock:
            self._metrics = AgentMetrics()
        
        logger.info(f"Agent '{self._agent_id}' metrics reset")
    
    def get_status(self) -> Dict[str, Any]:
        """
        Get comprehensive agent status
        
        Returns:
            Dictionary with agent status
        """
        self.update_resource_usage()
        
        return {
            "agent_id": self._agent_id,
            "agent_type": self._agent_type,
            "state": self._state.value,
            "is_healthy": self.is_healthy(),
            "metrics": self._metrics.__dict__,
            "resource_usage": self._resource_usage.__dict__,
            "tpm_status": self.get_tpm_status(),
            "created_at": self._created_at,
            "last_heartbeat": self._last_heartbeat,
            "error_count": self._error_count,
            "recovery_attempts": self._recovery_attempts
        }
