"""
Base Debate Agent for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Base Debate Agent
Reference: ORCHESTRATION_LOGIC.md - Agent Types and Roles
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.2.2: สร้าง Specialized Debate Agents
"""

from typing import Dict, Any, Optional
import logging

from ...base_agent import BaseAgent
from ..agent_capabilities import AgentCapabilities, CapabilityType
from . import AgentRole, AgentPersona

logger = logging.getLogger(__name__)


class BaseDebateAgent(BaseAgent):
    """
    Base class for specialized debate agents
    
    Implements:
    - Perspective-specific prompt templates
    - Argument generation logic
    - Evidence-based reasoning
    - Collaboration protocols
    """
    
    def __init__(
        self,
        agent_id: str,
        role: AgentRole,
        persona: AgentPersona,
        perspective_name: str,
        domain_knowledge: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            agent_id=agent_id,
            agent_type="DEBATE"
        )
        
        self._role = role
        self._persona = persona
        self._perspective_name = perspective_name
        self._domain_knowledge = domain_knowledge or {}
        self._capabilities = AgentCapabilities(agent_id)
        
        # Initialize perspective-specific capabilities
        self._initialize_perspective_capabilities()
        
        logger.info(f"BaseDebateAgent '{agent_id}' created with role '{role}' and persona '{persona}'")
    
    def _initialize_perspective_capabilities(self) -> None:
        """Initialize perspective-specific capabilities"""
        # Add debate-specific capabilities
        self._capabilities.add_capability(
            self._capabilities.Capability(
                name=f"{self._perspective_name}_argumentation",
                capability_type=CapabilityType.ANALYSIS,
                enabled=True,
                priority=9,
                resource_cost=1.0,
                max_concurrent=5
            )
        )
        
        self._capabilities.add_capability(
            self._capabilities.Capability(
                name=f"{self._perspective_name}_evidence",
                capability_type=CapabilityType.ANALYSIS,
                enabled=True,
                priority=8,
                resource_cost=1.5,
                max_concurrent=3
            )
        )
        
        self._capabilities.add_capability(
            self._capabilities.Capability(
                name=f"{self._perspective_name}_collaboration",
                capability_type=CapabilityType.COORDINATION,
                enabled=True,
                priority=7,
                resource_cost=0.5,
                max_concurrent=10
            )
        )
    
    def get_role(self) -> AgentRole:
        """Get agent role"""
        return self._role
    
    def get_persona(self) -> AgentPersona:
        """Get agent persona"""
        return self._persona
    
    def get_perspective_name(self) -> str:
        """Get perspective name"""
        return self._perspective_name
    
    def get_domain_knowledge(self) -> Dict[str, Any]:
        """Get domain knowledge"""
        return self._domain_knowledge
    
    def add_domain_knowledge(self, key: str, value: Any) -> None:
        """
        Add domain knowledge
        
        Args:
            key: Knowledge key
            value: Knowledge value
        """
        self._domain_knowledge[key] = value
        logger.debug(f"Added domain knowledge '{key}' to agent '{self._agent_id}'")
    
    async def generate_argument(
        self,
        topic: str,
        context: Dict[str, Any],
        previous_arguments: Optional[list] = None
    ) -> Dict[str, Any]:
        """
        Generate argument for debate
        
        Args:
            topic: Debate topic
            context: Debate context
            previous_arguments: Previous arguments in debate
        
        Returns:
            Generated argument
        """
        # Build perspective-specific prompt
        prompt = self._build_perspective_prompt(topic, context, previous_arguments)
        
        # Generate argument using persona-specific approach
        argument = await self._generate_perspective_argument(prompt, context)
        
        # Add evidence
        argument['evidence'] = await self._generate_evidence(topic, context)
        
        # Add confidence score
        argument['confidence'] = self._calculate_argument_confidence(argument)
        
        return argument
    
    def _build_perspective_prompt(
        self,
        topic: str,
        context: Dict[str, Any],
        previous_arguments: Optional[list] = None
    ) -> str:
        """
        Build perspective-specific prompt
        
        Args:
            topic: Debate topic
            context: Debate context
            previous_arguments: Previous arguments
        
        Returns:
            Perspective-specific prompt
        """
        # Base prompt template
        prompt = f"""
As a {self._perspective_name} with a {self._persona.value} perspective, please provide your analysis on:

Topic: {topic}

Context: {context.get('description', '')}
"""
        
        # Add previous arguments if available
        if previous_arguments:
            prompt += "\n\nPrevious arguments:\n"
            for i, arg in enumerate(previous_arguments, 1):
                prompt += f"{i}. {arg.get('perspective', 'Unknown')}: {arg.get('main_point', '')}\n"
        
        # Add perspective-specific guidance
        prompt += self._get_perspective_guidance()
        
        return prompt
    
    def _get_perspective_guidance(self) -> str:
        """
        Get perspective-specific guidance
        
        Returns:
            Guidance string
        """
        # Override in subclasses
        return "\n\nPlease provide a clear, evidence-based argument from your perspective."
    
    async def _generate_perspective_argument(self, prompt: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate perspective-specific argument
        
        Args:
            prompt: Perspective prompt
            context: Debate context
        
        Returns:
            Generated argument
        """
        # Override in subclasses
        return {
            "perspective": self._perspective_name,
            "main_point": "Argument from perspective",
            "supporting_points": [],
            "reasoning": ""
        }
    
    async def _generate_evidence(self, topic: str, context: Dict[str, Any]) -> list:
        """
        Generate evidence for argument
        
        Args:
            topic: Debate topic
            context: Debate context
        
        Returns:
            List of evidence
        """
        # Override in subclasses
        return []
    
    def _calculate_argument_confidence(self, argument: Dict[str, Any]) -> float:
        """
        Calculate argument confidence score
        
        Args:
            argument: Generated argument
        
        Returns:
            Confidence score (0-1)
        """
        # Base confidence
        confidence = 0.7
        
        # Adjust based on evidence
        evidence = argument.get('evidence', [])
        if evidence:
            confidence += 0.1 * min(len(evidence), 5) / 5
        
        # Adjust based on supporting points
        supporting = argument.get('supporting_points', [])
        if supporting:
            confidence += 0.1 * min(len(supporting), 3) / 3
        
        return min(confidence, 1.0)
    
    async def collaborate(
        self,
        other_agent_perspective: str,
        topic: str,
        shared_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Collaborate with another agent
        
        Args:
            other_agent_perspective: Other agent's perspective
            topic: Debate topic
            shared_context: Shared context
        
        Returns:
            Collaboration result
        """
        collaboration = {
            "agent_id": self._agent_id,
            "perspective": self._perspective_name,
            "collaborating_with": other_agent_perspective,
            "topic": topic,
            "collaboration_type": "integration",
            "suggestions": []
        }
        
        # Generate integration suggestions
        suggestions = await self._generate_collaboration_suggestions(
            other_agent_perspective,
            topic,
            shared_context
        )
        collaboration['suggestions'] = suggestions
        
        return collaboration
    
    async def _generate_collaboration_suggestions(
        self,
        other_agent_perspective: str,
        topic: str,
        context: Dict[str, Any]
    ) -> list:
        """
        Generate collaboration suggestions
        
        Args:
            other_agent_perspective: Other agent's perspective
            topic: Debate topic
            context: Context
        
        Returns:
            List of suggestions
        """
        # Override in subclasses
        return []
    
    async def debate_contribution(self, debate_context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Contribute to debate (required by ORCHESTRATION_LOGIC.md)
        
        Args:
            debate_context: Debate context
        
        Returns:
            Debate contribution
        """
        topic = debate_context.get('topic', '')
        context = debate_context.get('context', {})
        previous_arguments = debate_context.get('previous_arguments', [])
        
        # Generate argument
        argument = await self.generate_argument(topic, context, previous_arguments)
        
        contribution = {
            "agent_id": self._agent_id,
            "role": self._role.value,
            "persona": self._persona.value,
            "perspective": self._perspective_name,
            "argument": argument,
            "confidence": argument.get('confidence', 0.7)
        }
        
        return contribution
