"""
System Architect Debate Agent for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - System Architect Agent
Reference: ORCHESTRATION_LOGIC.md - Agent Types and Roles
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.2.2: สร้าง Specialized Debate Agents
"""

from typing import Dict, Any, Optional
import logging

from .base_debate_agent import BaseDebateAgent
from . import AgentRole, AgentPersona

logger = logging.getLogger(__name__)


class SystemArchitectAgent(BaseDebateAgent):
    """
    System Architect Agent - advocates for technical architecture and scalability
    
    Implements:
    - System design principles
    - Scalability and performance
    - Technical feasibility
    - Architecture patterns
    """
    
    def __init__(
        self,
        agent_id: str,
        architecture_knowledge: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            agent_id=agent_id,
            role=AgentRole.DOMAIN_EXPERT,
            persona=AgentPersona.TECHNICAL,
            perspective_name="System Architect",
            domain_knowledge=architecture_knowledge
        )
        
        # Add architecture-specific domain knowledge
        self._domain_knowledge.update({
            'architecture_patterns': ['microservices', 'event_driven', 'layered', 'hexagonal'],
            'scalability_principles': ['horizontal_scaling', 'vertical_scaling', 'caching', 'load_balancing'],
            'quality_attributes': ['performance', 'reliability', 'maintainability', 'security'],
            'design_patterns': ['singleton', 'factory', 'observer', 'strategy']
        })
        
        logger.info(f"SystemArchitectAgent '{agent_id}' initialized")
    
    def _get_perspective_guidance(self) -> str:
        """Get system architect-specific guidance"""
        return """
As a System Architect, please:
1. Focus on technical architecture and system design
2. Consider scalability and performance requirements
3. Ensure technical feasibility and maintainability
4. Apply proven architecture patterns
5. Balance complexity with functionality
6. Consider long-term system evolution
"""
    
    async def _generate_perspective_argument(self, prompt: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate system architect argument"""
        argument = {
            "perspective": self._perspective_name,
            "main_point": "This approach ensures robust, scalable system architecture",
            "supporting_points": [
                "Follows proven architecture patterns",
                "Ensures system scalability",
                "Maintains technical feasibility",
                "Supports long-term evolution"
            ],
            "reasoning": """
            From a system architecture perspective, technical decisions have long-lasting 
            impacts on maintainability, scalability, and performance. We should prioritize 
            proven architecture patterns, ensure proper separation of concerns, and design 
            for future growth while maintaining simplicity where possible.
            """,
            "architectural_impact": "positive",
            "scalability_score": 0.9
        }
        
        return argument
    
    async def _generate_evidence(self, topic: str, context: Dict[str, Any]) -> list:
        """Generate architecture-focused evidence"""
        return [
            {
                "type": "architecture_pattern",
                "source": "pattern_library",
                "finding": "Microservices architecture improves scalability by 3-5x",
                "relevance": 0.9
            },
            {
                "type": "performance",
                "source": "benchmark_studies",
                "finding": "Proper caching reduces database load by 70-80%",
                "relevance": 0.85
            },
            {
                "type": "maintainability",
                "source": "code_metrics",
                "finding": "Clean architecture reduces maintenance costs by 40%",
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
                "type": "technical_usability_balance",
                "suggestion": "Balance technical complexity with user simplicity",
                "priority": "high"
            })
        
        elif other_agent_perspective == "UX Designer":
            suggestions.append({
                "type": "design_technical_alignment",
                "suggestion": "Ensure technical implementation supports design requirements",
                "priority": "high"
            })
        
        elif other_agent_perspective == "DevOps Engineer":
            suggestions.append({
                "type": "deployment_architecture",
                "suggestion": "Design architecture for smooth deployment and operations",
                "priority": "high"
            })
        
        return suggestions
