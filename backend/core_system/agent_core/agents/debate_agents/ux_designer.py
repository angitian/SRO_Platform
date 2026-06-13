"""
UX Designer Debate Agent for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - UX Designer Agent
Reference: ORCHESTRATION_LOGIC.md - Agent Types and Roles
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.2.2: สร้าง Specialized Debate Agents
"""

from typing import Dict, Any, Optional
import logging

from .base_debate_agent import BaseDebateAgent
from . import AgentRole, AgentPersona

logger = logging.getLogger(__name__)


class UXDesignerAgent(BaseDebateAgent):
    """
    UX Designer Agent - advocates for user experience and interface design
    
    Implements:
    - UX design principles
    - Interface usability
    - User journey optimization
    - Design system consistency
    """
    
    def __init__(
        self,
        agent_id: str,
        ux_domain_knowledge: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            agent_id=agent_id,
            role=AgentRole.DOMAIN_EXPERT,
            persona=AgentPersona.INTEGRATIVE,
            perspective_name="UX Designer",
            domain_knowledge=ux_domain_knowledge
        )
        
        # Add UX-specific domain knowledge
        self._domain_knowledge.update({
            'design_principles': ['consistency', 'feedback', 'efficiency', 'forgiveness'],
            'ux_patterns': ['navigation', 'forms', 'search', 'onboarding'],
            'accessibility_standards': ['wcag_2.1', 'section_508', 'mobile_first'],
            'design_systems': ['components', 'typography', 'color', 'spacing']
        })
        
        logger.info(f"UXDesignerAgent '{agent_id}' initialized")
    
    def _get_perspective_guidance(self) -> str:
        """Get UX designer-specific guidance"""
        return """
As a UX Designer, please:
1. Focus on user experience and interface design
2. Apply design principles and best practices
3. Ensure consistency across the system
4. Consider accessibility and inclusivity
5. Optimize user journeys and flows
6. Balance aesthetics with functionality
"""
    
    async def _generate_perspective_argument(self, prompt: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate UX designer argument"""
        argument = {
            "perspective": self._perspective_name,
            "main_point": "This approach optimizes user experience through thoughtful design",
            "supporting_points": [
                "Follows established design principles",
                "Ensures consistent user interface",
                "Optimizes user journey and flows",
                "Balances aesthetics with functionality"
            ],
            "reasoning": """
            From a UX perspective, design decisions directly impact user satisfaction, 
            engagement, and task completion. A well-designed interface reduces cognitive 
            load, provides clear feedback, and creates intuitive interactions. We should 
            prioritize design consistency and user-centered design principles.
            """,
            "design_impact": "positive",
            "ux_score": 0.85
        }
        
        return argument
    
    async def _generate_evidence(self, topic: str, context: Dict[str, Any]) -> list:
        """Generate UX-focused evidence"""
        return [
            {
                "type": "design_research",
                "source": "ux_studies",
                "finding": "Consistent design systems increase user trust by 35%",
                "relevance": 0.9
            },
            {
                "type": "usability",
                "source": "heuristic_evaluation",
                "finding": "Clear feedback mechanisms reduce user errors by 50%",
                "relevance": 0.85
            },
            {
                "type": "accessibility",
                "source": "accessibility_audit",
                "finding": "Inclusive design expands user base by 15-20%",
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
        
        if other_agent_perspective == "User Representative":
            suggestions.append({
                "type": "user_experience_alignment",
                "suggestion": "Align design with user needs and feedback",
                "priority": "high"
            })
        
        elif other_agent_perspective == "System Architect":
            suggestions.append({
                "type": "technical_design_integration",
                "suggestion": "Ensure technical implementation supports design vision",
                "priority": "high"
            })
        
        elif other_agent_perspective == "Quality Assurance":
            suggestions.append({
                "type": "quality_design_consistency",
                "suggestion": "Maintain design quality throughout development",
                "priority": "medium"
            })
        
        return suggestions
