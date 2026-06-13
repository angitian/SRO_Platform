"""
TPM Tracker for Phase 3 - Intelligent Request Queue System

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - TPM Management
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.1.1: สร้าง Global Request Queue
"""

import time
import threading
from typing import Dict, List, Tuple, Any
from dataclasses import dataclass
from collections import deque
import logging
import statistics

logger = logging.getLogger(__name__)


@dataclass
class TPMWindow:
    """TPM measurement window"""
    start_time: float
    end_time: float
    tokens_used: int
    requests_count: int


@dataclass
class TPMStats:
    """TPM statistics"""
    current_tpm: int = 0
    target_tpm: int = 3200000  # 80% of 4M
    utilization: float = 0.0
    trend: str = "STABLE"  # RISING, STABLE, FALLING
    predicted_next_tpm: int = 0
    recommended_rate_adjustment: float = 1.0


class TPMTracker:
    """
    TPM Tracker for real-time token usage monitoring
    
    Implements:
    - Real-time token usage monitoring
    - Predictive throttling
    - Usage trend analysis
    - Automatic rate adjustment
    - TPM target: 80% of 4M (3.2M tokens/minute)
    """
    
    def __init__(self, target_tpm: int = 3200000):
        self._target_tpm = target_tpm
        self._max_tpm = 4000000  # 4M tokens/minute
        
        # Sliding windows for different time periods
        self._current_window: deque[Tuple[float, int]] = deque()  # (timestamp, tokens)
        self._minute_windows: deque[TPMWindow] = deque(maxlen=60)  # Last 60 minutes
        self._hour_windows: deque[TPMWindow] = deque(maxlen=24)  # Last 24 hours
        
        self._lock = threading.Lock()
        self._window_size = 60  # 60 seconds for current window
        
        # Trend analysis
        self._trend_history: List[float] = []
        self._max_trend_history = 10
        
        logger.info(f"TPMTracker initialized with target TPM: {target_tpm}")
    
    def track_token_usage(self, tokens: int) -> None:
        """
        Track token usage for a request
        
        Args:
            tokens: Number of tokens used
        """
        current_time = time.time()
        
        with self._lock:
            # Add to current window
            self._current_window.append((current_time, tokens))
            
            # Remove old entries outside the window
            while self._current_window and current_time - self._current_window[0][0] > self._window_size:
                self._current_window.popleft()
    
    def get_current_tpm(self) -> int:
        """
        Get current TPM (tokens per minute)
        
        Returns:
            Current TPM value
        """
        with self._lock:
            if not self._current_window:
                return 0
            
            current_time = time.time()
            
            # Calculate tokens in the last 60 seconds
            tokens_in_window = sum(tokens for _, tokens in self._current_window)
            
            # Scale to per minute
            window_duration = current_time - self._current_window[0][0]
            if window_duration > 0:
                tpm = int(tokens_in_window / window_duration * 60)
            else:
                tpm = tokens_in_window
            
            return tpm
    
    def get_stats(self) -> TPMStats:
        """
        Get comprehensive TPM statistics
        
        Returns:
            TPMStats object with current statistics
        """
        current_tpm = self.get_current_tpm()
        utilization = current_tpm / self._target_tpm if self._target_tpm > 0 else 0
        
        # Analyze trend
        trend = self._analyze_trend()
        
        # Predict next TPM
        predicted_next_tpm = self._predict_next_tpm()
        
        # Calculate recommended rate adjustment
        rate_adjustment = self._calculate_rate_adjustment(current_tpm, utilization)
        
        return TPMStats(
            current_tpm=current_tpm,
            target_tpm=self._target_tpm,
            utilization=utilization,
            trend=trend,
            predicted_next_tpm=predicted_next_tpm,
            recommended_rate_adjustment=rate_adjustment
        )
    
    def _analyze_trend(self) -> str:
        """
        Analyze TPM trend
        
        Returns:
            Trend direction: RISING, STABLE, or FALLING
        """
        with self._lock:
            if len(self._minute_windows) < 3:
                return "STABLE"
            
            # Get last 3 minute windows
            recent_windows = list(self._minute_windows)[-3:]
            
            if len(recent_windows) < 3:
                return "STABLE"
            
            # Calculate trend
            tpm_values = [window.tokens_used for window in recent_windows]
            
            if len(tpm_values) < 3:
                return "STABLE"
            
            # Simple linear regression
            x = list(range(len(tpm_values)))
            try:
                slope = statistics.correlation(x, tpm_values)
            except statistics.StatisticsError:
                slope = 0
            
            if slope > 0.1:
                return "RISING"
            elif slope < -0.1:
                return "FALLING"
            else:
                return "STABLE"
    
    def _predict_next_tpm(self) -> int:
        """
        Predict next minute's TPM
        
        Returns:
            Predicted TPM value
        """
        with self._lock:
            if len(self._minute_windows) < 2:
                return self.get_current_tpm()
            
            # Simple moving average prediction
            recent_tpms = [window.tokens_used for window in list(self._minute_windows)[-5:]]
            
            if not recent_tpms:
                return self.get_current_tpm()
            
            # Weighted average (more recent = higher weight)
            weights = list(range(1, len(recent_tpms) + 1))
            weighted_sum = sum(tpm * weight for tpm, weight in zip(recent_tpms, weights))
            total_weight = sum(weights)
            
            predicted_tpm = int(weighted_sum / total_weight)
            
            return predicted_tpm
    
    def _calculate_rate_adjustment(self, current_tpm: int, utilization: float) -> float:
        """
        Calculate recommended rate adjustment
        
        Args:
            current_tpm: Current TPM
            utilization: Current utilization (0-1)
        
        Returns:
            Rate adjustment factor (1.0 = no change, <1.0 = slow down, >1.0 = speed up)
        """
        if utilization < 0.5:
            # Well under target, can speed up
            return 1.2
        elif utilization < 0.7:
            # Under target, slight speed up
            return 1.1
        elif utilization < 0.85:
            # Near target, maintain
            return 1.0
        elif utilization < 0.95:
            # Approaching limit, slow down
            return 0.9
        elif utilization < 1.0:
            # Near limit, slow down significantly
            return 0.7
        else:
            # Over limit, aggressive slowdown
            return 0.5
    
    def should_throttle(self) -> bool:
        """
        Determine if throttling is needed
        
        Returns:
            True if throttling is recommended
        """
        stats = self.get_stats()
        
        # Throttle if approaching limit
        return stats.utilization > 0.85 or stats.trend == "RISING" and stats.utilization > 0.7
    
    def get_throttle_delay(self) -> float:
        """
        Get recommended throttle delay in seconds
        
        Returns:
            Delay in seconds
        """
        stats = self.get_stats()
        
        if stats.utilization < 0.7:
            return 0.0
        elif stats.utilization < 0.85:
            return 0.5
        elif stats.utilization < 0.95:
            return 1.0
        else:
            return 2.0
    
    def close_window(self) -> None:
        """Close the current window and start a new one"""
        with self._lock:
            if not self._current_window:
                return
            
            current_time = time.time()
            window_start = self._current_window[0][0]
            tokens_used = sum(tokens for _, tokens in self._current_window)
            requests_count = len(self._current_window)
            
            window = TPMWindow(
                start_time=window_start,
                end_time=current_time,
                tokens_used=tokens_used,
                requests_count=requests_count
            )
            
            # Add to minute windows
            self._minute_windows.append(window)
            
            # Clear current window
            self._current_window.clear()
            
            logger.debug(f"Closed TPM window: {tokens_used} tokens in {requests_count} requests")
    
    def get_historical_stats(self, minutes: int = 60) -> Dict[str, Any]:
        """
        Get historical TPM statistics
        
        Args:
            minutes: Number of minutes of history to retrieve
        
        Returns:
            Dictionary with historical statistics
        """
        with self._lock:
            windows = list(self._minute_windows)[-minutes:]
            
            if not windows:
                return {
                    "average_tpm": 0,
                    "max_tpm": 0,
                    "min_tpm": 0,
                    "total_tokens": 0,
                    "total_requests": 0
                }
            
            tpms = [window.tokens_used for window in windows]
            total_tokens = sum(tpms)
            total_requests = sum(window.requests_count for window in windows)
            
            return {
                "average_tpm": statistics.mean(tpms) if tpms else 0,
                "max_tpm": max(tpms) if tpms else 0,
                "min_tpm": min(tpms) if tpms else 0,
                "total_tokens": total_tokens,
                "total_requests": total_requests,
                "window_count": len(windows)
            }
    
    def reset(self) -> None:
        """Reset tracker state"""
        with self._lock:
            self._current_window.clear()
            self._minute_windows.clear()
            self._hour_windows.clear()
            self._trend_history.clear()
        
        logger.info("TPMTracker reset")
