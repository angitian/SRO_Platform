"""
Fallback System for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Fallback System
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.6.2: สร้าง Recovery Strategies
"""

import time
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class FallbackType(Enum):
    """Fallback type categories"""
    MODEL = "model"
    SERVICE = "service"
    DATA = "data"
    FUNCTIONALITY = "functionality"


@dataclass
class FallbackConfig:
    """Fallback configuration"""
    fallback_type: FallbackType
    primary: str
    fallbacks: List[str]
    auto_switch: bool = True
    health_check_interval: float = 30.0


@dataclass
class FallbackState:
    """Fallback state"""
    current: str
    primary_available: bool
    last_switch_time: float
    switch_count: int


class FallbackSystem:
    """
    Fallback System for handling service degradation
    
    Implements:
    - Model fallback mechanisms
    - Service fallback
    - Data fallback
    - Functionality degradation
    """
    
    def __init__(self, system_id: str):
        self._system_id = system_id
        
        # Fallback configurations
        self._configs: Dict[str, FallbackConfig] = {}
        
        # Fallback states
        self._states: Dict[str, FallbackState] = {}
        
        # Health check results
        self._health_checks: Dict[str, Dict[str, bool]] = {}
        
        # Degradation level (0-100, where 100 is full functionality)
        self._degradation_level = 100
        
        # Monitoring data
        self._monitoring_data = {
            'total_switches': 0,
            'by_type': {t.value: 0 for t in FallbackType},
            'health_check_failures': 0
        }
        
        logger.info(f"FallbackSystem '{system_id}' initialized")
    
    def get_system_id(self) -> str:
        """Get system ID"""
        return self._system_id
    
    def add_fallback_config(self, config: FallbackConfig) -> None:
        """
        Add a fallback configuration
        
        Args:
            config: Fallback configuration
        """
        self._configs[config.primary] = config
        
        # Initialize state
        self._states[config.primary] = FallbackState(
            current=config.primary,
            primary_available=True,
            last_switch_time=time.time(),
            switch_count=0
        )
        
        logger.debug(f"Added fallback config for '{config.primary}'")
    
    def remove_fallback_config(self, primary: str) -> bool:
        """
        Remove a fallback configuration
        
        Args:
            primary: Primary identifier
        
        Returns:
            True if config was removed
        """
        if primary in self._configs:
            del self._configs[primary]
            del self._states[primary]
            logger.debug(f"Removed fallback config for '{primary}'")
            return True
        return False
    
    def get_current_fallback(self, primary: str) -> Optional[str]:
        """
        Get current fallback for a primary
        
        Args:
            primary: Primary identifier
        
        Returns:
            Current fallback or None
        """
        state = self._states.get(primary)
        return state.current if state else None
    
    def switch_to_fallback(self, primary: str, fallback: Optional[str] = None) -> bool:
        """
        Switch to a fallback
        
        Args:
            primary: Primary identifier
            fallback: Specific fallback to use, or None for next available
        
        Returns:
            True if switch was successful
        """
        config = self._configs.get(primary)
        if not config:
            return False
        
        state = self._states.get(primary)
        if not state:
            return False
        
        # Determine target fallback
        if fallback:
            if fallback not in config.fallbacks:
                return False
            target = fallback
        else:
            # Find first available fallback
            target = None
            for fb in config.fallbacks:
                if self._is_healthy(fb):
                    target = fb
                    break
            
            if not target:
                return False
        
        # Perform switch
        old_current = state.current
        state.current = target
        state.last_switch_time = time.time()
        state.switch_count += 1
        
        # Update monitoring
        self._monitoring_data['total_switches'] += 1
        self._monitoring_data['by_type'][config.fallback_type.value] += 1
        
        logger.info(f"Switched from '{old_current}' to '{target}' for primary '{primary}'")
        
        return True
    
    def switch_to_primary(self, primary: str) -> bool:
        """
        Switch back to primary
        
        Args:
            primary: Primary identifier
        
        Returns:
            True if switch was successful
        """
        config = self._configs.get(primary)
        if not config:
            return False
        
        state = self._states.get(primary)
        if not state:
            return False
        
        # Check if primary is healthy
        if not self._is_healthy(primary):
            return False
        
        # Perform switch
        old_current = state.current
        state.current = primary
        state.last_switch_time = time.time()
        
        logger.info(f"Switched back to primary '{primary}' from '{old_current}'")
        
        return True
    
    def _is_healthy(self, resource: str) -> bool:
        """
        Check if a resource is healthy
        
        Args:
            resource: Resource identifier
        
        Returns:
            True if healthy
        """
        # In real implementation, this would perform actual health checks
        return self._health_checks.get(resource, True)
    
    def update_health_status(self, resource: str, healthy: bool) -> None:
        """
        Update health status of a resource
        
        Args:
            resource: Resource identifier
            healthy: Health status
        """
        self._health_checks[resource] = healthy
        
        if not healthy:
            self._monitoring_data['health_check_failures'] += 1
    
    def auto_switch_check(self) -> List[str]:
        """
        Check and perform automatic switches for unhealthy primaries
        
        Returns:
            List of primaries that were switched
        """
        switched = []
        
        for primary, config in self._configs.items():
            if not config.auto_switch:
                continue
            
            state = self._states.get(primary)
            if not state:
                continue
            
            # Check if current is unhealthy
            if not self._is_healthy(state.current):
                # Try to switch
                if self.switch_to_fallback(primary):
                    switched.append(primary)
        
        return switched
    
    def set_degradation_level(self, level: float) -> None:
        """
        Set system degradation level
        
        Args:
            level: Degradation level (0-100)
        """
        self._degradation_level = max(0, min(100, level))
        logger.debug(f"Set degradation level: {self._degradation_level}%")
    
    def get_degradation_level(self) -> float:
        """Get current degradation level"""
        return self._degradation_level
    
    def apply_functionality_degradation(self) -> Dict[str, Any]:
        """
        Apply functionality based on degradation level
        
        Returns:
            Degradation settings
        """
        settings = {
            'full_features': self._degradation_level >= 80,
            'advanced_features': self._degradation_level >= 60,
            'basic_features': self._degradation_level >= 40,
            'minimal_features': self._degradation_level >= 20
        }
        
        return settings
    
    def get_fallback_state(self, primary: str) -> Optional[FallbackState]:
        """
        Get fallback state for a primary
        
        Args:
            primary: Primary identifier
        
        Returns:
            Fallback state or None
        """
        return self._states.get(primary)
    
    def get_all_states(self) -> Dict[str, FallbackState]:
        """Get all fallback states"""
        return self._states.copy()
    
    def get_config(self, primary: str) -> Optional[FallbackConfig]:
        """
        Get fallback configuration
        
        Args:
            primary: Primary identifier
        
        Returns:
            Fallback configuration or None
        """
        return self._configs.get(primary)
    
    def get_all_configs(self) -> List[FallbackConfig]:
        """Get all fallback configurations"""
        return list(self._configs.values())
    
    def get_monitoring_data(self) -> Dict[str, Any]:
        """Get monitoring data"""
        total = self._monitoring_data['total_switches']
        
        return {
            'total_switches': total,
            'by_type': self._monitoring_data['by_type'].copy(),
            'health_check_failures': self._monitoring_data['health_check_failures'],
            'degradation_level': self._degradation_level,
            'active_fallbacks': sum(1 for s in self._states.values() if s.current != s.primary_available)
        }
