"""
Mitigation Engine for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Mitigation Engine
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.5.2: สร้าง Risk Analysis System
"""

import time
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class MitigationAction(Enum):
    """Mitigation action types"""
    THROTTLE = "throttle"
    CACHE = "cache"
    RETRY = "retry"
    SCALE = "scale"
    ALERT = "alert"
    NONE = "none"


@dataclass
class MitigationStrategy:
    """Mitigation strategy definition"""
    strategy_id: str
    action: MitigationAction
    priority: int
    conditions: Dict[str, Any]
    parameters: Dict[str, Any]
    auto_execute: bool = True


@dataclass
class MitigationResult:
    """Mitigation execution result"""
    strategy_id: str
    action: MitigationAction
    success: bool
    message: str
    timestamp: float


class MitigationEngine:
    """
    Mitigation Engine for risk management
    
    Implements:
    - Automatic mitigation
    - Preventive measures
    - Recovery strategies
    - Risk learning
    """
    
    def __init__(self, engine_id: str):
        self._engine_id = engine_id
        
        # Mitigation strategies registry
        self._strategies: Dict[str, MitigationStrategy] = {}
        
        # Mitigation history
        self._mitigation_history: List[MitigationResult] = []
        
        # Learning data
        self._learning_data: Dict[str, Dict[str, Any]] = {}
        
        # Current active mitigations
        self._active_mitigations: Dict[str, MitigationResult] = {}
        
        # Initialize default strategies
        self._initialize_default_strategies()
        
        logger.info(f"MitigationEngine '{engine_id}' initialized")
    
    def get_engine_id(self) -> str:
        """Get engine ID"""
        return self._engine_id
    
    def _initialize_default_strategies(self) -> None:
        """Initialize default mitigation strategies"""
        default_strategies = [
            MitigationStrategy(
                strategy_id="throttle_high",
                action=MitigationAction.THROTTLE,
                priority=1,
                conditions={'risk_level': 'critical', 'prediction_429': True},
                parameters={'reduction_factor': 0.5},
                auto_execute=True
            ),
            MitigationStrategy(
                strategy_id="throttle_medium",
                action=MitigationAction.THROTTLE,
                priority=2,
                conditions={'risk_level': 'high'},
                parameters={'reduction_factor': 0.7},
                auto_execute=True
            ),
            MitigationStrategy(
                strategy_id="enable_cache",
                action=MitigationAction.CACHE,
                priority=3,
                conditions={'risk_level': 'medium'},
                parameters={'cache_ttl': 300},
                auto_execute=True
            ),
            MitigationStrategy(
                strategy_id="implement_retry",
                action=MitigationAction.RETRY,
                priority=4,
                conditions={'error_rate': 0.1},
                parameters={'max_retries': 3, 'backoff': 2},
                auto_execute=True
            ),
            MitigationStrategy(
                strategy_id="scale_resources",
                action=MitigationAction.SCALE,
                priority=5,
                conditions={'risk_level': 'critical', 'duration': 300},
                parameters={'scale_factor': 1.5},
                auto_execute=False
            ),
            MitigationStrategy(
                strategy_id="alert_admin",
                action=MitigationAction.ALERT,
                priority=6,
                conditions={'risk_level': 'critical'},
                parameters={'alert_channel': 'email'},
                auto_execute=True
            )
        ]
        
        for strategy in default_strategies:
            self.register_strategy(strategy)
    
    def register_strategy(self, strategy: MitigationStrategy) -> None:
        """
        Register a mitigation strategy
        
        Args:
            strategy: Strategy to register
        """
        self._strategies[strategy.strategy_id] = strategy
        logger.debug(f"Registered mitigation strategy '{strategy.strategy_id}'")
    
    def unregister_strategy(self, strategy_id: str) -> bool:
        """
        Unregister a mitigation strategy
        
        Args:
            strategy_id: Strategy identifier
        
        Returns:
            True if strategy was unregistered
        """
        if strategy_id in self._strategies:
            del self._strategies[strategy_id]
            logger.debug(f"Unregistered mitigation strategy '{strategy_id}'")
            return True
        return False
    
    def evaluate_mitigations(self, risk_assessment: Dict[str, Any]) -> List[MitigationStrategy]:
        """
        Evaluate which mitigations should be applied based on risk assessment
        
        Args:
            risk_assessment: Risk assessment data
        
        Returns:
            List of applicable strategies
        """
        applicable = []
        
        for strategy_id, strategy in self._strategies.items():
            if self._check_conditions(strategy.conditions, risk_assessment):
                applicable.append(strategy)
        
        # Sort by priority
        applicable.sort(key=lambda s: s.priority)
        
        return applicable
    
    def _check_conditions(self, conditions: Dict[str, Any], data: Dict[str, Any]) -> bool:
        """
        Check if conditions are met
        
        Args:
            conditions: Conditions to check
            data: Data to check against
        
        Returns:
            True if all conditions are met
        """
        for key, expected_value in conditions.items():
            actual_value = data.get(key)
            
            if actual_value is None:
                return False
            
            if isinstance(expected_value, (int, float)):
                if not (actual_value >= expected_value):
                    return False
            elif isinstance(expected_value, str):
                if actual_value != expected_value:
                    return False
            elif isinstance(expected_value, bool):
                if actual_value != expected_value:
                    return False
        
        return True
    
    async def execute_mitigation(self, strategy: MitigationStrategy) -> MitigationResult:
        """
        Execute a mitigation strategy
        
        Args:
            strategy: Strategy to execute
        
        Returns:
            Mitigation result
        """
        logger.info(f"Executing mitigation strategy '{strategy.strategy_id}': {strategy.action.value}")
        
        try:
            # Execute based on action type
            if strategy.action == MitigationAction.THROTTLE:
                result = await self._execute_throttle(strategy)
            elif strategy.action == MitigationAction.CACHE:
                result = await self._execute_cache(strategy)
            elif strategy.action == MitigationAction.RETRY:
                result = await self._execute_retry(strategy)
            elif strategy.action == MitigationAction.SCALE:
                result = await self._execute_scale(strategy)
            elif strategy.action == MitigationAction.ALERT:
                result = await self._execute_alert(strategy)
            else:
                result = MitigationResult(
                    strategy_id=strategy.strategy_id,
                    action=strategy.action,
                    success=False,
                    message="Unknown action type",
                    timestamp=time.time()
                )
        except Exception as e:
            result = MitigationResult(
                strategy_id=strategy.strategy_id,
                action=strategy.action,
                success=False,
                message=f"Execution error: {str(e)}",
                timestamp=time.time()
            )
        
        # Store in history
        self._mitigation_history.append(result)
        
        # Update learning data
        self._update_learning(strategy.strategy_id, result.success)
        
        # Track active mitigation
        if result.success:
            self._active_mitigations[strategy.strategy_id] = result
        
        return result
    
    async def _execute_throttle(self, strategy: MitigationStrategy) -> MitigationResult:
        """Execute throttle mitigation"""
        reduction_factor = strategy.parameters.get('reduction_factor', 0.5)
        
        # In real implementation, this would interact with rate limiter
        logger.info(f"Throttling requests by factor {reduction_factor}")
        
        return MitigationResult(
            strategy_id=strategy.strategy_id,
            action=strategy.action,
            success=True,
            message=f"Throttled requests by {reduction_factor * 100}%",
            timestamp=time.time()
        )
    
    async def _execute_cache(self, strategy: MitigationStrategy) -> MitigationResult:
        """Execute cache mitigation"""
        cache_ttl = strategy.parameters.get('cache_ttl', 300)
        
        # In real implementation, this would enable caching
        logger.info(f"Enabled caching with TTL {cache_ttl}s")
        
        return MitigationResult(
            strategy_id=strategy.strategy_id,
            action=strategy.action,
            success=True,
            message=f"Enabled caching with TTL {cache_ttl}s",
            timestamp=time.time()
        )
    
    async def _execute_retry(self, strategy: MitigationStrategy) -> MitigationResult:
        """Execute retry mitigation"""
        max_retries = strategy.parameters.get('max_retries', 3)
        backoff = strategy.parameters.get('backoff', 2)
        
        # In real implementation, this would configure retry logic
        logger.info(f"Configured retry logic: max_retries={max_retries}, backoff={backoff}s")
        
        return MitigationResult(
            strategy_id=strategy.strategy_id,
            action=strategy.action,
            success=True,
            message=f"Configured retry: max={max_retries}, backoff={backoff}s",
            timestamp=time.time()
        )
    
    async def _execute_scale(self, strategy: MitigationStrategy) -> MitigationResult:
        """Execute scale mitigation"""
        scale_factor = strategy.parameters.get('scale_factor', 1.5)
        
        # In real implementation, this would trigger scaling
        logger.info(f"Scaling resources by factor {scale_factor}")
        
        return MitigationResult(
            strategy_id=strategy.strategy_id,
            action=strategy.action,
            success=True,
            message=f"Scaled resources by factor {scale_factor}",
            timestamp=time.time()
        )
    
    async def _execute_alert(self, strategy: MitigationStrategy) -> MitigationResult:
        """Execute alert mitigation"""
        alert_channel = strategy.parameters.get('alert_channel', 'email')
        
        # In real implementation, this would send an alert
        logger.info(f"Sent alert via {alert_channel}")
        
        return MitigationResult(
            strategy_id=strategy.strategy_id,
            action=strategy.action,
            success=True,
            message=f"Sent alert via {alert_channel}",
            timestamp=time.time()
        )
    
    async def auto_mitigate(self, risk_assessment: Dict[str, Any]) -> List[MitigationResult]:
        """
        Automatically execute applicable mitigations
        
        Args:
            risk_assessment: Risk assessment data
        
        Returns:
            List of mitigation results
        """
        applicable = self.evaluate_mitigations(risk_assessment)
        
        results = []
        for strategy in applicable:
            if strategy.auto_execute:
                result = await self.execute_mitigation(strategy)
                results.append(result)
        
        return results
    
    def _update_learning(self, strategy_id: str, success: bool) -> None:
        """
        Update learning data for a strategy
        
        Args:
            strategy_id: Strategy identifier
            success: Whether execution was successful
        """
        if strategy_id not in self._learning_data:
            self._learning_data[strategy_id] = {
                'total_executions': 0,
                'successful_executions': 0,
                'success_rate': 0.0
            }
        
        data = self._learning_data[strategy_id]
        data['total_executions'] += 1
        
        if success:
            data['successful_executions'] += 1
        
        data['success_rate'] = (
            data['successful_executions'] / data['total_executions']
            if data['total_executions'] > 0 else 0.0
        )
        
        logger.debug(f"Updated learning data for '{strategy_id}': success_rate={data['success_rate']:.2f}")
    
    def get_learning_data(self, strategy_id: str) -> Optional[Dict[str, Any]]:
        """
        Get learning data for a strategy
        
        Args:
            strategy_id: Strategy identifier
        
        Returns:
            Learning data or None if not found
        """
        return self._learning_data.get(strategy_id)
    
    def get_all_learning_data(self) -> Dict[str, Dict[str, Any]]:
        """Get learning data for all strategies"""
        return self._learning_data.copy()
    
    def get_mitigation_history(self, limit: int = 100) -> List[MitigationResult]:
        """
        Get mitigation history
        
        Args:
            limit: Maximum number of entries to return
        
        Returns:
            Mitigation history
        """
        return self._mitigation_history[-limit:]
    
    def get_active_mitigations(self) -> Dict[str, MitigationResult]:
        """Get currently active mitigations"""
        return self._active_mitigations.copy()
    
    def deactivate_mitigation(self, strategy_id: str) -> bool:
        """
        Deactivate an active mitigation
        
        Args:
            strategy_id: Strategy identifier
        
        Returns:
            True if mitigation was deactivated
        """
        if strategy_id in self._active_mitigations:
            del self._active_mitigations[strategy_id]
            logger.info(f"Deactivated mitigation '{strategy_id}'")
            return True
        return False
    
    def get_strategy(self, strategy_id: str) -> Optional[MitigationStrategy]:
        """
        Get a strategy by ID
        
        Args:
            strategy_id: Strategy identifier
        
        Returns:
            Strategy or None if not found
        """
        return self._strategies.get(strategy_id)
    
    def get_all_strategies(self) -> List[MitigationStrategy]:
        """Get all registered strategies"""
        return list(self._strategies.values())
