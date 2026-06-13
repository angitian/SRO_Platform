"""
Consensus Builder for Phase 3 - Enhanced Debate Engine

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Consensus Builder
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.3.2: สร้าง Multi-Agent Coordination
"""

import time
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class ConsensusStatus(str, Enum):
    """Consensus status"""
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    ACHIEVED = "ACHIEVED"
    FAILED = "FAILED"
    TIMEOUT = "TIMEOUT"


class VotingMethod(str, Enum):
    """Voting methods"""
    MAJORITY = "MAJORITY"
    UNANIMOUS = "UNANIMOUS"
    WEIGHTED = "WEIGHTED"
    CONSENSUS = "CONSENSUS"


@dataclass
class Vote:
    """Agent vote"""
    agent_id: str
    value: Any
    weight: float = 1.0
    timestamp: float = field(default_factory=time.time)
    reason: Optional[str] = None


@dataclass
class ConsensusSession:
    """Consensus session"""
    session_id: str
    topic: str
    participants: List[str]
    voting_method: VotingMethod
    threshold: float = 0.5
    status: ConsensusStatus = ConsensusStatus.PENDING
    votes: List[Vote] = field(default_factory=list)
    result: Optional[Any] = None
    created_at: float = field(default_factory=time.time)
    completed_at: Optional[float] = None


class ConsensusBuilder:
    """
    Consensus Builder
    
    Implements:
    - Consensus algorithms
    - Voting mechanisms
    - Agreement detection
    - Conflict mediation
    """
    
    def __init__(self, builder_id: str, default_threshold: float = 0.7):
        self._builder_id = builder_id
        self._default_threshold = default_threshold
        
        # Active consensus sessions
        self._active_sessions: Dict[str, ConsensusSession] = {}
        self._session_counter = 0
        
        # Consensus history
        self._consensus_history: List[Dict[str, Any]] = []
        
        # Conflict mediation strategies
        self._mediation_strategies = {
            'priority': self._mediate_by_priority,
            'compromise': self._mediate_by_compromise,
            'voting': self._mediate_by_voting
        }
        
        logger.info(f"ConsensusBuilder '{builder_id}' initialized with threshold {default_threshold}")
    
    def get_builder_id(self) -> str:
        """Get builder ID"""
        return self._builder_id
    
    def initiate_consensus(
        self,
        topic: str,
        participants: List[str],
        voting_method: VotingMethod = VotingMethod.MAJORITY,
        threshold: Optional[float] = None
    ) -> str:
        """
        Initiate a consensus session
        
        Args:
            topic: Consensus topic
            participants: List of participant agent IDs
            voting_method: Voting method to use
            threshold: Optional consensus threshold
        
        Returns:
            Session ID
        """
        session_id = f"consensus_{self._session_counter}_{int(time.time())}"
        self._session_counter += 1
        
        session = ConsensusSession(
            session_id=session_id,
            topic=topic,
            participants=participants,
            voting_method=voting_method,
            threshold=threshold or self._default_threshold
        )
        
        self._active_sessions[session_id] = session
        
        logger.info(f"Initiated consensus session '{session_id}' for topic: {topic}")
        
        return session_id
    
    def submit_vote(self, session_id: str, agent_id: str, value: Any, weight: float = 1.0, reason: Optional[str] = None) -> bool:
        """
        Submit a vote for a consensus session
        
        Args:
            session_id: Session identifier
            agent_id: Voting agent ID
            value: Vote value
            weight: Vote weight
            reason: Optional reason for vote
        
        Returns:
            True if vote was submitted
        """
        session = self._active_sessions.get(session_id)
        if not session:
            return False
        
        if agent_id not in session.participants:
            logger.warning(f"Agent '{agent_id}' not in participants for session '{session_id}'")
            return False
        
        # Create vote
        vote = Vote(
            agent_id=agent_id,
            value=value,
            weight=weight,
            reason=reason
        )
        
        # Add to votes
        session.votes.append(vote)
        
        logger.debug(f"Agent '{agent_id}' submitted vote for session '{session_id}'")
        
        return True
    
    def check_consensus(self, session_id: str) -> Dict[str, Any]:
        """
        Check if consensus has been achieved
        
        Args:
            session_id: Session identifier
        
        Returns:
            Consensus check result
        """
        session = self._active_sessions.get(session_id)
        if not session:
            return {
                'success': False,
                'error': 'Session not found'
            }
        
        # Update status
        session.status = ConsensusStatus.IN_PROGRESS
        
        # Calculate consensus based on voting method
        if session.voting_method == VotingMethod.MAJORITY:
            result = self._calculate_majority_consensus(session)
        elif session.voting_method == VotingMethod.UNANIMOUS:
            result = self._calculate_unanimous_consensus(session)
        elif session.voting_method == VotingMethod.WEIGHTED:
            result = self._calculate_weighted_consensus(session)
        elif session.voting_method == VotingMethod.CONSENSUS:
            result = self._calculate_consensus(session)
        else:
            result = self._calculate_majority_consensus(session)
        
        # Update session if consensus achieved
        if result['achieved']:
            session.status = ConsensusStatus.ACHIEVED
            session.result = result['consensus_value']
            session.completed_at = time.time()
            
            # Add to history
            self._consensus_history.append({
                'session_id': session_id,
                'topic': session.topic,
                'result': result,
                'timestamp': time.time()
            })
        
        return result
    
    def _calculate_majority_consensus(self, session: ConsensusSession) -> Dict[str, Any]:
        """
        Calculate majority consensus
        
        Args:
            session: Consensus session
        
        Returns:
            Consensus result
        """
        if not session.votes:
            return {
                'achieved': False,
                'reason': 'No votes yet'
            }
        
        # Count votes by value
        vote_counts: Dict[Any, int] = {}
        for vote in session.votes:
            value = vote.value
            vote_counts[value] = vote_counts.get(value, 0) + 1
        
        # Find majority
        total_votes = len(session.votes)
        required_votes = total_votes * session.threshold
        
        for value, count in vote_counts.items():
            if count >= required_votes:
                return {
                    'achieved': True,
                    'consensus_value': value,
                    'vote_count': count,
                    'total_votes': total_votes,
                    'percentage': count / total_votes
                }
        
        return {
            'achieved': False,
            'reason': 'No majority reached',
            'vote_counts': vote_counts,
            'total_votes': total_votes
        }
    
    def _calculate_unanimous_consensus(self, session: ConsensusSession) -> Dict[str, Any]:
        """
        Calculate unanimous consensus
        
        Args:
            session: Consensus session
        
        Returns:
            Consensus result
        """
        if not session.votes:
            return {
                'achieved': False,
                'reason': 'No votes yet'
            }
        
        # Check if all votes have the same value
        first_value = session.votes[0].value
        all_same = all(vote.value == first_value for vote in session.votes)
        
        # Check if all participants have voted
        all_voted = len(session.votes) == len(session.participants)
        
        if all_same and all_voted:
            return {
                'achieved': True,
                'consensus_value': first_value,
                'vote_count': len(session.votes),
                'total_participants': len(session.participants)
            }
        
        return {
            'achieved': False,
            'reason': 'Not unanimous',
            'all_voted': all_voted,
            'all_same': all_same
        }
    
    def _calculate_weighted_consensus(self, session: ConsensusSession) -> Dict[str, Any]:
        """
        Calculate weighted consensus
        
        Args:
            session: Consensus session
        
        Returns:
            Consensus result
        """
        if not session.votes:
            return {
                'achieved': False,
                'reason': 'No votes yet'
            }
        
        # Calculate weighted totals by value
        weighted_totals: Dict[Any, float] = {}
        total_weight = 0.0
        
        for vote in session.votes:
            value = vote.value
            weight = vote.weight
            weighted_totals[value] = weighted_totals.get(value, 0.0) + weight
            total_weight += weight
        
        # Find weighted majority
        required_weight = total_weight * session.threshold
        
        for value, weighted_count in weighted_totals.items():
            if weighted_count >= required_weight:
                return {
                    'achieved': True,
                    'consensus_value': value,
                    'weighted_count': weighted_count,
                    'total_weight': total_weight,
                    'percentage': weighted_count / total_weight
                }
        
        return {
            'achieved': False,
            'reason': 'No weighted majority reached',
            'weighted_totals': weighted_totals,
            'total_weight': total_weight
        }
    
    def _calculate_consensus(self, session: ConsensusSession) -> Dict[str, Any]:
        """
        Calculate general consensus (compromise-based)
        
        Args:
            session: Consensus session
        
        Returns:
            Consensus result
        """
        if not session.votes:
            return {
                'achieved': False,
                'reason': 'No votes yet'
            }
        
        # Check if all participants have voted
        if len(session.votes) < len(session.participants):
            return {
                'achieved': False,
                'reason': 'Not all participants have voted',
                'votes_received': len(session.votes),
                'total_participants': len(session.participants)
            }
        
        # Simple consensus: if all agree, consensus achieved
        values = [vote.value for vote in session.votes]
        unique_values = set(values)
        
        if len(unique_values) == 1:
            return {
                'achieved': True,
                'consensus_value': values[0],
                'method': 'unanimous'
            }
        
        # If multiple values, attempt mediation
        return self._mediate_conflict(session)
    
    def _mediate_conflict(self, session: ConsensusSession) -> Dict[str, Any]:
        """
        Mediate conflict in consensus session
        
        Args:
            session: Consensus session
        
        Returns:
            Mediation result
        """
        # Use priority mediation strategy
        result = self._mediate_by_priority(session)
        
        if result['achieved']:
            return result
        
        # Try compromise mediation
        result = self._mediate_by_compromise(session)
        
        if result['achieved']:
            return result
        
        # Try voting mediation
        result = self._mediate_by_voting(session)
        
        return result
    
    def _mediate_by_priority(self, session: ConsensusSession) -> Dict[str, Any]:
        """
        Mediate conflict by priority (highest weight wins)
        
        Args:
            session: Consensus session
        
        Returns:
            Mediation result
        """
        if not session.votes:
            return {
                'achieved': False,
                'reason': 'No votes to mediate'
            }
        
        # Find vote with highest weight
        highest_vote = max(session.votes, key=lambda v: v.weight)
        
        return {
            'achieved': True,
            'consensus_value': highest_vote.value,
            'mediation_method': 'priority',
            'winning_agent': highest_vote.agent_id
        }
    
    def _mediate_by_compromise(self, session: ConsensusSession) -> Dict[str, Any]:
        """
        Mediate conflict by compromise (average/merge)
        
        Args:
            session: Consensus session
        
        Returns:
            Mediation result
        """
        if not session.votes:
            return {
                'achieved': False,
                'reason': 'No votes to mediate'
            }
        
        # Simple compromise: use most common value
        vote_counts: Dict[Any, int] = {}
        for vote in session.votes:
            value = vote.value
            vote_counts[value] = vote_counts.get(value, 0) + 1
        
        most_common = max(vote_counts.items(), key=lambda x: x[1])[0]
        
        return {
            'achieved': True,
            'consensus_value': most_common,
            'mediation_method': 'compromise',
            'vote_counts': vote_counts
        }
    
    def _mediate_by_voting(self, session: ConsensusSession) -> Dict[str, Any]:
        """
        Mediate conflict by voting (majority vote)
        
        Args:
            session: Consensus session
        
        Returns:
            Mediation result
        """
        return self._calculate_majority_consensus(session)
    
    def close_session(self, session_id: str) -> bool:
        """
        Close a consensus session
        
        Args:
            session_id: Session identifier
        
        Returns:
            True if session was closed
        """
        if session_id in self._active_sessions:
            session = self._active_sessions[session_id]
            
            if session.status == ConsensusStatus.IN_PROGRESS:
                session.status = ConsensusStatus.FAILED
                session.completed_at = time.time()
            
            # Move to history
            self._consensus_history.append({
                'session_id': session_id,
                'topic': session.topic,
                'status': session.status.value,
                'timestamp': time.time()
            })
            
            del self._active_sessions[session_id]
            
            logger.info(f"Closed consensus session '{session_id}'")
            return True
        
        return False
    
    def get_session_status(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Get session status
        
        Args:
            session_id: Session identifier
        
        Returns:
            Session status or None if not found
        """
        session = self._active_sessions.get(session_id)
        if session:
            return {
                'session_id': session.session_id,
                'topic': session.topic,
                'status': session.status.value,
                'participants': session.participants,
                'vote_count': len(session.votes),
                'result': session.result,
                'voting_method': session.voting_method.value,
                'threshold': session.threshold
            }
        return None
    
    def get_all_sessions(self) -> List[Dict[str, Any]]:
        """Get all active sessions"""
        return [
            self.get_session_status(session_id)
            for session_id in self._active_sessions
            if self.get_session_status(session_id)
        ]
    
    def get_consensus_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get consensus history
        
        Args:
            limit: Maximum number of entries to return
        
        Returns:
            Consensus history
        """
        return self._consensus_history[-limit:]
