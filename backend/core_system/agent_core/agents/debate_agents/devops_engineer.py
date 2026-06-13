"""
DevOps Engineer Debate Agent for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - DevOps Engineer Agent
Reference: ORCHESTRATION_LOGIC.md - Agent Types and Roles
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.2.2: สร้าง Specialized Debate Agents
"""

from typing import Dict, Any, Optional
import logging

from .base_debate_agent import BaseDebateAgent
from . import AgentRole, AgentPersona

logger = logging.getLogger(__name__)


class DevOpsEngineerAgent(BaseDebateAgent):
    """
    DevOps Engineer Agent - advocates for deployment, operations, and infrastructure
    
    Implements:
    - Deployment strategies
    - Infrastructure automation
    - Monitoring and observability
    - CI/CD best practices
    """
    
    def __init__(
        self,
        agent_id: str,
        devops_knowledge: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            agent_id=agent_id,
            role=AgentRole.DOMAIN_EXPERT,
            persona=AgentPersona.TECHNICAL,
            perspective_name="DevOps Engineer",
            domain_knowledge=devops_knowledge
        )
        
        # Add DevOps-specific domain knowledge
        self._domain_knowledge.update({
            'deployment_strategies': ['blue_green', 'canary', 'rolling', 'feature_flags'],
            'infrastructure_tools': ['docker', 'kubernetes', 'terraform', 'ansible'],
            'monitoring_tools': ['prometheus', 'grafana', 'elk_stack', 'datadog'],
            'cicd_practices': ['continuous_integration', 'continuous_deployment', 'infrastructure_as_code']
        })
        
        logger.info(f"DevOpsEngineerAgent '{agent_id}' initialized")
    
    def _get_perspective_guidance(self) -> str:
        """Get DevOps engineer-specific guidance"""
        return """
As a DevOps Engineer, please:
1. Focus on deployment and operational excellence
2. Advocate for infrastructure automation
3. Ensure monitoring and observability
4. Promote CI/CD best practices
5. Consider reliability and recovery
6. Balance speed with stability
"""
    
    async def _generate_perspective_argument(self, prompt: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate DevOps engineer argument"""
        argument = {
            "perspective": self._perspective_name,
            "main_point": "This approach ensures reliable deployment and operations",
            "supporting_points": [
                "Implements safe deployment strategies",
                "Enables infrastructure automation",
                "Provides comprehensive monitoring",
                "Supports rapid recovery"
            ],
            "reasoning": """
            From a DevOps perspective, deployment reliability and operational excellence 
            are critical for system success. We should prioritize automation, monitoring, 
            and safe deployment practices to ensure system stability while enabling 
            rapid iteration and recovery from failures.
            """,
            "operational_impact": "positive",
            "reliability_score": 0.88
        }
        
        return argument
    
    async def _generate_evidence(self, topic: str, context: Dict[str, Any]) -> list:
        """Generate DevOps-focused evidence"""
        return [
            {
                "type": "deployment_metrics",
                "source": "deployment_analytics",
                "finding": "Canary deployments reduce rollback incidents by 70%",
                "relevance": 0.9
            },
            {
                "type": "automation",
                "source": "efficiency_study",
                "finding": "Infrastructure automation reduces deployment time by 80%",
                "relevance": 0.85
            },
            {
                "type": "monitoring",
                "source": "incident_reports",
                "finding": "Comprehensive monitoring reduces MTTR by 60%",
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
                "type": "architecture_deployability",
                "suggestion": "Design architecture for smooth deployment",
                "priority": "high"
            })
        
        elif other_agent_perspective == "Quality Assurance":
            suggestions.append({
                "type": "ci_cd_quality",
                "suggestion": "Integrate quality gates in CI/CD pipeline",
                "priority": "high"
            })
        
        elif other_agent_perspective == "Business Analyst":
            suggestions.append({
                "type": "operational_cost",
                "suggestion": "Optimize infrastructure for cost efficiency",
                "priority": "medium"
            })
        
        return suggestions
