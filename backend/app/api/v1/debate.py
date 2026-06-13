"""
Debate API endpoints for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Debate API
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.8.1: สร้าง API Integration
"""

from fastapi import APIRouter, HTTPException, status
from typing import List, Optional, Dict, Any
from pydantic import BaseModel
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/debate", tags=["debate"])


class DebateStartRequest(BaseModel):
    """Start debate request"""
    topic: str
    participants: List[str]
    max_rounds: int = 3


class DebateStatus(BaseModel):
    """Debate status"""
    debate_id: str
    status: str
    current_round: int
    total_rounds: int
    participants: List[str]
    started_at: str


class ContributionRequest(BaseModel):
    """Contribution request"""
    debate_id: str
    agent_id: str
    content: str


class DebateResults(BaseModel):
    """Debate results"""
    debate_id: str
    status: str
    consensus: Optional[str]
    contributions: List[Dict[str, Any]]
    final_score: Optional[float]


# In-memory debate registry (would be database in production)
_debate_registry = {}


@router.post("/start", response_model=DebateStatus)
async def start_debate(request: DebateStartRequest):
    """
    Start a new debate
    
    POST /debate/start
    """
    import uuid
    from datetime import datetime
    
    debate_id = str(uuid.uuid4())
    
    debate = {
        "debate_id": debate_id,
        "topic": request.topic,
        "participants": request.participants,
        "max_rounds": request.max_rounds,
        "current_round": 0,
        "status": "active",
        "started_at": datetime.utcnow().isoformat(),
        "contributions": []
    }
    
    _debate_registry[debate_id] = debate
    
    logger.info(f"Started debate '{debate_id}' with topic: {request.topic}")
    
    return DebateStatus(
        debate_id=debate_id,
        status=debate["status"],
        current_round=debate["current_round"],
        total_rounds=debate["max_rounds"],
        participants=debate["participants"],
        started_at=debate["started_at"]
    )


@router.get("/{debate_id}/status", response_model=DebateStatus)
async def get_debate_status(debate_id: str):
    """
    Get debate status
    
    GET /debate/{debate_id}/status
    """
    if debate_id not in _debate_registry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Debate '{debate_id}' not found"
        )
    
    debate = _debate_registry[debate_id]
    
    return DebateStatus(
        debate_id=debate["debate_id"],
        status=debate["status"],
        current_round=debate["current_round"],
        total_rounds=debate["max_rounds"],
        participants=debate["participants"],
        started_at=debate["started_at"]
    )


@router.post("/{debate_id}/contribute", response_model=dict)
async def add_contribution(debate_id: str, request: ContributionRequest):
    """
    Add a contribution to a debate
    
    POST /debate/{debate_id}/contribute
    """
    if debate_id not in _debate_registry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Debate '{debate_id}' not found"
        )
    
    debate = _debate_registry[debate_id]
    
    if request.agent_id not in debate["participants"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Agent '{request.agent_id}' is not a participant"
        )
    
    contribution = {
        "agent_id": request.agent_id,
        "content": request.content,
        "timestamp": debate["current_round"]
    }
    
    debate["contributions"].append(contribution)
    
    logger.info(f"Added contribution from '{request.agent_id}' to debate '{debate_id}'")
    
    return {
        "debate_id": debate_id,
        "status": "contribution_added",
        "contribution": contribution
    }


@router.get("/{debate_id}/results", response_model=DebateResults)
async def get_debate_results(debate_id: str):
    """
    Get debate results
    
    GET /debate/{debate_id}/results
    """
    if debate_id not in _debate_registry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Debate '{debate_id}' not found"
        )
    
    debate = _debate_registry[debate_id]
    
    # Calculate a simple consensus score based on contributions
    if debate["contributions"]:
        final_score = len(debate["contributions"]) / (debate["max_rounds"] * len(debate["participants"]))
        consensus = f"Consensus reached with {final_score:.2f} score"
    else:
        final_score = None
        consensus = None
    
    return DebateResults(
        debate_id=debate_id,
        status=debate["status"],
        consensus=consensus,
        contributions=debate["contributions"],
        final_score=final_score
    )
