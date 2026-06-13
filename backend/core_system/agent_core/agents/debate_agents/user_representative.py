"""
User Representative Debate Agent for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - User Representative Agent
Reference: ORCHESTRATION_LOGIC.md - Agent Types and Roles
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.2.2: สร้าง Specialized Debate Agents
"""

from typing import Dict, Any, Optional
import logging

from .base_debate_agent import BaseDebateAgent
from . import AgentRole, AgentPersona

logger = logging.getLogger(__name__)


class UserRepresentativeAgent(BaseDebateAgent):
    """
    User Representative Agent - advocates for user needs and experience
    
    Implements:
    - User-centric perspective
    - Usability focus
    - Accessibility considerations
    - User feedback integration
    """
    
    def __init__(
        self,
        agent_id: str,
        user_domain_knowledge: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            agent_id=agent_id,
            role=AgentRole.DOMAIN_EXPERT,
            persona=AgentPersona.PEDAGOGY,
            perspective_name="User Representative",
            domain_knowledge=user_domain_knowledge
        )
        
        # Add user-specific domain knowledge
        self._domain_knowledge.update({
            'user_types': ['end_user', 'power_user', 'admin', 'guest'],
            'user_goals': ['efficiency', 'clarity', 'reliability', 'accessibility'],
            'pain_points': ['complexity', 'slow_performance', 'confusing_ui', 'errors']
        })
        
        logger.info(f"UserRepresentativeAgent '{agent_id}' initialized")
    
    def _get_perspective_guidance(self) -> str:
        """Get user representative-specific guidance"""
        return """
As a User Representative, please:
1. Focus on user experience and usability
2. Consider accessibility for all user types
3. Prioritize clarity and simplicity
4. Advocate for user needs and goals
5. Highlight potential user pain points
6. Suggest user-friendly solutions
"""
    
    async def _generate_perspective_argument(self, prompt: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate user representative argument"""
        argument = {
            "perspective": self._perspective_name,
            "main_point": "This approach prioritizes user experience and usability",
            "supporting_points": [
                "Simplifies user workflow",
                "Reduces learning curve",
                "Improves accessibility",
                "Enhances user satisfaction"
            ],
            "reasoning": """
            From a user perspective, the primary goal is to create an intuitive, 
            efficient experience. Complex solutions often lead to user frustration 
            and reduced adoption. We should prioritize features that directly benefit 
            the end user while maintaining technical feasibility.
            """,
            "user_impact": "positive",
            "accessibility_score": 0.8
        }
        
        return argument
    
    async def _generate_evidence(self, topic: str, context: Dict[str, Any]) -> list:
        """Generate user-focused evidence"""
        return [
            {
                "type": "user_research",
                "source": "user_feedback",
                "finding": "Users prefer simpler interfaces with clear navigation",
                "relevance": 0.9
            },
            {
                "type": "accessibility",
                "source": "wcag_guidelines",
                "finding": "Accessible design benefits all users, not just those with disabilities",
                "relevance": 0.85
            },
            {
                "type": "usability_study",
                "source": "internal_testing",
                "finding": "Reduced complexity leads to 40% higher task completion rates",
                "relevance": 0.8
            }
        ]
    
    async def _generate_collaboration_suggestions(
        self,
        other_agent_perspective: str,
        topic: str,
        context: Dict[str, Any]
    ) -> list:
        """Generate collaboration suggestions"""
        suggestions = []
        
        if other_agent_perspective == "System Architect":
            suggestions.append({
                "type": "technical_usability_balance",
                "suggestion": "Consider technical feasibility while maintaining user simplicity",
                "priority": "high"
            })
        
        elif other_agent_perspective == "UX Designer":
            suggestions.append({
                "type": "user_experience_alignment",
                "suggestion": "Align technical implementation with UX design principles",
                "priority": "high"
            })
        
        elif other_agent_perspective == "Business Analyst":
            suggestions.append({
                "type": "user_value_proposition",
                "suggestion": "Ensure business goals align with user needs",
                "priority": "medium"
            })
        
        return suggestions
