"""
Debate Session for Phase 3 - Enhanced Debate Engine

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Debate Session
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.3.1: สร้าง Recursive Debate Engine
"""

import time
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class SessionState(str, Enum):
    """Session state"""
    INITIALIZING = "INITIALIZING"
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"
    TERMINATED = "TERMINATED"


@dataclass
class Turn:
    """Debate turn data"""
    turn_number: int
    speaker_id: str
    content: str
    timestamp: float = field(default_factory=time.time)
    context: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SessionContext:
    """Session context"""
    topic: str
    participants: List[str]
    goals: List[str]
    metadata: Dict[str, Any] = field(default_factory=dict)
    accumulated_history: List[Turn] = field(default_factory=list)


class DebateSession:
    """
    Debate Session Management
    
    Implements:
    - Session state management
    - Turn-based processing
    - Context accumulation
    - Session persistence
    """
    
    def __init__(
        self,
        session_id: str,
        topic: str,
        participants: List[str],
        goals: Optional[List[str]] = None
    ):
        self._session_id = session_id
        self._state = SessionState.INITIALIZING
        self._created_at = time.time()
        self._updated_at = time.time()
        
        # Session context
        self._context = SessionContext(
            topic=topic,
            participants=participants,
            goals=goals or []
        )
        
        # Turn management
        self._turns: List[Turn] = []
        self._current_turn = 0
        self._turn_counter = 0
        
        # Persistence data
        self._persistence_data: Dict[str, Any] = {}
        
        logger.info(f"DebateSession '{session_id}' created for topic: {topic}")
    
    def get_session_id(self) -> str:
        """Get session ID"""
        return self._session_id
    
    def get_state(self) -> SessionState:
        """Get session state"""
        return self._state
    
    def set_state(self, state: SessionState) -> None:
        """
        Set session state
        
        Args:
            state: New session state
        """
        self._state = state
        self._updated_at = time.time()
        logger.debug(f"Session '{self._session_id}' state changed to {state}")
    
    def get_context(self) -> SessionContext:
        """Get session context"""
        return self._context
    
    def add_participant(self, participant_id: str) -> None:
        """
        Add participant to session
        
        Args:
            participant_id: Participant identifier
        """
        if participant_id not in self._context.participants:
            self._context.participants.append(participant_id)
            self._updated_at = time.time()
            logger.debug(f"Added participant '{participant_id}' to session '{self._session_id}'")
    
    def add_goal(self, goal: str) -> None:
        """
        Add goal to session
        
        Args:
            goal: Goal description
        """
        if goal not in self._context.goals:
            self._context.goals.append(goal)
            self._updated_at = time.time()
            logger.debug(f"Added goal to session '{self._session_id}': {goal}")
    
    async def process_turn(
        self,
        speaker_id: str,
        content: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Process a debate turn
        
        Args:
            speaker_id: Speaker identifier
            content: Turn content
            context: Optional turn context
        
        Returns:
            Turn processing result
        """
        if self._state not in [SessionState.ACTIVE, SessionState.INITIALIZING]:
            return {
                'success': False,
                'error': f'Cannot process turn in state {self._state}'
            }
        
        # Create turn
        turn = Turn(
            turn_number=self._turn_counter,
            speaker_id=speaker_id,
            content=content,
            context=context or {}
        )
        self._turn_counter += 1
        
        # Add to turns
        self._turns.append(turn)
        
        # Accumulate context
        self._accumulate_context(turn)
        
        # Update state
        if self._state == SessionState.INITIALIZING:
            self.set_state(SessionState.ACTIVE)
        
        self._updated_at = time.time()
        
        logger.debug(f"Processed turn {turn.turn_number} by '{speaker_id}' in session '{self._session_id}'")
        
        return {
            'success': True,
            'turn_number': turn.turn_number,
            'speaker_id': speaker_id,
            'session_id': self._session_id
        }
    
    def _accumulate_context(self, turn: Turn) -> None:
        """
        Accumulate context from turn
        
        Args:
            turn: Turn to accumulate
        """
        self._context.accumulated_history.append(turn)
        
        # Keep only last 20 turns for context
        if len(self._context.accumulated_history) > 20:
            self._context.accumulated_history.pop(0)
    
    def get_turn(self, turn_number: int) -> Optional[Turn]:
        """
        Get turn by number
        
        Args:
            turn_number: Turn number
        
        Returns:
            Turn or None if not found
        """
        for turn in self._turns:
            if turn.turn_number == turn_number:
                return turn
        return None
    
    def get_recent_turns(self, count: int = 5) -> List[Turn]:
        """
        Get recent turns
        
        Args:
            count: Number of recent turns to get
        
        Returns:
            List of recent turns
        """
        return self._turns[-count:]
    
    def get_all_turns(self) -> List[Turn]:
        """Get all turns"""
        return self._turns.copy()
    
    def get_turn_count(self) -> int:
        """Get total turn count"""
        return len(self._turns)
    
    def pause_session(self) -> bool:
        """
        Pause session
        
        Returns:
            True if session was paused
        """
        if self._state == SessionState.ACTIVE:
            self.set_state(SessionState.PAUSED)
            return True
        return False
    
    def resume_session(self) -> bool:
        """
        Resume session
        
        Returns:
            True if session was resumed
        """
        if self._state == SessionState.PAUSED:
            self.set_state(SessionState.ACTIVE)
            return True
        return False
    
    def complete_session(self) -> bool:
        """
        Complete session
        
        Returns:
            True if session was completed
        """
        if self._state in [SessionState.ACTIVE, SessionState.PAUSED]:
            self.set_state(SessionState.COMPLETED)
            return True
        return False
    
    def terminate_session(self) -> bool:
        """
        Terminate session
        
        Returns:
            True if session was terminated
        """
        if self._state != SessionState.TERMINATED:
            self.set_state(SessionState.TERMINATED)
            return True
        return False
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert session to dictionary
        
        Returns:
            Session dictionary
        """
        return {
            'session_id': self._session_id,
            'state': self._state.value,
            'created_at': self._created_at,
            'updated_at': self._updated_at,
            'context': {
                'topic': self._context.topic,
                'participants': self._context.participants,
                'goals': self._context.goals,
                'metadata': self._context.metadata
            },
            'turn_count': len(self._turns),
            'recent_turns': [
                {
                    'turn_number': t.turn_number,
                    'speaker_id': t.speaker_id,
                    'content': t.content,
                    'timestamp': t.timestamp
                }
                for t in self.get_recent_turns(5)
            ]
        }
    
    def from_dict(self, data: Dict[str, Any]) -> None:
        """
        Load session from dictionary
        
        Args:
            data: Session dictionary
        """
        self._session_id = data['session_id']
        self._state = SessionState(data['state'])
        self._created_at = data['created_at']
        self._updated_at = data['updated_at']
        
        # Load context
        context_data = data['context']
        self._context = SessionContext(
            topic=context_data['topic'],
            participants=context_data['participants'],
            goals=context_data['goals'],
            metadata=context_data.get('metadata', {})
        )
        
        # Load turns
        self._turn_counter = data['turn_count']
        
        logger.info(f"Loaded session '{self._session_id}' from dictionary")
    
    def save_persistence(self) -> Dict[str, Any]:
        """
        Save session persistence data
        
        Returns:
            Persistence data
        """
        self._persistence_data = {
            'session_data': self.to_dict(),
            'timestamp': time.time()
        }
        return self._persistence_data
    
    def load_persistence(self, persistence_data: Dict[str, Any]) -> bool:
        """
        Load session from persistence data
        
        Args:
            persistence_data: Persistence data to load
        
        Returns:
            True if load successful
        """
        try:
            session_data = persistence_data.get('session_data')
            if session_data:
                self.from_dict(session_data)
                return True
        except Exception as e:
            logger.error(f"Error loading persistence data: {e}")
        
        return False
    
    def get_session_summary(self) -> Dict[str, Any]:
        """Get session summary"""
        return {
            'session_id': self._session_id,
            'state': self._state.value,
            'topic': self._context.topic,
            'participant_count': len(self._context.participants),
            'goal_count': len(self._context.goals),
            'turn_count': len(self._turns),
            'duration': self._updated_at - self._created_at,
            'last_activity': self._updated_at
        }
