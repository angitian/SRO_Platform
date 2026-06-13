"""
Layer 2 Protection for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Layer 2 Protection
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.6.1: สร้าง Multi-Layer Protection
"""

import time
import random
from typing import Dict, Any, Optional
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class BackoffConfig:
    """Exponential backoff configuration"""
    base_delay: float  # seconds
    max_delay: float  # seconds
    multiplier: float = 2.0


@dataclass
class RetryConfig:
    """Retry configuration"""
    max_retries: int
    retry_on_429: bool = True
    retry_on_5xx: bool = True


@dataclass
class DegradationConfig:
    """Graceful degradation configuration"""
    enabled: bool = True
    timeout_multiplier: float = 1.5
    cache_fallback: bool = True
    simplified_response: bool = False


class Layer2Protection:
    """
    Layer 2 Protection - Retry and backoff strategies
    
    Implements:
    - Exponential backoff
    - Jitter addition
    - Retry limits
    - Graceful degradation
    """
    
    def __init__(self, protection_id: str):
        self._protection_id = protection_id
        
        # Backoff configuration
        self._backoff_config = BackoffConfig(
            base_delay=1.0,
            max_delay=60.0,
            multiplier=2.0
        )
        
        # Retry configuration
        self._retry_config = RetryConfig(
            max_retries=3,
            retry_on_429=True,
            retry_on_5xx=True
        )
        
        # Degradation configuration
        self._degradation_config = DegradationConfig(
            enabled=True,
            timeout_multiplier=1.5,
            cache_fallback=True,
            simplified_response=False
        )
        
        # Retry tracking
        self._retry_tracking: Dict[str, Dict[str, Any]] = {}
        
        # Degradation state
        self._degradation_active = False
        self._degradation_start_time = 0.0
        
        # Monitoring data
        self._monitoring_data = {
            'total_retries': 0,
            'successful_retries': 0,
            'failed_retries': 0,
            'backoff_activations': 0,
            'degradation_activations': 0
        }
        
        logger.info(f"Layer2Protection '{protection_id}' initialized")
    
    def get_protection_id(self) -> str:
        """Get protection ID"""
        return self._protection_id
    
    def calculate_backoff(self, attempt: int, add_jitter: bool = True) -> float:
        """
        Calculate exponential backoff delay
        
        Args:
            attempt: Retry attempt number (0-indexed)
            add_jitter: Whether to add jitter
        
        Returns:
            Backoff delay in seconds
        """
        # Calculate exponential backoff
        delay = self._backoff_config.base_delay * (self._backoff_config.multiplier ** attempt)
        
        # Cap at max delay
        delay = min(delay, self._backoff_config.max_delay)
        
        # Add jitter
        if add_jitter:
            jitter = delay * 0.1  # 10% jitter
            delay = delay + random.uniform(-jitter, jitter)
            delay = max(0, delay)  # Ensure non-negative
        
        return delay
    
    def should_retry(self, status_code: int, attempt: int) -> bool:
        """
        Determine if request should be retried
        
        Args:
            status_code: HTTP status code
            attempt: Current attempt number
        
        Returns:
            True if should retry
        """
        # Check max retries
        if attempt >= self._retry_config.max_retries:
            return False
        
        # Check status code
        if status_code == 429:
            return self._retry_config.retry_on_429
        elif 500 <= status_code < 600:
            return self._retry_config.retry_on_5xx
        
        return False
    
    def record_retry_attempt(self, request_id: str, status_code: int, attempt: int) -> None:
        """
        Record a retry attempt
        
        Args:
            request_id: Request identifier
            status_code: HTTP status code
            attempt: Attempt number
        """
        if request_id not in self._retry_tracking:
            self._retry_tracking[request_id] = {
                'attempts': [],
                'start_time': time.time()
            }
        
        self._retry_tracking[request_id]['attempts'].append({
            'attempt': attempt,
            'status_code': status_code,
            'timestamp': time.time()
        })
        
        self._monitoring_data['total_retries'] += 1
        self._monitoring_data['backoff_activations'] += 1
    
    def record_retry_success(self, request_id: str) -> None:
        """
        Record a successful retry
        
        Args:
            request_id: Request identifier
        """
        self._monitoring_data['successful_retries'] += 1
        
        if request_id in self._retry_tracking:
            duration = time.time() - self._retry_tracking[request_id]['start_time']
            logger.debug(f"Retry successful for '{request_id}' after {duration:.2f}s")
            del self._retry_tracking[request_id]
    
    def record_retry_failure(self, request_id: str) -> None:
        """
        Record a failed retry
        
        Args:
            request_id: Request identifier
        """
        self._monitoring_data['failed_retries'] += 1
        
        if request_id in self._retry_tracking:
            duration = time.time() - self._retry_tracking[request_id]['start_time']
            logger.debug(f"Retry failed for '{request_id}' after {duration:.2f}s")
            del self._retry_tracking[request_id]
    
    def activate_degradation(self) -> None:
        """Activate graceful degradation mode"""
        if not self._degradation_active and self._degradation_config.enabled:
            self._degradation_active = True
            self._degradation_start_time = time.time()
            self._monitoring_data['degradation_activations'] += 1
            logger.warning("Activated graceful degradation mode")
    
    def deactivate_degradation(self) -> None:
        """Deactivate graceful degradation mode"""
        if self._degradation_active:
            self._degradation_active = False
            duration = time.time() - self._degradation_start_time
            logger.info(f"Deactivated graceful degradation mode after {duration:.2f}s")
    
    def is_degradation_active(self) -> bool:
        """Check if degradation mode is active"""
        return self._degradation_active
    
    def get_degraded_timeout(self, base_timeout: float) -> float:
        """
        Get timeout with degradation multiplier
        
        Args:
            base_timeout: Base timeout value
        
        Returns:
            Adjusted timeout
        """
        if self._degradation_active:
            return base_timeout * self._degradation_config.timeout_multiplier
        return base_timeout
    
    def should_use_cache_fallback(self) -> bool:
        """Check if cache fallback should be used"""
        return self._degradation_active and self._degradation_config.cache_fallback
    
    def should_use_simplified_response(self) -> bool:
        """Check if simplified response should be used"""
        return self._degradation_active and self._degradation_config.simplified_response
    
    def set_backoff_config(self, config: BackoffConfig) -> None:
        """
        Set backoff configuration
        
        Args:
            config: Backoff configuration
        """
        self._backoff_config = config
        logger.debug(f"Updated backoff config: base={config.base_delay}s, max={config.max_delay}s")
    
    def set_retry_config(self, config: RetryConfig) -> None:
        """
        Set retry configuration
        
        Args:
            config: Retry configuration
        """
        self._retry_config = config
        logger.debug(f"Updated retry config: max={config.max_retries}")
    
    def set_degradation_config(self, config: DegradationConfig) -> None:
        """
        Set degradation configuration
        
        Args:
            config: Degradation configuration
        """
        self._degradation_config = config
        logger.debug(f"Updated degradation config: enabled={config.enabled}")
    
    def get_retry_tracking(self, request_id: str) -> Optional[Dict[str, Any]]:
        """
        Get retry tracking for a request
        
        Args:
            request_id: Request identifier
        
        Returns:
            Retry tracking data or None
        """
        return self._retry_tracking.get(request_id)
    
    def get_monitoring_data(self) -> Dict[str, Any]:
        """Get monitoring data"""
        total = self._monitoring_data['total_retries']
        
        if total == 0:
            return {
                'total_retries': 0,
                'success_rate': 0.0,
                'backoff_activations': 0,
                'degradation_activations': 0,
                'degradation_active': self._degradation_active
            }
        
        return {
            'total_retries': total,
            'successful_retries': self._monitoring_data['successful_retries'],
            'failed_retries': self._monitoring_data['failed_retries'],
            'success_rate': self._monitoring_data['successful_retries'] / total,
            'backoff_activations': self._monitoring_data['backoff_activations'],
            'degradation_activations': self._monitoring_data['degradation_activations'],
            'degradation_active': self._degradation_active,
            'degradation_duration': time.time() - self._degradation_start_time if self._degradation_active else 0.0
        }
    
    def reset_monitoring(self) -> None:
        """Reset monitoring data"""
        self._monitoring_data = {
            'total_retries': 0,
            'successful_retries': 0,
            'failed_retries': 0,
            'backoff_activations': 0,
            'degradation_activations': 0
        }
        logger.info("Reset monitoring data")
