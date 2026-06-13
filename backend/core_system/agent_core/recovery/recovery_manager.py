"""
Recovery Manager for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Recovery Manager
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.6.2: สร้าง Recovery Strategies
"""

import time
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class RecoveryTimeframe(Enum):
    """Recovery timeframe categories"""
    IMMEDIATE = "immediate"  # < 1 minute
    SHORT_TERM = "short_term"  # 1-15 minutes
    MEDIUM_TERM = "medium_term"  # 15-60 minutes
    LONG_TERM = "long_term"  # > 60 minutes


@dataclass
class RecoveryStrategy:
    """Recovery strategy definition"""
    strategy_id: str
    name: str
    timeframe: RecoveryTimeframe
    action: Callable
    priority: int = 0
    enabled: bool = True


@dataclass
class RecoveryAction:
    """Recovery action record"""
    action_id: str
    strategy_id: str
    timestamp: float
    success: bool
    duration: float
    metadata: Dict[str, Any]


class RecoveryManager:
    """
    Recovery Manager for handling system recovery
    
    Implements:
    - Immediate recovery strategies
    - Short-term recovery
    - Medium-term recovery
    - Long-term recovery
    """
    
    def __init__(self, manager_id: str):
        self._manager_id = manager_id
        
        # Recovery strategies registry
        self._strategies: Dict[str, RecoveryStrategy] = {}
        
        # Recovery action history
        self._action_history: List[RecoveryAction] = []
        
        # Active recoveries
        self._active_recoveries: Dict[str, Dict[str, Any]] = {}
        
        # Recovery statistics
        self._statistics = {
            'total_actions': 0,
            'successful_actions': 0,
            'failed_actions': 0,
            'by_timeframe': {t.value: 0 for t in RecoveryTimeframe}
        }
        
        # Initialize default strategies
        self._initialize_default_strategies()
        
        logger.info(f"RecoveryManager '{manager_id}' initialized")
    
    def get_manager_id(self) -> str:
        """Get manager ID"""
        return self._manager_id
    
    def _initialize_default_strategies(self) -> None:
        """Initialize default recovery strategies"""
        default_strategies = [
            RecoveryStrategy(
                strategy_id="immediate_429",
                name="Immediate 429 Recovery",
                timeframe=RecoveryTimeframe.IMMEDIATE,
                action=lambda ctx: self._immediate_429_recovery(ctx),
                priority=1,
                enabled=True
            ),
            RecoveryStrategy(
                strategy_id="short_term_circuit_breaker",
                name="Short-term Circuit Breaker Reset",
                timeframe=RecoveryTimeframe.SHORT_TERM,
                action=lambda ctx: self._short_term_circuit_breaker_recovery(ctx),
                priority=2,
                enabled=True
            ),
            RecoveryStrategy(
                strategy_id="medium_term_queue_drain",
                name="Medium-term Queue Drain",
                timeframe=RecoveryTimeframe.MEDIUM_TERM,
                action=lambda ctx: self._medium_term_queue_recovery(ctx),
                priority=3,
                enabled=True
            ),
            RecoveryStrategy(
                strategy_id="long_term_scale_recovery",
                name="Long-term Scale Recovery",
                timeframe=RecoveryTimeframe.LONG_TERM,
                action=lambda ctx: self._long_term_scale_recovery(ctx),
                priority=4,
                enabled=True
            )
        ]
        
        for strategy in default_strategies:
            self._strategies[strategy.strategy_id] = strategy
    
    def _immediate_429_recovery(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Immediate 429 error recovery"""
        # Simulate immediate recovery action
        logger.info("Executing immediate 429 recovery")
        return {'success': True, 'action': 'rate_limit_adjustment'}
    
    def _short_term_circuit_breaker_recovery(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Short-term circuit breaker recovery"""
        logger.info("Executing short-term circuit breaker recovery")
        return {'success': True, 'action': 'circuit_breaker_reset'}
    
    def _medium_term_queue_recovery(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Medium-term queue recovery"""
        logger.info("Executing medium-term queue recovery")
        return {'success': True, 'action': 'queue_drain'}
    
    def _long_term_scale_recovery(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Long-term scale recovery"""
        logger.info("Executing long-term scale recovery")
        return {'success': True, 'action': 'scale_resources'}
    
    def register_strategy(self, strategy: RecoveryStrategy) -> None:
        """
        Register a recovery strategy
        
        Args:
            strategy: Strategy to register
        """
        self._strategies[strategy.strategy_id] = strategy
        logger.debug(f"Registered recovery strategy '{strategy.strategy_id}'")
    
    def unregister_strategy(self, strategy_id: str) -> bool:
        """
        Unregister a recovery strategy
        
        Args:
            strategy_id: Strategy identifier
        
        Returns:
            True if strategy was unregistered
        """
        if strategy_id in self._strategies:
            del self._strategies[strategy_id]
            logger.debug(f"Unregistered recovery strategy '{strategy_id}'")
            return True
        return False
    
    async def execute_recovery(
        self,
        strategy_id: str,
        context: Dict[str, Any]
    ) -> RecoveryAction:
        """
        Execute a recovery strategy
        
        Args:
            strategy_id: Strategy identifier
            context: Recovery context
        
        Returns:
            Recovery action record
        """
        strategy = self._strategies.get(strategy_id)
        
        if not strategy:
            return RecoveryAction(
                action_id=f"action_{int(time.time())}",
                strategy_id=strategy_id,
                timestamp=time.time(),
                success=False,
                duration=0.0,
                metadata={'error': 'Strategy not found'}
            )
        
        if not strategy.enabled:
            return RecoveryAction(
                action_id=f"action_{int(time.time())}",
                strategy_id=strategy_id,
                timestamp=time.time(),
                success=False,
                duration=0.0,
                metadata={'error': 'Strategy disabled'}
            )
        
        start_time = time.time()
        
        try:
            result = strategy.action(context)
            success = result.get('success', False)
        except Exception as e:
            logger.error(f"Recovery strategy error: {str(e)}")
            result = {'error': str(e)}
            success = False
        
        duration = time.time() - start_time
        
        # Create action record
        action = RecoveryAction(
            action_id=f"action_{int(time.time())}",
            strategy_id=strategy_id,
            timestamp=time.time(),
            success=success,
            duration=duration,
            metadata=result
        )
        
        # Store in history
        self._action_history.append(action)
        
        # Update statistics
        self._statistics['total_actions'] += 1
        self._statistics['by_timeframe'][strategy.timeframe.value] += 1
        if success:
            self._statistics['successful_actions'] += 1
        else:
            self._statistics['failed_actions'] += 1
        
        # Track active recovery
        if success:
            self._active_recoveries[action.action_id] = {
                'strategy_id': strategy_id,
                'start_time': time.time(),
                'context': context
            }
        
        logger.info(f"Executed recovery '{strategy_id}': success={success}, duration={duration:.2f}s")
        
        return action
    
    async def execute_recovery_by_timeframe(
        self,
        timeframe: RecoveryTimeframe,
        context: Dict[str, Any]
    ) -> List[RecoveryAction]:
        """
        Execute all recovery strategies for a timeframe
        
        Args:
            timeframe: Recovery timeframe
            context: Recovery context
        
        Returns:
            List of recovery actions
        """
        actions = []
        
        # Get strategies for timeframe
        timeframe_strategies = [
            s for s in self._strategies.values()
            if s.timeframe == timeframe and s.enabled
        ]
        
        # Sort by priority
        timeframe_strategies.sort(key=lambda s: s.priority)
        
        # Execute each strategy
        for strategy in timeframe_strategies:
            action = await self.execute_recovery(strategy.strategy_id, context)
            actions.append(action)
        
        return actions
    
    def get_strategy(self, strategy_id: str) -> Optional[RecoveryStrategy]:
        """
        Get a strategy by ID
        
        Args:
            strategy_id: Strategy identifier
        
        Returns:
            Strategy or None if not found
        """
        return self._strategies.get(strategy_id)
    
    def get_all_strategies(self) -> List[RecoveryStrategy]:
        """Get all registered strategies"""
        return list(self._strategies.values())
    
    def get_strategies_by_timeframe(self, timeframe: RecoveryTimeframe) -> List[RecoveryStrategy]:
        """
        Get strategies by timeframe
        
        Args:
            timeframe: Recovery timeframe
        
        Returns:
            List of strategies
        """
        return [s for s in self._strategies.values() if s.timeframe == timeframe]
    
    def enable_strategy(self, strategy_id: str) -> bool:
        """
        Enable a strategy
        
        Args:
            strategy_id: Strategy identifier
        
        Returns:
            True if strategy was enabled
        """
        if strategy_id in self._strategies:
            self._strategies[strategy_id].enabled = True
            logger.debug(f"Enabled recovery strategy '{strategy_id}'")
            return True
        return False
    
    def disable_strategy(self, strategy_id: str) -> bool:
        """
        Disable a strategy
        
        Args:
            strategy_id: Strategy identifier
        
        Returns:
            True if strategy was disabled
        """
        if strategy_id in self._strategies:
            self._strategies[strategy_id].enabled = False
            logger.debug(f"Disabled recovery strategy '{strategy_id}'")
            return True
        return False
    
    def get_action_history(self, limit: int = 100) -> List[RecoveryAction]:
        """
        Get recovery action history
        
        Args:
            limit: Maximum number of entries
        
        Returns:
            Action history
        """
        return self._action_history[-limit:]
    
    def get_active_recoveries(self) -> Dict[str, Dict[str, Any]]:
        """Get active recoveries"""
        return self._active_recoveries.copy()
    
    def complete_recovery(self, action_id: str) -> bool:
        """
        Mark a recovery as complete
        
        Args:
            action_id: Action identifier
        
        Returns:
            True if recovery was completed
        """
        if action_id in self._active_recoveries:
            del self._active_recoveries[action_id]
            logger.info(f"Completed recovery '{action_id}'")
            return True
        return False
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get recovery statistics"""
        total = self._statistics['total_actions']
        
        if total == 0:
            return {
                'total_actions': 0,
                'success_rate': 0.0,
                'by_timeframe': self._statistics['by_timeframe'].copy()
            }
        
        return {
            'total_actions': total,
            'successful_actions': self._statistics['successful_actions'],
            'failed_actions': self._statistics['failed_actions'],
            'success_rate': self._statistics['successful_actions'] / total,
            'by_timeframe': self._statistics['by_timeframe'].copy(),
            'active_recoveries': len(self._active_recoveries)
        }
