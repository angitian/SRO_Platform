"""
Circuit Breaker for Phase 3 - Intelligent Request Queue System

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Circuit Breaker
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.1.1: สร้าง Global Request Queue
"""

import time
import threading
from typing import Callable, Optional, Dict, Any
from enum import Enum
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


class CircuitState(str, Enum):
    """Circuit breaker states"""
    CLOSED = "CLOSED"  # Normal operation
    OPEN = "OPEN"  # Circuit is open, blocking requests
    HALF_OPEN = "HALF_OPEN"  # Testing if service is recovered


class FallbackStrategy(str, Enum):
    """Fallback strategies when circuit is open"""
    REJECT = "REJECT"  # Reject the request immediately
    QUEUE = "QUEUE"  # Queue the request for retry
    CACHE = "CACHE"  # Return cached response if available
    DEFAULT = "DEFAULT"  # Return default response


@dataclass
class CircuitBreakerConfig:
    """Circuit breaker configuration"""
    failure_threshold: int = 5  # Number of failures before opening
    recovery_timeout: int = 60  # Seconds before attempting recovery
    success_threshold: int = 2  # Number of successes to close circuit in HALF_OPEN
    timeout: float = 10.0  # Request timeout in seconds
    fallback_strategy: FallbackStrategy = FallbackStrategy.QUEUE


class CircuitBreaker:
    """
    Circuit Breaker for failure detection and automatic recovery
    
    Implements:
    - Failure detection logic
    - Automatic recovery mechanisms
    - Health monitoring
    - Fallback strategies
    """
    
    def __init__(self, name: str, config: Optional[CircuitBreakerConfig] = None):
        self._name = name
        self._config = config or CircuitBreakerConfig()
        
        # Circuit state
        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._success_count = 0
        self._last_failure_time = 0.0
        self._last_success_time = 0.0
        
        # Statistics
        self._total_requests = 0
        self._total_failures = 0
        self._total_successes = 0
        self._total_rejected = 0
        
        # Lock for thread safety
        self._lock = threading.Lock()
        
        logger.info(f"CircuitBreaker '{name}' initialized with config: {self._config}")
    
    def call(self, func: Callable, *args, **kwargs) -> Any:
        """
        Execute a function with circuit breaker protection
        
        Args:
            func: Function to execute
            *args: Function arguments
            **kwargs: Function keyword arguments
        
        Returns:
            Function result or fallback response
        
        Raises:
            Exception: If circuit is open and fallback is REJECT
        """
        with self._lock:
            self._total_requests += 1
        
        # Check if circuit is open
        if self._state == CircuitState.OPEN:
            if self._should_attempt_recovery():
                self._transition_to_half_open()
            else:
                self._total_rejected += 1
                return self._execute_fallback(func, *args, **kwargs)
        
        # Execute the function
        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure(e)
            return self._execute_fallback(func, *args, **kwargs, error=e)
    
    async def async_call(self, func: Callable, *args, **kwargs) -> Any:
        """
        Execute an async function with circuit breaker protection
        
        Args:
            func: Async function to execute
            *args: Function arguments
            **kwargs: Function keyword arguments
        
        Returns:
            Function result or fallback response
        """
        with self._lock:
            self._total_requests += 1
        
        # Check if circuit is open
        if self._state == CircuitState.OPEN:
            if self._should_attempt_recovery():
                self._transition_to_half_open()
            else:
                self._total_rejected += 1
                return await self._execute_async_fallback(func, *args, **kwargs)
        
        # Execute the function
        try:
            result = await func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure(e)
            return await self._execute_async_fallback(func, *args, **kwargs, error=e)
    
    def _should_attempt_recovery(self) -> bool:
        """Check if recovery should be attempted"""
        current_time = time.time()
        return current_time - self._last_failure_time >= self._config.recovery_timeout
    
    def _transition_to_half_open(self) -> None:
        """Transition circuit to HALF_OPEN state"""
        self._state = CircuitState.HALF_OPEN
        self._success_count = 0
        logger.info(f"CircuitBreaker '{self._name}' transitioned to HALF_OPEN")
    
    def _transition_to_open(self) -> None:
        """Transition circuit to OPEN state"""
        self._state = CircuitState.OPEN
        self._last_failure_time = time.time()
        logger.warning(f"CircuitBreaker '{self._name}' transitioned to OPEN")
    
    def _transition_to_closed(self) -> None:
        """Transition circuit to CLOSED state"""
        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._success_count = 0
        logger.info(f"CircuitBreaker '{self._name}' transitioned to CLOSED")
    
    def _on_success(self) -> None:
        """Handle successful request"""
        with self._lock:
            self._total_successes += 1
            self._last_success_time = time.time()
            
            if self._state == CircuitState.HALF_OPEN:
                self._success_count += 1
                
                if self._success_count >= self._config.success_threshold:
                    self._transition_to_closed()
            elif self._state == CircuitState.CLOSED:
                # Reset failure count on success in CLOSED state
                self._failure_count = 0
    
    def _on_failure(self, error: Exception) -> None:
        """Handle failed request"""
        with self._lock:
            self._total_failures += 1
            self._last_failure_time = time.time()
            
            if self._state == CircuitState.CLOSED:
                self._failure_count += 1
                
                if self._failure_count >= self._config.failure_threshold:
                    self._transition_to_open()
            elif self._state == CircuitState.HALF_OPEN:
                # Failure in HALF_OPEN means service is not recovered
                self._transition_to_open()
        
        logger.warning(f"CircuitBreaker '{self._name}' recorded failure: {error}")
    
    def _execute_fallback(self, func: Callable, *args, error: Optional[Exception] = None, **kwargs) -> Any:
        """
        Execute fallback strategy
        
        Args:
            func: Original function
            *args: Function arguments
            error: Exception that caused failure
            **kwargs: Function keyword arguments
        
        Returns:
            Fallback response
        """
        strategy = self._config.fallback_strategy
        
        if strategy == FallbackStrategy.REJECT:
            if error:
                raise error
            raise Exception("Circuit breaker is OPEN")
        
        elif strategy == FallbackStrategy.QUEUE:
            logger.info(f"Request queued for retry (circuit breaker '{self._name}' is {self._state})")
            # Return None to indicate request should be queued
            return None
        
        elif strategy == FallbackStrategy.CACHE:
            logger.info(f"Returning cached response (circuit breaker '{self._name}' is {self._state})")
            # Return None to indicate cache should be used
            return None
        
        elif strategy == FallbackStrategy.DEFAULT:
            logger.info(f"Returning default response (circuit breaker '{self._name}' is {self._state})")
            return {"status": "circuit_open", "message": "Service unavailable"}
        
        return None
    
    async def _execute_async_fallback(self, func: Callable, *args, error: Optional[Exception] = None, **kwargs) -> Any:
        """
        Execute fallback strategy for async functions
        
        Args:
            func: Original async function
            *args: Function arguments
            error: Exception that caused failure
            **kwargs: Function keyword arguments
        
        Returns:
            Fallback response
        """
        # For async, we use the same fallback logic
        return self._execute_fallback(func, *args, error=error, **kwargs)
    
    def get_state(self) -> CircuitState:
        """Get current circuit state"""
        return self._state
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get circuit breaker statistics
        
        Returns:
            Dictionary with statistics
        """
        return {
            "name": self._name,
            "state": self._state.value,
            "failure_count": self._failure_count,
            "success_count": self._success_count,
            "last_failure_time": self._last_failure_time,
            "last_success_time": self._last_success_time,
            "total_requests": self._total_requests,
            "total_failures": self._total_failures,
            "total_successes": self._total_successes,
            "total_rejected": self._total_rejected,
            "config": {
                "failure_threshold": self._config.failure_threshold,
                "recovery_timeout": self._config.recovery_timeout,
                "success_threshold": self._config.success_threshold,
                "fallback_strategy": self._config.fallback_strategy.value
            }
        }
    
    def reset(self) -> None:
        """Reset circuit breaker to initial state"""
        with self._lock:
            self._state = CircuitState.CLOSED
            self._failure_count = 0
            self._success_count = 0
            self._last_failure_time = 0.0
            self._last_success_time = 0.0
            self._total_requests = 0
            self._total_failures = 0
            self._total_successes = 0
            self._total_rejected = 0
        
        logger.info(f"CircuitBreaker '{self._name}' reset to initial state")
    
    def force_open(self) -> None:
        """Force circuit to OPEN state (for testing or manual intervention)"""
        with self._lock:
            self._state = CircuitState.OPEN
            self._last_failure_time = time.time()
        
        logger.warning(f"CircuitBreaker '{self._name}' forced to OPEN state")
    
    def force_close(self) -> None:
        """Force circuit to CLOSED state (for testing or manual intervention)"""
        with self._lock:
            self._state = CircuitState.CLOSED
            self._failure_count = 0
            self._success_count = 0
        
        logger.info(f"CircuitBreaker '{self._name}' forced to CLOSED state")
