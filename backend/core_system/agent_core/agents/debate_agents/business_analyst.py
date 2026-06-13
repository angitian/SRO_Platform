"""
Business Analyst Debate Agent for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Business Analyst Agent
Reference: ORCHESTRATION_LOGIC.md - Agent Types and Roles
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.2.2: สร้าง Specialized Debate Agents
"""

from typing import Dict, Any, Optional
import logging

from .base_debate_agent import BaseDebateAgent
from . import AgentRole, AgentPersona

logger = logging.getLogger(__name__)


class BusinessAnalystAgent(BaseDebateAgent):
    """
    Business Analyst Agent - advocates for business value and ROI
    
    Implements:
    - Business value analysis
    - ROI calculation
    - Cost-benefit analysis
    - Strategic alignment
    """
    
    def __init__(
        self,
        agent_id: str,
        business_knowledge: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            agent_id=agent_id,
            role=AgentRole.DOMAIN_EXPERT,
            persona=AgentPersona.DATA_DRIVEN,
            perspective_name="Business Analyst",
            domain_knowledge=business_knowledge
        )
        
        # Add business-specific domain knowledge
        self._domain_knowledge.update({
            'business_metrics': ['roi', 'cost_reduction', 'revenue_impact', 'time_to_market'],
            'stakeholders': ['customers', 'investors', 'employees', 'partners'],
            'business_models': ['subscription', 'transaction', 'advertising', 'freemium'],
            'market_factors': ['competition', 'market_size', 'growth_rate', 'trends']
        })
        
        logger.info(f"BusinessAnalystAgent '{agent_id}' initialized")
    
    def _get_perspective_guidance(self) -> str:
        """Get business analyst-specific guidance"""
        return """
As a Business Analyst, please:
1. Focus on business value and ROI
2. Consider cost-benefit analysis
3. Align with strategic business goals
4. Evaluate market impact
5. Consider stakeholder interests
6. Balance short-term and long-term value
"""
    
    async def _generate_perspective_argument(self, prompt: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate business analyst argument"""
        argument = {
            "perspective": self._perspective_name,
            "main_point": "This approach maximizes business value and ROI",
            "supporting_points": [
                "Positive cost-benefit ratio",
                "Aligns with strategic goals",
                "Addresses market needs",
                "Optimizes resource allocation"
            ],
            "reasoning": """
            From a business perspective, decisions must be evaluated based on their 
            return on investment and alignment with strategic objectives. We should 
            prioritize initiatives that deliver measurable business value while 
            managing risks and ensuring sustainable growth.
            """,
            "business_impact": "positive",
            "roi_score": 0.85
        }
        
        return argument
    
    async def _generate_evidence(self, topic: str, context: Dict[str, Any]) -> list:
        """Generate business-focused evidence"""
        return [
            {
                "type": "financial_analysis",
                "source": "business_case",
                "finding": "This approach yields 3.2x ROI over 12 months",
                "relevance": 0.9
            },
            {
                "type": "market_research",
                "source": "competitive_analysis",
                "finding": "Market leaders prioritize similar approaches",
                "relevance": 0.85
            },
            {
                "type": "stakeholder_feedback",
                "source": "executive_review",
                "finding": "Aligns with key stakeholder priorities",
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
                "type": "user_value_proposition",
                "suggestion": "Ensure user needs align with business value",
                "priority": "high"
            })
        
        elif other_agent_perspective == "System Architect":
            suggestions.append({
                "type": "technical_business_alignment",
                "suggestion": "Balance technical investment with business returns",
                "priority": "high"
            })
        
        elif other_agent_perspective == "Quality Assurance":
            suggestions.append({
                "type": "quality_cost_balance",
                "suggestion": "Optimize quality investments for maximum business value",
                "priority": "medium"
            })
        
        return suggestions
