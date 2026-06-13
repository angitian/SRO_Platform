"""
Queue Configuration for Phase 3 - Intelligent Request Queue System

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Configuration Management
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.1.3: สร้าง Configuration Management
"""

import os
import yaml
from typing import Dict, Any, Optional
from dataclasses import dataclass, field
import logging

logger = logging.getLogger(__name__)


@dataclass
class TPMConfig:
    """TPM configuration"""
    target_percentage: float = 0.8
    max_tpm: int = 4000000
    target_tpm: int = 3200000
    sliding_window_seconds: int = 60
    predictive_throttling_enabled: bool = True
    trend_analysis_window: int = 10


@dataclass
class SlidingWindowConfig:
    """Sliding window configuration"""
    window_size_seconds: int = 60
    max_windows_tracked: int = 60
    cleanup_interval_seconds: int = 300


@dataclass
class CircuitBreakerConfig:
    """Circuit breaker configuration"""
    failure_threshold: int = 5
    recovery_timeout_seconds: int = 60
    success_threshold: int = 2
    timeout_seconds: float = 10.0
    fallback_strategy: str = "QUEUE"
    half_open_max_calls: int = 3


@dataclass
class PrioritySchedulingConfig:
    """Priority scheduling configuration"""
    max_concurrent_tasks: int = 10
    deadline_boost_threshold_seconds: int = 30
    deadline_warning_threshold_seconds: int = 60
    resource_check_interval_seconds: int = 5
    cpu_threshold_percent: float = 80.0
    memory_threshold_percent: float = 80.0
    priority_weights: Dict[str, int] = field(default_factory=lambda: {
        "CRITICAL": 0,
        "HIGH": 1,
        "MEDIUM": 2,
        "LOW": 3,
        "BACKGROUND": 4
    })


@dataclass
class QueueConfig:
    """Queue configuration"""
    max_queue_size: int = 100
    overflow_strategy: str = "reject"
    enable_analytics: bool = True
    analytics_window_seconds: int = 60
    enable_monitoring: bool = True
    monitoring_interval_seconds: int = 5


@dataclass
class RequestQueueConfig:
    """Request queue configuration"""
    max_retries: int = 3
    retry_backoff_base_seconds: int = 2
    max_backoff_seconds: int = 30
    timeout_seconds: int = 30


@dataclass
class HotReloadConfig:
    """Hot reload configuration"""
    enabled: bool = True
    check_interval_seconds: int = 30
    reload_on_change: bool = True
    notify_on_reload: bool = True


@dataclass
class MonitoringConfig:
    """Monitoring configuration"""
    enabled: bool = True
    metrics_export_interval_seconds: int = 10
    log_analytics: bool = True
    export_prometheus: bool = False
    prometheus_port: int = 9090


@dataclass
class OptimizationConfig:
    """Optimization configuration"""
    auto_tune_enabled: bool = False
    tuning_interval_seconds: int = 300
    ab_testing_enabled: bool = False
    recommendation_system_enabled: bool = False


class QueueConfigManager:
    """
    Queue Configuration Manager
    
    Implements:
    - Dynamic configuration loading
    - Environment-specific settings
    - Configuration validation
    - Hot-reload capabilities
    """
    
    def __init__(self, config_path: Optional[str] = None, environment: str = "production"):
        self._environment = environment
        self._config_path = config_path or self._find_config_file()
        self._config: Dict[str, Any] = {}
        self._last_modified = 0.0
        
        # Load configuration
        self.load()
        
        logger.info(f"QueueConfigManager initialized with environment: {environment}")
    
    def _find_config_file(self) -> str:
        """Find the configuration file"""
        # Try multiple locations
        possible_paths = [
            "config/system.yaml",
            "../config/system.yaml",
            "../../config/system.yaml",
            "/app/config/system.yaml"
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                return path
        
        # Default to relative path
        return "config/system.yaml"
    
    def load(self) -> None:
        """Load configuration from file"""
        try:
            if os.path.exists(self._config_path):
                with open(self._config_path, 'r') as f:
                    self._config = yaml.safe_load(f)
                
                # Get file modification time
                self._last_modified = os.path.getmtime(self._config_path)
                
                logger.info(f"Configuration loaded from {self._config_path}")
            else:
                logger.warning(f"Configuration file not found: {self._config_path}, using defaults")
                self._config = {}
        
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            self._config = {}
    
    def reload(self) -> bool:
        """
        Reload configuration if file has changed
        
        Returns:
            True if configuration was reloaded
        """
        try:
            if os.path.exists(self._config_path):
                current_modified = os.path.getmtime(self._config_path)
                
                if current_modified > self._last_modified:
                    self.load()
                    logger.info("Configuration reloaded due to file change")
                    return True
        
        except Exception as e:
            logger.error(f"Error checking for configuration changes: {e}")
        
        return False
    
    def get_tpm_config(self) -> TPMConfig:
        """Get TPM configuration"""
        config = self._config.get('tpm', {})
        env_config = self._config.get('environments', {}).get(self._environment, {}).get('tpm', {})
        
        # Merge environment-specific config
        merged = {**config, **env_config}
        
        return TPMConfig(
            target_percentage=merged.get('target_percentage', 0.8),
            max_tpm=merged.get('max_tpm', 4000000),
            target_tpm=merged.get('target_tpm', 3200000),
            sliding_window_seconds=merged.get('sliding_window_seconds', 60),
            predictive_throttling_enabled=merged.get('predictive_throttling_enabled', True),
            trend_analysis_window=merged.get('trend_analysis_window', 10)
        )
    
    def get_sliding_window_config(self) -> SlidingWindowConfig:
        """Get sliding window configuration"""
        config = self._config.get('sliding_window', {})
        
        return SlidingWindowConfig(
            window_size_seconds=config.get('window_size_seconds', 60),
            max_windows_tracked=config.get('max_windows_tracked', 60),
            cleanup_interval_seconds=config.get('cleanup_interval_seconds', 300)
        )
    
    def get_circuit_breaker_config(self) -> CircuitBreakerConfig:
        """Get circuit breaker configuration"""
        config = self._config.get('circuit_breaker', {})
        env_config = self._config.get('environments', {}).get(self._environment, {}).get('circuit_breaker', {})
        
        # Merge environment-specific config
        merged = {**config, **env_config}
        
        return CircuitBreakerConfig(
            failure_threshold=merged.get('failure_threshold', 5),
            recovery_timeout_seconds=merged.get('recovery_timeout_seconds', 60),
            success_threshold=merged.get('success_threshold', 2),
            timeout_seconds=merged.get('timeout_seconds', 10.0),
            fallback_strategy=merged.get('fallback_strategy', 'QUEUE'),
            half_open_max_calls=merged.get('half_open_max_calls', 3)
        )
    
    def get_priority_scheduling_config(self) -> PrioritySchedulingConfig:
        """Get priority scheduling configuration"""
        config = self._config.get('priority_scheduling', {})
        
        return PrioritySchedulingConfig(
            max_concurrent_tasks=config.get('max_concurrent_tasks', 10),
            deadline_boost_threshold_seconds=config.get('deadline_boost_threshold_seconds', 30),
            deadline_warning_threshold_seconds=config.get('deadline_warning_threshold_seconds', 60),
            resource_check_interval_seconds=config.get('resource_check_interval_seconds', 5),
            cpu_threshold_percent=config.get('cpu_threshold_percent', 80.0),
            memory_threshold_percent=config.get('memory_threshold_percent', 80.0),
            priority_weights=config.get('priority_weights', {
                "CRITICAL": 0,
                "HIGH": 1,
                "MEDIUM": 2,
                "LOW": 3,
                "BACKGROUND": 4
            })
        )
    
    def get_queue_config(self) -> QueueConfig:
        """Get queue configuration"""
        config = self._config.get('queue', {})
        env_config = self._config.get('environments', {}).get(self._environment, {}).get('queue', {})
        
        # Merge environment-specific config
        merged = {**config, **env_config}
        
        return QueueConfig(
            max_queue_size=merged.get('max_queue_size', 100),
            overflow_strategy=merged.get('overflow_strategy', 'reject'),
            enable_analytics=merged.get('enable_analytics', True),
            analytics_window_seconds=merged.get('analytics_window_seconds', 60),
            enable_monitoring=merged.get('enable_monitoring', True),
            monitoring_interval_seconds=merged.get('monitoring_interval_seconds', 5)
        )
    
    def get_request_queue_config(self) -> RequestQueueConfig:
        """Get request queue configuration"""
        config = self._config.get('request_queue', {})
        
        return RequestQueueConfig(
            max_retries=config.get('max_retries', 3),
            retry_backoff_base_seconds=config.get('retry_backoff_base_seconds', 2),
            max_backoff_seconds=config.get('max_backoff_seconds', 30),
            timeout_seconds=config.get('timeout_seconds', 30)
        )
    
    def get_hot_reload_config(self) -> HotReloadConfig:
        """Get hot reload configuration"""
        config = self._config.get('hot_reload', {})
        
        return HotReloadConfig(
            enabled=config.get('enabled', True),
            check_interval_seconds=config.get('check_interval_seconds', 30),
            reload_on_change=config.get('reload_on_change', True),
            notify_on_reload=config.get('notify_on_reload', True)
        )
    
    def get_monitoring_config(self) -> MonitoringConfig:
        """Get monitoring configuration"""
        config = self._config.get('monitoring', {})
        
        return MonitoringConfig(
            enabled=config.get('enabled', True),
            metrics_export_interval_seconds=config.get('metrics_export_interval_seconds', 10),
            log_analytics=config.get('log_analytics', True),
            export_prometheus=config.get('export_prometheus', False),
            prometheus_port=config.get('prometheus_port', 9090)
        )
    
    def get_optimization_config(self) -> OptimizationConfig:
        """Get optimization configuration"""
        config = self._config.get('optimization', {})
        
        return OptimizationConfig(
            auto_tune_enabled=config.get('auto_tune_enabled', False),
            tuning_interval_seconds=config.get('tuning_interval_seconds', 300),
            ab_testing_enabled=config.get('ab_testing_enabled', False),
            recommendation_system_enabled=config.get('recommendation_system_enabled', False)
        )
    
    def validate(self) -> bool:
        """
        Validate configuration
        
        Returns:
            True if configuration is valid
        """
        try:
            # Validate TPM configuration
            tpm_config = self.get_tpm_config()
            assert 0 < tpm_config.target_percentage <= 1.0, "TPM target percentage must be between 0 and 1"
            assert tpm_config.max_tpm > 0, "Max TPM must be positive"
            assert tpm_config.target_tpm > 0, "Target TPM must be positive"
            
            # Validate circuit breaker configuration
            cb_config = self.get_circuit_breaker_config()
            assert cb_config.failure_threshold > 0, "Failure threshold must be positive"
            assert cb_config.recovery_timeout_seconds > 0, "Recovery timeout must be positive"
            assert cb_config.success_threshold > 0, "Success threshold must be positive"
            
            # Validate queue configuration
            queue_config = self.get_queue_config()
            assert queue_config.max_queue_size > 0, "Max queue size must be positive"
            assert queue_config.overflow_strategy in ['reject', 'oldest', 'lowest_priority'], \
                "Invalid overflow strategy"
            
            # Validate priority scheduling configuration
            ps_config = self.get_priority_scheduling_config()
            assert ps_config.max_concurrent_tasks > 0, "Max concurrent tasks must be positive"
            assert 0 <= ps_config.cpu_threshold_percent <= 100, "CPU threshold must be between 0 and 100"
            assert 0 <= ps_config.memory_threshold_percent <= 100, "Memory threshold must be between 0 and 100"
            
            logger.info("Configuration validation passed")
            return True
        
        except AssertionError as e:
            logger.error(f"Configuration validation failed: {e}")
            return False
        except Exception as e:
            logger.error(f"Error validating configuration: {e}")
            return False
    
    def get_environment(self) -> str:
        """Get current environment"""
        return self._environment
    
    def set_environment(self, environment: str) -> None:
        """
        Set environment
        
        Args:
            environment: Environment name (development, testing, production)
        """
        self._environment = environment
        logger.info(f"Environment set to: {environment}")
    
    def get_all_config(self) -> Dict[str, Any]:
        """Get all configuration"""
        return {
            'environment': self._environment,
            'tpm': self.get_tpm_config().__dict__,
            'sliding_window': self.get_sliding_window_config().__dict__,
            'circuit_breaker': self.get_circuit_breaker_config().__dict__,
            'priority_scheduling': self.get_priority_scheduling_config().__dict__,
            'queue': self.get_queue_config().__dict__,
            'request_queue': self.get_request_queue_config().__dict__,
            'hot_reload': self.get_hot_reload_config().__dict__,
            'monitoring': self.get_monitoring_config().__dict__,
            'optimization': self.get_optimization_config().__dict__
        }
