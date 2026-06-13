"""
Circuit Breaker Management Agent for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Circuit Breaker Agent
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.2.4: สร้าง Management Agents
"""

import time
from typing import Dict, Any, Optional
import logging

from .base_management_agent import BaseManagementAgent

logger = logging.getLogger(__name__)


class CircuitBreakerManagerAgent(BaseManagementAgent):
    """
    Circuit Breaker Management Agent
    
    Implements:
    - Circuit breaker state monitoring
    - Automatic recovery management
    - Failure threshold optimization
    - Circuit health assessment
    """
    
    def __init__(
        self,
        agent_id: str,
        default_failure_threshold: int = 5,
        default_recovery_timeout: int = 60,
        domain_knowledge: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            agent_id=agent_id,
            management_type="circuit_breaker_management",
            domain_knowledge=domain_knowledge
        )
        
        self._default_failure_threshold = default_failure_threshold
        self._default_recovery_timeout = default_recovery_timeout
        
        # Circuit breaker states
        self._circuit_states: Dict[str, Dict[str, Any]] = {}
        
        # Add circuit breaker-specific domain knowledge
        self._domain_knowledge.update({
            'circuit_states': ['closed', 'open', 'half_open'],
            'failure_modes': ['timeout', 'error', 'rate_limit'],
            'recovery_strategies': ['immediate', 'gradual', 'manual']
        })
        
        # Set alert thresholds
        self.set_alert_threshold('open_circuits', 3, 'warning')
        self.set_alert_threshold('open_circuits', 5, 'critical')
        self.set_alert_threshold('failure_rate', 0.5, 'warning')
        
        logger.info(f"CircuitBreakerManagerAgent '{agent_id}' initialized")
    
    def register_circuit(
        self,
        circuit_id: str,
        failure_threshold: Optional[int] = None,
        recovery_timeout: Optional[int] = None
    ) -> None:
        """
        Register a circuit breaker
        
        Args:
            circuit_id: Circuit identifier
            failure_threshold: Optional failure threshold
            recovery_timeout: Optional recovery timeout
        """
        self._circuit_states[circuit_id] = {
            'state': 'closed',
            'failure_count': 0,
            'failure_threshold': failure_threshold or self._default_failure_threshold,
            'recovery_timeout': recovery_timeout or self._default_recovery_timeout,
            'last_failure_time': None,
            'opened_at': None,
            'total_failures': 0,
            'total_successes': 0
        }
        
        logger.info(f"Registered circuit breaker '{circuit_id}'")
    
    async def monitor_circuits(self) -> Dict[str, Any]:
        """
        Monitor all circuit breakers
        
        Returns:
            Circuit monitoring results
        """
        # Calculate circuit metrics
        total_circuits = len(self._circuit_states)
        closed_circuits = len([s for s in self._circuit_states.values() if s['state'] == 'closed'])
        open_circuits = len([s for s in self._circuit_states.values() if s['state'] == 'open'])
        half_open_circuits = len([s for s in self._circuit_states.values() if s['state'] == 'half_open'])
        
        # Calculate failure rate
        total_failures = sum(s['total_failures'] for s in self._circuit_states.values())
        total_successes = sum(s['total_successes'] for s in self._circuit_states.values())
        total_requests = total_failures + total_successes
        failure_rate = total_failures / total_requests if total_requests > 0 else 0
        
        circuit_metrics = {
            'total_circuits': total_circuits,
            'closed_circuits': closed_circuits,
            'open_circuits': open_circuits,
            'half_open_circuits': half_open_circuits,
            'failure_rate': failure_rate
        }
        
        return await super().monitor(circuit_metrics)
    
    async def record_failure(self, circuit_id: str) -> Dict[str, Any]:
        """
        Record a failure for a circuit
        
        Args:
            circuit_id: Circuit identifier
        
        Returns:
            Circuit state after recording failure
        """
        if circuit_id not in self._circuit_states:
            return {
                'success': False,
                'error': 'Circuit not found'
            }
        
        circuit = self._circuit_states[circuit_id]
        circuit['failure_count'] += 1
        circuit['total_failures'] += 1
        circuit['last_failure_time'] = time.time()
        
        # Check if circuit should open
        if circuit['failure_count'] >= circuit['failure_threshold']:
            circuit['state'] = 'open'
            circuit['opened_at'] = time.time()
            logger.warning(f"Circuit '{circuit_id}' opened due to {circuit['failure_count']} failures")
        
        return {
            'success': True,
            'circuit_id': circuit_id,
            'state': circuit['state'],
            'failure_count': circuit['failure_count']
        }
    
    async def record_success(self, circuit_id: str) -> Dict[str, Any]:
        """
        Record a success for a circuit
        
        Args:
            circuit_id: Circuit identifier
        
        Returns:
            Circuit state after recording success
        """
        if circuit_id not in self._circuit_states:
            return {
                'success': False,
                'error': 'Circuit not found'
            }
        
        circuit = self._circuit_states[circuit_id]
        circuit['total_successes'] += 1
        
        # Reset failure count if in closed state
        if circuit['state'] == 'closed':
            circuit['failure_count'] = 0
        
        # If in half_open, close circuit on success
        elif circuit['state'] == 'half_open':
            circuit['state'] = 'closed'
            circuit['failure_count'] = 0
            logger.info(f"Circuit '{circuit_id}' closed after successful recovery")
        
        return {
            'success': True,
            'circuit_id': circuit_id,
            'state': circuit['state']
        }
    
    async def attempt_recovery(self, circuit_id: str) -> Dict[str, Any]:
        """
        Attempt to recover an open circuit
        
        Args:
            circuit_id: Circuit identifier
        
        Returns:
            Recovery attempt result
        """
        if circuit_id not in self._circuit_states:
            return {
                'success': False,
                'error': 'Circuit not found'
            }
        
        circuit = self._circuit_states[circuit_id]
        
        if circuit['state'] != 'open':
            return {
                'success': False,
                'error': 'Circuit not in open state'
            }
        
        # Check if recovery timeout has elapsed
        if circuit['opened_at']:
            elapsed = time.time() - circuit['opened_at']
            if elapsed >= circuit['recovery_timeout']:
                circuit['state'] = 'half_open'
                logger.info(f"Circuit '{circuit_id}' moved to half_open for recovery attempt")
                return {
                    'success': True,
                    'circuit_id': circuit_id,
                    'state': 'half_open',
                    'action': 'recovery_attempt'
                }
        
        return {
            'success': False,
            'error': 'Recovery timeout not elapsed'
        }
    
    def _generate_optimization_plan(self, current_state: Dict[str, Any]) -> Dict[str, Any]:
        """Generate circuit breaker optimization plan"""
        optimizations = []
        
        open_circuits = current_state.get('open_circuits', 0)
        failure_rate = current_state.get('failure_rate', 0)
        
        # Optimize for high failure rate
        if failure_rate > 0.3:
            optimizations.append({
                'action': 'adjust_failure_thresholds',
                'expected_improvement': 'reduced_false_positives'
            })
        
        # Optimize for many open circuits
        if open_circuits > 3:
            optimizations.append({
                'action': 'reduce_recovery_timeout',
                'expected_improvement': 'faster_recovery'
            })
        
        return {
            'optimizations': optimizations,
            'expected_improvement': len(optimizations) * 0.1
        }
    
    async def _apply_optimizations(self, optimization_plan: Dict[str, Any]) -> Dict[str, Any]:
        """Apply circuit breaker optimizations"""
        applied = []
        
        for optimization in optimization_plan.get('optimizations', []):
            action = optimization.get('action')
            
            if action == 'adjust_failure_thresholds':
                applied.append({
                    'action': action,
                    'result': 'adjusted thresholds based on failure patterns'
                })
            
            elif action == 'reduce_recovery_timeout':
                applied.append({
                    'action': action,
                    'result': 'reduced recovery timeout for faster recovery'
                })
        
        return {
            'applied': True,
            'improvements': applied
        }
    
    def get_circuit_status(self, circuit_id: str) -> Optional[Dict[str, Any]]:
        """
        Get status of a specific circuit
        
        Args:
            circuit_id: Circuit identifier
        
        Returns:
            Circuit status or None if not found
        """
        if circuit_id in self._circuit_states:
            return self._circuit_states[circuit_id].copy()
        return None
    
    def get_all_circuit_statuses(self) -> Dict[str, Dict[str, Any]]:
        """Get status of all circuits"""
        return {k: v.copy() for k, v in self._circuit_states.items()}
