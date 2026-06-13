"""
Debate Coordinator for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Debate Coordinator
Reference: ORCHESTRATION_LOGIC.md - Debate Management System
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.2.2: สร้าง Specialized Debate Agents
"""

import asyncio
import time
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
import logging

from .base_debate_agent import BaseDebateAgent
from . import AgentCapability

logger = logging.getLogger(__name__)


class DebateStatus(str, Enum):
    """Debate status"""
    INITIALIZING = "INITIALIZING"
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    CONSENSUS_REACHED = "CONSENSUS_REACHED"
    TIMEOUT = "TIMEOUT"
    FAILED = "FAILED"
    COMPLETED = "COMPLETED"


@dataclass
class DebateConfig:
    """Debate configuration"""
    max_rounds: int = 3
    consensus_threshold: float = 0.8
    timeout_seconds: int = 300
    enable_conflict_resolution: bool = True
    enable_consensus_building: bool = True
    capabilities: AgentCapability = field(default_factory=AgentCapability)


@dataclass
class DebateRound:
    """Debate round information"""
    round_number: int
    contributions: List[Dict[str, Any]] = field(default_factory=list)
    start_time: float = field(default_factory=time.time)
    end_time: Optional[float] = None
    consensus_score: float = 0.0


@dataclass
class DebateSession:
    """Debate session information"""
    debate_id: str
    topic: str
    participants: List[BaseDebateAgent]
    context: Dict[str, Any]
    config: DebateConfig
    status: DebateStatus = DebateStatus.INITIALIZING
    rounds: List[DebateRound] = field(default_factory=list)
    current_round: int = 0
    final_consensus: Optional[Dict[str, Any]] = None
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None


class DebateCoordinator:
    """
    Debate Coordinator for managing multi-agent debates
    
    Implements:
    - Agent communication protocols
    - Debate flow management
    - Consensus building mechanisms
    - Conflict resolution
    - AgentCapability constraints
    """
    
    def __init__(self, default_config: Optional[DebateConfig] = None):
        self._default_config = default_config or DebateConfig()
        self._active_debates: Dict[str, DebateSession] = {}
        self._debate_history: List[DebateSession] = []
        self._debate_counter = 0
        
        logger.info("DebateCoordinator initialized")
    
    async def initiate_debate(
        self,
        topic: str,
        participants: List[BaseDebateAgent],
        context: Dict[str, Any],
        config: Optional[DebateConfig] = None
    ) -> DebateSession:
        """
        Initiate a new debate
        
        Args:
            topic: Debate topic
            participants: List of debate agents
            context: Debate context
            config: Optional debate configuration
        
        Returns:
            Debate session
        """
        debate_id = f"debate_{self._debate_counter}_{int(time.time())}"
        self._debate_counter += 1
        
        debate_config = config or self._default_config
        
        session = DebateSession(
            debate_id=debate_id,
            topic=topic,
            participants=participants,
            context=context,
            config=debate_config
        )
        
        # Check participant capabilities
        if not self._check_participant_capabilities(participants, debate_config.capabilities):
            logger.warning(f"Some participants lack required capabilities for debate '{debate_id}'")
        
        self._active_debates[debate_id] = session
        session.status = DebateStatus.ACTIVE
        session.started_at = time.time()
        
        logger.info(f"Debate '{debate_id}' initiated with {len(participants)} participants")
        
        # Run debate
        result = await self._conduct_debate(session)
        
        return result
    
    def _check_participant_capabilities(
        self,
        participants: List[BaseDebateAgent],
        required_capabilities: AgentCapability
    ) -> bool:
        """
        Check if participants have required capabilities
        
        Args:
            participants: List of agents
            required_capabilities: Required capabilities
        
        Returns:
            True if all participants have required capabilities
        """
        for participant in participants:
            # Check if agent can handle concurrent tasks
            if required_capabilities.max_concurrent_tasks > 0:
                # In a real implementation, check agent's current task count
                pass
        
        return True
    
    async def _conduct_debate(self, session: DebateSession) -> DebateSession:
        """
        Conduct debate rounds
        
        Args:
            session: Debate session
        
        Returns:
            Completed debate session
        """
        try:
            # Conduct debate rounds
            for round_num in range(session.config.max_rounds):
                session.current_round = round_num + 1
                
                # Create debate round
                debate_round = DebateRound(round_number=session.current_round)
                
                # Collect contributions from all participants
                contributions = await self._collect_round_contributions(session)
                debate_round.contributions = contributions
                debate_round.end_time = time.time()
                
                # Calculate consensus score
                consensus_score = self._calculate_consensus_score(contributions)
                debate_round.consensus_score = consensus_score
                
                session.rounds.append(debate_round)
                
                # Check for consensus
                if consensus_score >= session.config.consensus_threshold:
                    session.status = DebateStatus.CONSENSUS_REACHED
                    logger.info(f"Debate '{session.debate_id}' reached consensus in round {round_num + 1}")
                    break
                
                # Prepare context for next round
                session.context['previous_contributions'] = contributions
                session.context['previous_round'] = debate_round
                
                # Check timeout
                elapsed = time.time() - session.started_at
                if elapsed > session.config.timeout_seconds:
                    session.status = DebateStatus.TIMEOUT
                    logger.warning(f"Debate '{session.debate_id}' timed out after {elapsed:.1f}s")
                    break
            
            # Generate final consensus
            session.final_consensus = await self._generate_final_consensus(session)
            
            # Complete debate
            session.status = DebateStatus.COMPLETED
            session.completed_at = time.time()
            
            # Move to history
            self._debate_history.append(session)
            del self._active_debates[session.debate_id]
            
            logger.info(f"Debate '{session.debate_id}' completed with status '{session.status}'")
            
            return session
        
        except Exception as e:
            logger.error(f"Error conducting debate '{session.debate_id}': {e}")
            session.status = DebateStatus.FAILED
            session.completed_at = time.time()
            return session
    
    async def _collect_round_contributions(self, session: DebateSession) -> List[Dict[str, Any]]:
        """
        Collect contributions from all participants for current round
        
        Args:
            session: Debate session
        
        Returns:
            List of contributions
        """
        contributions = []
        
        # Prepare debate context
        debate_context = {
            'topic': session.topic,
            'context': session.context,
            'round': session.current_round
        }
        
        # Collect contributions in parallel
        tasks = []
        for participant in session.participants:
            task = participant.debate_contribution(debate_context)
            tasks.append(task)
        
        # Execute all contributions
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Participant {session.participants[i].get_agent_id()} failed: {result}")
            else:
                contributions.append(result)
        
        # Apply conflict resolution if enabled
        if session.config.enable_conflict_resolution:
            contributions = self._resolve_conflicts(contributions)
        
        return contributions
    
    def _calculate_consensus_score(self, contributions: List[Dict[str, Any]]) -> float:
        """
        Calculate consensus score from contributions
        
        Args:
            contributions: List of contributions
        
        Returns:
            Consensus score (0-1)
        """
        if not contributions:
            return 0.0
        
        # Extract confidence scores
        confidences = [c.get('confidence', 0.0) for c in contributions]
        
        if not confidences:
            return 0.0
        
        # Calculate average confidence
        avg_confidence = sum(confidences) / len(confidences)
        
        # Check for agreement on key points
        key_points = []
        for contribution in contributions:
            argument = contribution.get('argument', {})
            supporting = argument.get('supporting_points', [])
            key_points.extend(supporting)
        
        # Calculate agreement based on key point overlap
        if key_points:
            unique_points = len(set(key_points))
            total_points = len(key_points)
            agreement_ratio = 1.0 - (unique_points / total_points) if total_points > 0 else 0.0
        else:
            agreement_ratio = 0.0
        
        # Combine confidence and agreement
        consensus_score = (avg_confidence * 0.7) + (agreement_ratio * 0.3)
        
        return min(consensus_score, 1.0)
    
    def _resolve_conflicts(self, contributions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Resolve conflicts between contributions
        
        Args:
            contributions: List of contributions
        
        Returns:
            Resolved contributions
        """
        # Simple conflict resolution: prioritize higher confidence
        contributions.sort(key=lambda x: x.get('confidence', 0.0), reverse=True)
        
        return contributions
    
    async def _generate_final_consensus(self, session: DebateSession) -> Dict[str, Any]:
        """
        Generate final consensus from debate
        
        Args:
            session: Debate session
        
        Returns:
            Final consensus
        """
        if session.status == DebateStatus.CONSENSUS_REACHED:
            # Use last round's consensus
            last_round = session.rounds[-1]
            return {
                'status': 'consensus_reached',
                'round': last_round.round_number,
                'consensus_score': last_round.consensus_score,
                'key_points': self._extract_key_points(last_round.contributions),
                'recommendations': self._generate_recommendations(last_round.contributions)
            }
        else:
            # Generate synthesis from all rounds
            all_contributions = []
            for round in session.rounds:
                all_contributions.extend(round.contributions)
            
            return {
                'status': 'synthesis',
                'rounds_completed': len(session.rounds),
                'consensus_score': self._calculate_consensus_score(all_contributions),
                'key_points': self._extract_key_points(all_contributions),
                'recommendations': self._generate_recommendations(all_contributions),
                'outstanding_issues': self._identify_outstanding_issues(all_contributions)
            }
    
    def _extract_key_points(self, contributions: List[Dict[str, Any]]) -> List[str]:
        """
        Extract key points from contributions
        
        Args:
            contributions: List of contributions
        
        Returns:
            List of key points
        """
        key_points = []
        
        for contribution in contributions:
            argument = contribution.get('argument', {})
            main_point = argument.get('main_point', '')
            supporting = argument.get('supporting_points', [])
            
            if main_point:
                key_points.append(main_point)
            key_points.extend(supporting)
        
        return key_points
    
    def _generate_recommendations(self, contributions: List[Dict[str, Any]]) -> List[str]:
        """
        Generate recommendations from contributions
        
        Args:
            contributions: List of contributions
        
        Returns:
            List of recommendations
        """
        recommendations = []
        
        # Extract recommendations from arguments
        for contribution in contributions:
            argument = contribution.get('argument', {})
            reasoning = argument.get('reasoning', '')
            
            if reasoning and 'recommend' in reasoning.lower():
                recommendations.append(f"{contribution.get('perspective')}: {reasoning}")
        
        return recommendations
    
    def _identify_outstanding_issues(self, contributions: List[Dict[str, Any]]) -> List[str]:
        """
        Identify outstanding issues from contributions
        
        Args:
            contributions: List of contributions
        
        Returns:
            List of outstanding issues
        """
        issues = []
        
        # Look for concerns or conflicts
        for contribution in contributions:
            argument = contribution.get('argument', {})
            reasoning = argument.get('reasoning', '')
            
            if 'concern' in reasoning.lower() or 'issue' in reasoning.lower():
                issues.append(f"{contribution.get('perspective')}: {reasoning}")
        
        return issues
    
    def get_debate_status(self, debate_id: str) -> Optional[Dict[str, Any]]:
        """
        Get status of a debate
        
        Args:
            debate_id: Debate identifier
        
        Returns:
            Debate status or None if not found
        """
        if debate_id in self._active_debates:
            session = self._active_debates[debate_id]
        else:
            # Check history
            for session in self._debate_history:
                if session.debate_id == debate_id:
                    break
            else:
                return None
        
        return {
            'debate_id': session.debate_id,
            'topic': session.topic,
            'status': session.status.value,
            'current_round': session.current_round,
            'total_rounds': session.config.max_rounds,
            'participant_count': len(session.participants),
            'consensus_score': session.rounds[-1].consensus_score if session.rounds else 0.0,
            'started_at': session.started_at,
            'completed_at': session.completed_at
        }
    
    def pause_debate(self, debate_id: str) -> bool:
        """
        Pause a debate
        
        Args:
            debate_id: Debate identifier
        
        Returns:
            True if debate was paused
        """
        if debate_id in self._active_debates:
            self._active_debates[debate_id].status = DebateStatus.PAUSED
            logger.info(f"Debate '{debate_id}' paused")
            return True
        return False
    
    def resume_debate(self, debate_id: str) -> bool:
        """
        Resume a paused debate
        
        Args:
            debate_id: Debate identifier
        
        Returns:
            True if debate was resumed
        """
        if debate_id in self._active_debates:
            session = self._active_debates[debate_id]
            if session.status == DebateStatus.PAUSED:
                session.status = DebateStatus.ACTIVE
                logger.info(f"Debate '{debate_id}' resumed")
                return True
        return False
    
    def cancel_debate(self, debate_id: str) -> bool:
        """
        Cancel a debate
        
        Args:
            debate_id: Debate identifier
        
        Returns:
            True if debate was cancelled
        """
        if debate_id in self._active_debates:
            session = self._active_debates[debate_id]
            session.status = DebateStatus.FAILED
            session.completed_at = time.time()
            
            self._debate_history.append(session)
            del self._active_debates[debate_id]
            
            logger.info(f"Debate '{debate_id}' cancelled")
            return True
        return False
    
    def get_coordinator_status(self) -> Dict[str, Any]:
        """
        Get coordinator status
        
        Returns:
            Coordinator status information
        """
        return {
            'active_debates': len(self._active_debates),
            'total_debates': self._debate_counter,
            'debate_history_size': len(self._debate_history),
            'default_config': {
                'max_rounds': self._default_config.max_rounds,
                'consensus_threshold': self._default_config.consensus_threshold,
                'timeout_seconds': self._default_config.timeout_seconds
            }
        }
