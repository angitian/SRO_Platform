"""
Debate Engine for Phase 3 - Enhanced Debate Engine

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Debate Engine
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.3.1: สร้าง Recursive Debate Engine
"""

import time
from typing import Dict, Any, Optional, List
import logging

logger = logging.getLogger(__name__)


class DebateEngine:
    """
    Recursive Debate Engine
    
    Implements:
    - Recursive session management
    - Automatic analysis loops
    - Context-aware response generation
    - Goal evaluation mechanisms
    """
    
    def __init__(self, max_recursion_depth: int = 10, max_analysis_loops: int = 5):
        self._max_recursion_depth = max_recursion_depth
        self._max_analysis_loops = max_analysis_loops
        
        # Session management
        self._active_sessions: Dict[str, Any] = {}
        self._session_counter = 0
        
        # Goal tracking
        self._goals: Dict[str, Dict[str, Any]] = {}
        self._goal_counter = 0
        
        # Analysis loop tracking
        self._analysis_history: List[Dict[str, Any]] = []
        
        logger.info(f"DebateEngine initialized with max_recursion_depth={max_recursion_depth}, max_analysis_loops={max_analysis_loops}")
    
    async def initiate_debate(
        self,
        topic: str,
        participants: List[Any],
        context: Optional[Dict[str, Any]] = None,
        goals: Optional[List[str]] = None
    ) -> str:
        """
        Initiate a new debate session
        
        Args:
            topic: Debate topic
            participants: List of debate participants (agents)
            context: Initial debate context
            goals: Optional list of debate goals
        
        Returns:
            Session ID
        """
        session_id = f"session_{self._session_counter}_{int(time.time())}"
        self._session_counter += 1
        
        # Create session
        session = {
            'session_id': session_id,
            'topic': topic,
            'participants': participants,
            'context': context or {},
            'goals': goals or [],
            'status': 'active',
            'created_at': time.time(),
            'current_depth': 0,
            'analysis_loops': 0,
            'history': []
        }
        
        self._active_sessions[session_id] = session
        
        # Register goals
        if goals:
            for goal in goals:
                self._register_goal(session_id, goal)
        
        logger.info(f"Debate session '{session_id}' initiated for topic: {topic}")
        
        return session_id
    
    def _register_goal(self, session_id: str, goal_description: str) -> str:
        """
        Register a debate goal
        
        Args:
            session_id: Session identifier
            goal_description: Description of the goal
        
        Returns:
            Goal ID
        """
        goal_id = f"goal_{self._goal_counter}_{int(time.time())}"
        self._goal_counter += 1
        
        self._goals[goal_id] = {
            'goal_id': goal_id,
            'session_id': session_id,
            'description': goal_description,
            'status': 'pending',
            'progress': 0.0,
            'created_at': time.time(),
            'achieved_at': None
        }
        
        logger.debug(f"Registered goal '{goal_id}' for session '{session_id}'")
        
        return goal_id
    
    async def process_recursive(
        self,
        session_id: str,
        input_data: Dict[str, Any],
        current_depth: int = 0
    ) -> Dict[str, Any]:
        """
        Process debate recursively
        
        Args:
            session_id: Session identifier
            input_data: Input data for processing
            current_depth: Current recursion depth
        
        Returns:
            Processing result
        """
        # Check recursion depth limit
        if current_depth >= self._max_recursion_depth:
            logger.warning(f"Max recursion depth ({self._max_recursion_depth}) reached for session '{session_id}'")
            return {
                'success': False,
                'error': 'Max recursion depth reached',
                'session_id': session_id
            }
        
        session = self._active_sessions.get(session_id)
        if not session:
            return {
                'success': False,
                'error': 'Session not found',
                'session_id': session_id
            }
        
        # Update session depth
        session['current_depth'] = current_depth
        
        # Process current level
        result = await self._process_level(session_id, input_data, current_depth)
        
        # Check if further recursion is needed
        if result.get('needs_recursion', False) and current_depth < self._max_recursion_depth - 1:
            logger.debug(f"Recursing to depth {current_depth + 1} for session '{session_id}'")
            
            # Prepare input for next level
            next_input = result.get('next_input', input_data)
            
            # Recursive call
            recursive_result = await self.process_recursive(
                session_id,
                next_input,
                current_depth + 1
            )
            
            result['recursive_result'] = recursive_result
        
        # Add to history
        session['history'].append({
            'depth': current_depth,
            'result': result,
            'timestamp': time.time()
        })
        
        return result
    
    async def _process_level(
        self,
        session_id: str,
        input_data: Dict[str, Any],
        depth: int
    ) -> Dict[str, Any]:
        """
        Process a single level of recursion
        
        Args:
            session_id: Session identifier
            input_data: Input data
            depth: Current depth
        
        Returns:
            Level processing result
        """
        session = self._active_sessions[session_id]
        
        # Context-aware response generation
        context = session['context']
        context['current_depth'] = depth
        context['input_data'] = input_data
        
        # Generate response based on context
        response = await self._generate_context_aware_response(session, context)
        
        # Evaluate goals
        goal_evaluation = await self._evaluate_goals(session_id, response)
        
        # Determine if further recursion is needed
        needs_recursion = self._determine_recursion_need(session, response, goal_evaluation)
        
        return {
            'success': True,
            'response': response,
            'goal_evaluation': goal_evaluation,
            'needs_recursion': needs_recursion,
            'depth': depth,
            'next_input': self._prepare_next_input(input_data, response) if needs_recursion else None
        }
    
    async def _generate_context_aware_response(
        self,
        session: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate context-aware response
        
        Args:
            session: Session data
            context: Current context
        
        Returns:
            Generated response
        """
        # Accumulate context from history
        accumulated_context = self._accumulate_context(session)
        context['accumulated'] = accumulated_context
        
        # Generate response based on accumulated context
        response = {
            'content': f"Response at depth {context.get('current_depth', 0)}",
            'context_used': accumulated_context,
            'confidence': 0.8,
            'timestamp': time.time()
        }
        
        return response
    
    def _accumulate_context(self, session: Dict[str, Any]) -> Dict[str, Any]:
        """
        Accumulate context from session history
        
        Args:
            session: Session data
        
        Returns:
            Accumulated context
        """
        accumulated = {
            'topic': session['topic'],
            'participants': len(session['participants']),
            'history_count': len(session['history']),
            'key_points': []
        }
        
        # Extract key points from history
        for entry in session['history'][-5:]:  # Last 5 entries
            result = entry.get('result', {})
            response = result.get('response', {})
            if 'content' in response:
                accumulated['key_points'].append(response['content'])
        
        return accumulated
    
    async def _evaluate_goals(self, session_id: str, response: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evaluate debate goals
        
        Args:
            session_id: Session identifier
            response: Response to evaluate
        
        Returns:
            Goal evaluation result
        """
        session_goals = [
            goal for goal_id, goal in self._goals.items()
            if goal['session_id'] == session_id
        ]
        
        evaluation = {
            'total_goals': len(session_goals),
            'achieved_goals': 0,
            'pending_goals': len(session_goals),
            'goal_details': []
        }
        
        for goal in session_goals:
            # Simple goal evaluation - check if response contains goal keywords
            goal_description = goal['description'].lower()
            response_content = response.get('content', '').lower()
            
            if goal_description in response_content or any(word in response_content for word in goal_description.split()):
                goal['status'] = 'achieved'
                goal['progress'] = 1.0
                goal['achieved_at'] = time.time()
                evaluation['achieved_goals'] += 1
                evaluation['pending_goals'] -= 1
            else:
                goal['progress'] = min(goal['progress'] + 0.1, 0.9)
            
            evaluation['goal_details'].append({
                'goal_id': goal['goal_id'],
                'description': goal['description'],
                'status': goal['status'],
                'progress': goal['progress']
            })
        
        return evaluation
    
    def _determine_recursion_need(
        self,
        session: Dict[str, Any],
        response: Dict[str, Any],
        goal_evaluation: Dict[str, Any]
    ) -> bool:
        """
        Determine if further recursion is needed
        
        Args:
            session: Session data
            response: Response data
            goal_evaluation: Goal evaluation result
        
        Returns:
            True if recursion needed
        """
        # Recursion needed if not all goals achieved
        pending_goals = goal_evaluation.get('pending_goals', 0)
        
        if pending_goals > 0:
            return True
        
        # Recursion needed if confidence is low
        confidence = response.get('confidence', 0.0)
        if confidence < 0.7:
            return True
        
        return False
    
    def _prepare_next_input(self, current_input: Dict[str, Any], response: Dict[str, Any]) -> Dict[str, Any]:
        """
        Prepare input for next recursion level
        
        Args:
            current_input: Current input
            response: Current response
        
        Returns:
            Next input
        """
        next_input = current_input.copy()
        next_input['previous_response'] = response
        next_input['iteration'] = current_input.get('iteration', 0) + 1
        
        return next_input
    
    async def run_analysis_loop(
        self,
        session_id: str,
        analysis_function: Any
    ) -> Dict[str, Any]:
        """
        Run automatic analysis loop
        
        Args:
            session_id: Session identifier
            analysis_function: Function to run in loop
        
        Returns:
            Analysis loop result
        """
        session = self._active_sessions.get(session_id)
        if not session:
            return {
                'success': False,
                'error': 'Session not found'
            }
        
        results = []
        for i in range(self._max_analysis_loops):
            # Run analysis
            result = await analysis_function(session)
            results.append(result)
            
            # Track in history
            self._analysis_history.append({
                'session_id': session_id,
                'loop': i,
                'result': result,
                'timestamp': time.time()
            })
            
            session['analysis_loops'] += 1
        
        return {
            'success': True,
            'loops_completed': len(results),
            'results': results,
            'session_id': session_id
        }
    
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
                'session_id': session['session_id'],
                'topic': session['topic'],
                'status': session['status'],
                'current_depth': session['current_depth'],
                'analysis_loops': session['analysis_loops'],
                'history_count': len(session['history']),
                'goals_achieved': len([g for g in self._goals.values() if g['session_id'] == session_id and g['status'] == 'achieved'])
            }
        return None
    
    def get_goals_status(self, session_id: str) -> List[Dict[str, Any]]:
        """
        Get goals status for session
        
        Args:
            session_id: Session identifier
        
        Returns:
            List of goal statuses
        """
        return [
            goal for goal_id, goal in self._goals.items()
            if goal['session_id'] == session_id
        ]
    
    def close_session(self, session_id: str) -> bool:
        """
        Close a debate session
        
        Args:
            session_id: Session identifier
        
        Returns:
            True if session was closed
        """
        if session_id in self._active_sessions:
            session = self._active_sessions[session_id]
            session['status'] = 'closed'
            session['closed_at'] = time.time()
            logger.info(f"Closed debate session '{session_id}'")
            return True
        return False
