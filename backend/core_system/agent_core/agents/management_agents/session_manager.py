"""
Session Manager Agent for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Session Manager Agent
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.2.4: สร้าง Management Agents
"""

import time
from typing import Dict, Any, Optional
import logging

from .base_management_agent import BaseManagementAgent

logger = logging.getLogger(__name__)


class SessionManagerAgent(BaseManagementAgent):
    """
    Session and State Management Agent
    
    Implements:
    - Session lifecycle management
    - State persistence
    - Session timeout handling
    - Session recovery
    """
    
    def __init__(
        self,
        agent_id: str,
        session_timeout_seconds: int = 3600,
        domain_knowledge: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            agent_id=agent_id,
            management_type="session_management",
            domain_knowledge=domain_knowledge
        )
        
        self._session_timeout = session_timeout_seconds
        
        # Session storage
        self._sessions: Dict[str, Dict[str, Any]] = {}
        self._session_counter = 0
        
        # Add session-specific domain knowledge
        self._domain_knowledge.update({
            'session_states': ['active', 'idle', 'expired', 'terminated'],
            'session_types': ['user', 'agent', 'system', 'processing'],
            'persistence_methods': ['memory', 'database', 'file']
        })
        
        # Set alert thresholds
        self.set_alert_threshold('active_sessions', 1000, 'warning')
        self.set_alert_threshold('expired_sessions', 10, 'warning')
        
        logger.info(f"SessionManagerAgent '{agent_id}' initialized with timeout {session_timeout_seconds}s")
    
    async def create_session(
        self,
        session_type: str,
        user_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Create a new session
        
        Args:
            session_type: Type of session
            user_id: Optional user ID
            metadata: Optional session metadata
        
        Returns:
            Session ID
        """
        session_id = f"session_{self._session_counter}_{int(time.time())}"
        self._session_counter += 1
        
        session = {
            'session_id': session_id,
            'session_type': session_type,
            'user_id': user_id,
            'state': 'active',
            'created_at': time.time(),
            'last_accessed': time.time(),
            'metadata': metadata or {},
            'data': {}
        }
        
        self._sessions[session_id] = session
        
        logger.info(f"Created session '{session_id}' of type '{session_type}'")
        
        return session_id
    
    async def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Get session by ID
        
        Args:
            session_id: Session identifier
        
        Returns:
            Session data or None if not found
        """
        session = self._sessions.get(session_id)
        
        if session:
            # Update last accessed time
            session['last_accessed'] = time.time()
            return session.copy()
        
        return None
    
    async def update_session_data(self, session_id: str, data: Dict[str, Any]) -> bool:
        """
        Update session data
        
        Args:
            session_id: Session identifier
            data: Data to update
        
        Returns:
            True if update successful
        """
        session = self._sessions.get(session_id)
        
        if session:
            session['data'].update(data)
            session['last_accessed'] = time.time()
            logger.debug(f"Updated data for session '{session_id}'")
            return True
        
        return False
    
    async def terminate_session(self, session_id: str) -> bool:
        """
        Terminate a session
        
        Args:
            session_id: Session identifier
        
        Returns:
            True if termination successful
        """
        session = self._sessions.get(session_id)
        
        if session:
            session['state'] = 'terminated'
            session['terminated_at'] = time.time()
            logger.info(f"Terminated session '{session_id}'")
            return True
        
        return False
    
    async def monitor(self, metrics: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Monitor sessions
        
        Args:
            metrics: Optional metrics to include
        
        Returns:
            Monitoring results
        """
        # Check for expired sessions
        self._check_expired_sessions()
        
        # Prepare session metrics
        session_metrics = {
            'total_sessions': len(self._sessions),
            'active_sessions': len([s for s in self._sessions.values() if s['state'] == 'active']),
            'idle_sessions': len([s for s in self._sessions.values() if s['state'] == 'idle']),
            'expired_sessions': len([s for s in self._sessions.values() if s['state'] == 'expired']),
            'terminated_sessions': len([s for s in self._sessions.values() if s['state'] == 'terminated'])
        }
        
        if metrics:
            session_metrics.update(metrics)
        
        return await super().monitor(session_metrics)
    
    def _check_expired_sessions(self) -> None:
        """Check for and mark expired sessions"""
        current_time = time.time()
        
        for session_id, session in self._sessions.items():
            if session['state'] == 'active':
                last_accessed = session['last_accessed']
                if current_time - last_accessed > self._session_timeout:
                    session['state'] = 'expired'
                    session['expired_at'] = current_time
                    logger.warning(f"Session '{session_id}' expired")
    
    def _generate_optimization_plan(self, current_state: Dict[str, Any]) -> Dict[str, Any]:
        """Generate session optimization plan"""
        optimizations = []
        
        # Clean up expired sessions
        expired_count = current_state.get('expired_sessions', 0)
        if expired_count > 0:
            optimizations.append({
                'action': 'cleanup_expired_sessions',
                'count': expired_count,
                'expected_improvement': 'reduced_memory_usage'
            })
        
        # Archive old sessions
        total_sessions = current_state.get('total_sessions', 0)
        if total_sessions > 500:
            optimizations.append({
                'action': 'archive_old_sessions',
                'count': total_sessions - 500,
                'expected_improvement': 'improved_performance'
            })
        
        return {
            'optimizations': optimizations,
            'expected_improvement': len(optimizations) * 0.1
        }
    
    async def _apply_optimizations(self, optimization_plan: Dict[str, Any]) -> Dict[str, Any]:
        """Apply session optimizations"""
        applied = []
        
        for optimization in optimization_plan.get('optimizations', []):
            action = optimization.get('action')
            
            if action == 'cleanup_expired_sessions':
                count = self._cleanup_expired_sessions()
                applied.append({
                    'action': action,
                    'result': f'cleaned up {count} expired sessions'
                })
            
            elif action == 'archive_old_sessions':
                count = self._archive_old_sessions()
                applied.append({
                    'action': action,
                    'result': f'archived {count} old sessions'
                })
        
        return {
            'applied': True,
            'improvements': applied
        }
    
    def _cleanup_expired_sessions(self) -> int:
        """Clean up expired sessions"""
        expired_ids = [
            session_id for session_id, session in self._sessions.items()
            if session['state'] == 'expired'
        ]
        
        for session_id in expired_ids:
            del self._sessions[session_id]
        
        logger.info(f"Cleaned up {len(expired_ids)} expired sessions")
        
        return len(expired_ids)
    
    def _archive_old_sessions(self) -> int:
        """Archive old sessions"""
        current_time = time.time()
        old_threshold = 86400  # 24 hours
        
        old_ids = [
            session_id for session_id, session in self._sessions.items()
            if current_time - session['created_at'] > old_threshold
        ]
        
        for session_id in old_ids:
            # In real implementation, archive to persistent storage
            del self._sessions[session_id]
        
        logger.info(f"Archived {len(old_ids)} old sessions")
        
        return len(old_ids)
    
    def get_session_statistics(self) -> Dict[str, Any]:
        """Get session statistics"""
        current_time = time.time()
        
        total_sessions = len(self._sessions)
        active_sessions = len([s for s in self._sessions.values() if s['state'] == 'active'])
        
        # Calculate average session age
        if total_sessions > 0:
            avg_age = sum(current_time - s['created_at'] for s in self._sessions.values()) / total_sessions
        else:
            avg_age = 0
        
        return {
            'total_sessions': total_sessions,
            'active_sessions': active_sessions,
            'average_session_age': avg_age,
            'session_counter': self._session_counter
        }
