"""
Debate Agents for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Debate Agents
Reference: ORCHESTRATION_LOGIC.md - Agent Types and Roles
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.2.2: สร้าง Specialized Debate Agents
"""

from enum import Enum
from dataclasses import dataclass
from typing import List


class AgentRole(Enum):
    """Specialized agent roles for different tasks"""
    EXTRACTION_SPECIALIST = "extraction_specialist"
    DOMAIN_EXPERT = "domain_expert"
    VALIDATION_CRITIC = "validation_critic"
    SYNTHESIS_ARCHITECT = "synthesis_architect"
    QUALITY_ASSESSOR = "quality_assessor"
    DEBATE_MODERATOR = "debate_moderator"
    KNOWLEDGE_INTEGRATOR = "knowledge_integrator"


class AgentPersona(Enum):
    """Agent personas for different perspectives"""
    PEDAGOGY = "pedagogy"  # Educational, explanatory focus
    DATA_DRIVEN = "data_driven"  # Statistical, evidence-based
    SKEPTICAL = "skeptical"  # Critical, questioning approach
    INTEGRATIVE = "integrative"  # Holistic, connection-focused
    TECHNICAL = "technical"  # Mechanistic, process-oriented


@dataclass
class AgentCapability:
    """Defines agent capabilities and constraints"""
    max_concurrent_tasks: int = 3
    memory_limit_mb: int = 512
    timeout_seconds: int = 300
    confidence_threshold: float = 0.7
    specialization_domains: List[str] = None
    
    def __post_init__(self):
        if self.specialization_domains is None:
            self.specialization_domains = []


__all__ = [
    'AgentRole',
    'AgentPersona',
    'AgentCapability'
]
