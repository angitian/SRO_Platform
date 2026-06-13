"""
Layer 3 Protection for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Layer 3 Protection
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.6.1: สร้าง Multi-Layer Protection
"""

import time
from typing import Dict, Any, List, Callable
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class SystemMode(Enum):
    """System operation modes"""
    NORMAL = "normal"
    DEGRADED = "degraded"
    EMERGENCY = "emergency"


@dataclass
class ThresholdConfig:
    """Threshold configuration"""
    request_rate_threshold: float
    error_rate_threshold: float
    latency_threshold: float
    auto_tune: bool = True


@dataclass
class EmergencyConfig:
    """Emergency mode configuration"""
    activation_threshold: float  # error rate
    deactivation_threshold: float  # error rate
    min_duration: float  # seconds
    max_duration: float  # seconds


class Layer3Protection:
    """
    Layer 3 Protection - Dynamic parameter adjustment and system-wide coordination
    
    Implements:
    - Dynamic parameter adjustment
    - Real-time threshold tuning
    - Emergency mode activation
    - System-wide coordination
    """
    
    def __init__(self, protection_id: str):
        self._protection_id = protection_id
        
        # Current system mode
        self._system_mode = SystemMode.NORMAL
        self._mode_change_time = time.time()
        
        # Threshold configuration
        self._threshold_config = ThresholdConfig(
            request_rate_threshold=100.0,
            error_rate_threshold=0.1,
            latency_threshold=5.0,
            auto_tune=True
        )
        
        # Emergency configuration
        self._emergency_config = EmergencyConfig(
            activation_threshold=0.3,
            deactivation_threshold=0.1,
            min_duration=60.0,
            max_duration=600.0
        )
        
        # Current thresholds (dynamic)
        self._current_thresholds = {
            'request_rate': self._threshold_config.request_rate_threshold,
            'error_rate': self._threshold_config.error_rate_threshold,
            'latency': self._threshold_config.latency_threshold
        }
        
        # Parameter adjustment history
        self._adjustment_history: List[Dict[str, Any]] = []
        
        # Coordination callbacks
        self._coordination_callbacks: Dict[str, Callable] = {}
        
        # Monitoring data
        self._monitoring_data = {
            'mode_transitions': 0,
            'threshold_adjustments': 0,
            'emergency_activations': 0,
            'emergency_duration': 0.0
        }
        
        logger.info(f"Layer3Protection '{protection_id}' initialized")
    
    def get_protection_id(self) -> str:
        """Get protection ID"""
        return self._protection_id
    
    def adjust_parameters(self, metrics: Dict[str, float]) -> Dict[str, Any]:
        """
        Dynamically adjust parameters based on metrics
        
        Args:
            metrics: Current system metrics
        
        Returns:
            Adjustment result
        """
        if not self._threshold_config.auto_tune:
            return {
                'adjusted': False,
                'reason': 'auto_tune_disabled'
            }
        
        adjustments = {}
        
        # Adjust request rate threshold
        request_rate = metrics.get('request_rate', 0)
        if request_rate > self._current_thresholds['request_rate'] * 0.9:
            # Increase threshold
            new_threshold = self._current_thresholds['request_rate'] * 1.1
            adjustments['request_rate'] = {
                'old': self._current_thresholds['request_rate'],
                'new': new_threshold,
                'direction': 'increase'
            }
            self._current_thresholds['request_rate'] = new_threshold
        elif request_rate < self._current_thresholds['request_rate'] * 0.5:
            # Decrease threshold
            new_threshold = self._current_thresholds['request_rate'] * 0.9
            adjustments['request_rate'] = {
                'old': self._current_thresholds['request_rate'],
                'new': new_threshold,
                'direction': 'decrease'
            }
            self._current_thresholds['request_rate'] = new_threshold
        
        # Adjust error rate threshold
        error_rate = metrics.get('error_rate', 0)
        if error_rate > self._current_thresholds['error_rate'] * 1.2:
            # Increase threshold (tolerate more errors)
            new_threshold = min(0.5, self._current_thresholds['error_rate'] * 1.1)
            adjustments['error_rate'] = {
                'old': self._current_thresholds['error_rate'],
                'new': new_threshold,
                'direction': 'increase'
            }
            self._current_thresholds['error_rate'] = new_threshold
        
        if adjustments:
            self._record_adjustment(adjustments)
            self._monitoring_data['threshold_adjustments'] += 1
            logger.info(f"Adjusted parameters: {adjustments}")
        
        return {
            'adjusted': len(adjustments) > 0,
            'adjustments': adjustments,
            'current_thresholds': self._current_thresholds.copy()
        }
    
    def check_emergency_mode(self, metrics: Dict[str, float]) -> bool:
        """
        Check if emergency mode should be activated or deactivated
        
        Args:
            metrics: Current system metrics
        
        Returns:
            True if mode changed
        """
        error_rate = metrics.get('error_rate', 0)
        mode_changed = False
        
        if self._system_mode != SystemMode.EMERGENCY:
            # Check if should activate emergency mode
            if error_rate >= self._emergency_config.activation_threshold:
                self._activate_emergency_mode()
                mode_changed = True
        else:
            # Check if should deactivate emergency mode
            if error_rate <= self._emergency_config.deactivation_threshold:
                duration = time.time() - self._mode_change_time
                if duration >= self._emergency_config.min_duration:
                    self._deactivate_emergency_mode()
                    mode_changed = True
        
        return mode_changed
    
    def _activate_emergency_mode(self) -> None:
        """Activate emergency mode"""
        old_mode = self._system_mode
        self._system_mode = SystemMode.EMERGENCY
        self._mode_change_time = time.time()
        self._monitoring_data['mode_transitions'] += 1
        self._monitoring_data['emergency_activations'] += 1
        
        # Notify coordination callbacks
        self._notify_coordination('emergency_activated', {
            'previous_mode': old_mode.value,
            'timestamp': time.time()
        })
        
        logger.warning("Emergency mode activated")
    
    def _deactivate_emergency_mode(self) -> None:
        """Deactivate emergency mode"""
        old_mode = self._system_mode
        duration = time.time() - self._mode_change_time
        self._monitoring_data['emergency_duration'] += duration
        
        # Determine new mode
        if duration > self._emergency_config.max_duration:
            self._system_mode = SystemMode.DEGRADED
        else:
            self._system_mode = SystemMode.NORMAL
        
        self._mode_change_time = time.time()
        self._monitoring_data['mode_transitions'] += 1
        
        # Notify coordination callbacks
        self._notify_coordination('emergency_deactivated', {
            'previous_mode': old_mode.value,
            'new_mode': self._system_mode.value,
            'duration': duration,
            'timestamp': time.time()
        })
        
        logger.info(f"Emergency mode deactivated after {duration:.2f}s, new mode: {self._system_mode.value}")
    
    def set_system_mode(self, mode: SystemMode) -> None:
        """
        Manually set system mode
        
        Args:
            mode: System mode to set
        """
        old_mode = self._system_mode
        self._system_mode = mode
        self._mode_change_time = time.time()
        self._monitoring_data['mode_transitions'] += 1
        
        # Notify coordination callbacks
        self._notify_coordination('mode_changed', {
            'previous_mode': old_mode.value,
            'new_mode': mode.value,
            'timestamp': time.time()
        })
        
        logger.info(f"System mode changed from {old_mode.value} to {mode.value}")
    
    def get_system_mode(self) -> SystemMode:
        """Get current system mode"""
        return self._system_mode
    
    def register_coordination_callback(self, event: str, callback: Callable) -> None:
        """
        Register a coordination callback
        
        Args:
            event: Event name
            callback: Callback function
        """
        self._coordination_callbacks[event] = callback
        logger.debug(f"Registered coordination callback for event '{event}'")
    
    def _notify_coordination(self, event: str, data: Dict[str, Any]) -> None:
        """
        Notify coordination callbacks
        
        Args:
            event: Event name
            data: Event data
        """
        callback = self._coordination_callbacks.get(event)
        if callback:
            try:
                callback(data)
            except Exception as e:
                logger.error(f"Coordination callback error for '{event}': {str(e)}")
    
    def _record_adjustment(self, adjustments: Dict[str, Any]) -> None:
        """
        Record parameter adjustment
        
        Args:
            adjustments: Adjustment data
        """
        record = {
            'timestamp': time.time(),
            'adjustments': adjustments,
            'thresholds': self._current_thresholds.copy()
        }
        
        self._adjustment_history.append(record)
        
        # Keep history manageable
        if len(self._adjustment_history) > 1000:
            self._adjustment_history.pop(0)
    
    def set_threshold_config(self, config: ThresholdConfig) -> None:
        """
        Set threshold configuration
        
        Args:
            config: Threshold configuration
        """
        self._threshold_config = config
        logger.debug(f"Updated threshold config: {config}")
    
    def set_emergency_config(self, config: EmergencyConfig) -> None:
        """
        Set emergency configuration
        
        Args:
            config: Emergency configuration
        """
        self._emergency_config = config
        logger.debug(f"Updated emergency config: {config}")
    
    def get_current_thresholds(self) -> Dict[str, float]:
        """Get current dynamic thresholds"""
        return self._current_thresholds.copy()
    
    def get_adjustment_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Get adjustment history
        
        Args:
            limit: Maximum number of records
        
        Returns:
            Adjustment history
        """
        return self._adjustment_history[-limit:]
    
    def get_monitoring_data(self) -> Dict[str, Any]:
        """Get monitoring data"""
        return {
            'current_mode': self._system_mode.value,
            'mode_duration': time.time() - self._mode_change_time,
            'mode_transitions': self._monitoring_data['mode_transitions'],
            'threshold_adjustments': self._monitoring_data['threshold_adjustments'],
            'emergency_activations': self._monitoring_data['emergency_activations'],
            'total_emergency_duration': self._monitoring_data['emergency_duration'],
            'current_thresholds': self._current_thresholds.copy()
        }
    
    def reset_monitoring(self) -> None:
        """Reset monitoring data"""
        self._monitoring_data = {
            'mode_transitions': 0,
            'threshold_adjustments': 0,
            'emergency_activations': 0,
            'emergency_duration': 0.0
        }
        logger.info("Reset monitoring data")
