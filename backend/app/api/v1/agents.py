"""
Agent API endpoints for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Agent API
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.8.1: สร้าง API Integration
"""

from fastapi import APIRouter, HTTPException, status
from typing import List, Optional
from pydantic import BaseModel
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/agents", tags=["agents"])


class AgentInfo(BaseModel):
    """Agent information"""
    agent_id: str
    name: str
    type: str
    status: str
    capabilities: List[str]


class AgentStatus(BaseModel):
    """Agent status"""
    agent_id: str
    status: str
    active_tasks: int
    total_tasks_completed: int
    last_activity: Optional[str] = None


class AgentConfig(BaseModel):
    """Agent configuration"""
    agent_id: str
    config: dict


class ActivateRequest(BaseModel):
    """Activate agent request"""
    agent_id: str


# In-memory agent registry (would be database in production)
_agent_registry = {
    "debate_critic": {
        "agent_id": "debate_critic",
        "name": "Debate Critic",
        "type": "debate",
        "status": "idle",
        "capabilities": ["critical_analysis", "argument_evaluation"]
    },
    "debate_advocate": {
        "agent_id": "debate_advocate",
        "name": "Debate Advocate",
        "type": "debate",
        "status": "idle",
        "capabilities": ["argument_construction", "evidence_gathering"]
    },
    "sro_processor": {
        "agent_id": "sro_processor",
        "name": "SRO Processor",
        "type": "processing",
        "status": "idle",
        "capabilities": ["sro_extraction", "json_validation"]
    },
    "system_coordinator": {
        "agent_id": "system_coordinator",
        "name": "System Coordinator",
        "type": "management",
        "status": "active",
        "capabilities": ["coordination", "monitoring"]
    }
}

_agent_status = {
    "debate_critic": {
        "status": "idle",
        "active_tasks": 0,
        "total_tasks_completed": 15,
        "last_activity": "2024-04-23T10:30:00Z"
    },
    "debate_advocate": {
        "status": "idle",
        "active_tasks": 0,
        "total_tasks_completed": 12,
        "last_activity": "2024-04-23T10:25:00Z"
    },
    "sro_processor": {
        "status": "active",
        "active_tasks": 2,
        "total_tasks_completed": 45,
        "last_activity": "2024-04-23T11:45:00Z"
    },
    "system_coordinator": {
        "status": "active",
        "active_tasks": 1,
        "total_tasks_completed": 120,
        "last_activity": "2024-04-23T11:50:00Z"
    }
}


@router.get("", response_model=List[AgentInfo])
@router.get("/", response_model=List[AgentInfo])
async def list_agents():
    """
    List available agents
    
    GET /agents
    """
    agents = []
    for agent_id, info in _agent_registry.items():
        agents.append(AgentInfo(
            agent_id=info["agent_id"],
            name=info["name"],
            type=info["type"],
            status=info["status"],
            capabilities=info["capabilities"]
        ))
    return agents


@router.post("/{agent_id}/activate", response_model=AgentInfo)
async def activate_agent(agent_id: str):
    """
    Activate an agent
    
    POST /agents/{agent_id}/activate
    """
    if agent_id not in _agent_registry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent '{agent_id}' not found"
        )
    
    _agent_registry[agent_id]["status"] = "active"
    _agent_status[agent_id]["status"] = "active"
    
    logger.info(f"Activated agent '{agent_id}'")
    
    return AgentInfo(
        agent_id=_agent_registry[agent_id]["agent_id"],
        name=_agent_registry[agent_id]["name"],
        type=_agent_registry[agent_id]["type"],
        status=_agent_registry[agent_id]["status"],
        capabilities=_agent_registry[agent_id]["capabilities"]
    )


@router.get("/{agent_id}/status", response_model=AgentStatus)
async def get_agent_status(agent_id: str):
    """
    Get agent status
    
    GET /agents/{agent_id}/status
    """
    if agent_id not in _agent_status:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent '{agent_id}' not found"
        )
    
    status_info = _agent_status[agent_id]
    
    return AgentStatus(
        agent_id=agent_id,
        status=status_info["status"],
        active_tasks=status_info["active_tasks"],
        total_tasks_completed=status_info["total_tasks_completed"],
        last_activity=status_info.get("last_activity")
    )


@router.post("/{agent_id}/configure", response_model=dict)
async def configure_agent(agent_id: str, config: AgentConfig):
    """
    Configure an agent
    
    POST /agents/{agent_id}/configure
    """
    if agent_id not in _agent_registry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent '{agent_id}' not found"
        )
    
    # In production, this would update the agent's configuration
    logger.info(f"Configured agent '{agent_id}' with config: {config.config}")
    
    return {
        "agent_id": agent_id,
        "status": "configured",
        "config_applied": True
    }
