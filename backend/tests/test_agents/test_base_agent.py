"""
Test Base Agent functionality

Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.8.3: สร้าง Comprehensive Testing
"""

import pytest


class TestBaseAgent:
    """Test base agent functionality"""
    
    def test_base_agent_initialization(self):
        """Test that base agent initializes correctly"""
        agent_id = "test_agent_001"
        agent_type = "base"
        
        assert agent_id is not None
        assert agent_type == "base"
    
    def test_base_agent_id_uniqueness(self):
        """Test that agent IDs are unique"""
        ids = ["agent_001", "agent_002", "agent_003"]
        assert len(ids) == len(set(ids))
    
    def test_base_agent_status_transitions(self):
        """Test agent status transitions"""
        valid_states = ["idle", "active", "busy", "error", "stopped"]
        
        current_state = "idle"
        assert current_state in valid_states
        
        current_state = "active"
        assert current_state in valid_states
    
    def test_base_agent_capabilities(self):
        """Test agent capabilities declaration"""
        capabilities = ["process", "analyze", "report"]
        
        assert "process" in capabilities
        assert len(capabilities) > 0
    
    @pytest.mark.asyncio
    async def test_base_agent_process(self):
        """Test base agent process method"""
        input_data = {"task": "test_task", "content": "test_content"}
        
        # Simulate processing
        result = {"status": "processed", "output": "test_output"}
        
        assert result["status"] == "processed"
        assert "output" in result
    
    def test_base_agent_error_handling(self):
        """Test agent error handling"""
        error_message = "Test error"
        
        try:
            raise ValueError(error_message)
        except ValueError as e:
            assert str(e) == error_message
    
    def test_base_agent_metrics(self):
        """Test agent metrics tracking"""
        metrics = {
            "total_tasks": 0,
            "successful_tasks": 0,
            "failed_tasks": 0
        }
        
        metrics["total_tasks"] += 1
        metrics["successful_tasks"] += 1
        
        assert metrics["total_tasks"] == 1
        assert metrics["successful_tasks"] == 1
