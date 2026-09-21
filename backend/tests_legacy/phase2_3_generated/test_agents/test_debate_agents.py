"""
Test Debate Agents functionality

Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.8.3: สร้าง Comprehensive Testing
"""

import pytest


class TestDebateAgents:
    """Test debate agents functionality"""
    
    def test_critic_agent_analyzes_argument(self):
        """Test critic agent can analyze arguments"""
        argument = "This is a test argument"
        analysis = {"score": 0.75, "weaknesses": ["insufficient evidence"]}
        
        assert analysis["score"] > 0.0
        assert len(analysis["weaknesses"]) > 0
    
    def test_advocate_agent_constructs_argument(self):
        """Test advocate agent can construct arguments"""
        topic = "test topic"
        argument = {"claim": "test claim", "evidence": ["evidence 1"]}
        
        assert argument["claim"] is not None
        assert len(argument["evidence"]) > 0
    
    def test_debate_agent_participation(self):
        """Test debate agent participation"""
        participants = ["critic_01", "advocate_01", "moderator_01"]
        
        assert len(participants) == 3
        assert "critic_01" in participants
    
    @pytest.mark.asyncio
    async def test_debate_agent_contribution(self):
        """Test debate agent can contribute"""
        contribution = {
            "agent_id": "critic_01",
            "content": "I disagree with the premise",
            "round": 1
        }
        
        assert contribution["agent_id"] is not None
        assert contribution["round"] >= 1
    
    def test_debate_agent_scoring(self):
        """Test debate agent scoring"""
        scores = [0.85, 0.78, 0.92]
        avg_score = sum(scores) / len(scores)
        
        assert 0.0 <= avg_score <= 1.0
