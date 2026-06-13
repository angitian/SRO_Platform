"""
Quality Assurance Debate Agent for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Quality Assurance Agent
Reference: ORCHESTRATION_LOGIC.md - Agent Types and Roles
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.2.2: สร้าง Specialized Debate Agents
"""

from typing import Dict, Any, Optional
import logging

from .base_debate_agent import BaseDebateAgent
from . import AgentRole, AgentPersona

logger = logging.getLogger(__name__)


class QualityAssuranceAgent(BaseDebateAgent):
    """
    Quality Assurance Agent - advocates for quality standards and testing
    
    Implements:
    - Quality standards enforcement
    - Testing strategies
    - Bug prevention
    - Quality metrics
    """
    
    def __init__(
        self,
        agent_id: str,
        qa_knowledge: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            agent_id=agent_id,
            role=AgentRole.VALIDATION_CRITIC,
            persona=AgentPersona.SKEPTICAL,
            perspective_name="Quality Assurance",
            domain_knowledge=qa_knowledge
        )
        
        # Add QA-specific domain knowledge
        self._domain_knowledge.update({
            'testing_types': ['unit', 'integration', 'e2e', 'performance', 'security'],
            'quality_metrics': ['code_coverage', 'bug_density', 'defect_rate', 'mttr'],
            'quality_standards': ['iso_9001', 'cmmi', 'six_sigma', 'tmmi'],
            'testing_tools': ['pytest', 'selenium', 'jmeter', 'sonarqube']
        })
        
        logger.info(f"QualityAssuranceAgent '{agent_id}' initialized")
    
    def _get_perspective_guidance(self) -> str:
        """Get QA-specific guidance"""
        return """
As a Quality Assurance professional, please:
1. Focus on quality standards and best practices
2. Advocate for comprehensive testing
3. Identify potential risks and issues
4. Ensure reliability and stability
5. Promote quality metrics and monitoring
6. Balance speed with quality
"""
    
    async def _generate_perspective_argument(self, prompt: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate QA argument"""
        argument = {
            "perspective": self._perspective_name,
            "main_point": "This approach ensures high quality and reliability",
            "supporting_points": [
                "Implements comprehensive testing",
                "Reduces bug density",
                "Improves system reliability",
                "Maintains quality standards"
            ],
            "reasoning": """
            From a quality perspective, cutting corners on testing and quality assurance 
            leads to increased maintenance costs, user dissatisfaction, and potential 
            system failures. We should prioritize comprehensive testing strategies, 
            quality metrics, and continuous monitoring to ensure system reliability.
            """,
            "quality_impact": "positive",
            "reliability_score": 0.9
        }
        
        return argument
    
    async def _generate_evidence(self, topic: str, context: Dict[str, Any]) -> list:
        """Generate QA-focused evidence"""
        return [
            {
                "type": "quality_metrics",
                "source": "qa_reports",
                "finding": "Comprehensive testing reduces production bugs by 60%",
                "relevance": 0.9
            },
            {
                "type": "cost_analysis",
                "source": "defect_cost_study",
                "finding": "Early bug detection costs 10x less than production fixes",
                "relevance": 0.85
            },
            {
                "type": "reliability",
                "source": "uptime_metrics",
                "finding": "Quality-focused systems achieve 99.9% uptime",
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
                "type": "testability_design",
                "suggestion": "Design architecture for testability and quality",
                "priority": "high"
            })
        
        elif other_agent_perspective == "DevOps Engineer":
            suggestions.append({
                "type": "ci_cd_quality",
                "suggestion": "Integrate quality gates in CI/CD pipeline",
                "priority": "high"
            })
        
        elif other_agent_perspective == "Business Analyst":
            suggestions.append({
                "type": "quality_cost_justification",
                "suggestion": "Demonstrate ROI of quality investments",
                "priority": "medium"
            })
        
        return suggestions
