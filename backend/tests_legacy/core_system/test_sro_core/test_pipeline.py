"""
Tests for SRO Pipeline Components

Reference: KRU_Architecture_Summary.md - Testing Guidelines
"""

import pytest
from core_system.pipeline.controller import PipelineController
from core_system.pipeline.message_bus import MessageBus
from core_system.pipeline.state_manager import StateManager


@pytest.fixture
def message_bus():
    return MessageBus()


@pytest.fixture
def state_manager():
    return StateManager()


class TestPipelineController:
    """Test PipelineController functionality"""
    
    @pytest.mark.asyncio
    async def test_execute_pipeline(self):
        """Test pipeline execution"""
        controller = PipelineController(None)
        
        tasks = [
            {"task_type": "test", "priority": 2, "payload": {"test": True}}
        ]
        
        execution_id = await controller.execute_pipeline("test_pipeline", tasks)
        
        assert execution_id is not None
        assert isinstance(execution_id, str)
    
    @pytest.mark.asyncio
    async def test_get_execution_status(self):
        """Test getting execution status"""
        controller = PipelineController(None)
        
        tasks = [
            {"task_type": "test", "priority": 2, "payload": {"test": True}}
        ]
        
        execution_id = await controller.execute_pipeline("test_pipeline", tasks)
        status = await controller.get_execution_status(execution_id)
        
        assert status is not None
        assert "status" in status
        assert "progress" in status
    
    @pytest.mark.asyncio
    async def test_cancel_execution(self):
        """Test execution cancellation"""
        controller = PipelineController(None)
        
        tasks = [
            {"task_type": "test", "priority": 2, "payload": {"test": True}}
        ]
        
        execution_id = await controller.execute_pipeline("test_pipeline", tasks)
        result = await controller.cancel_execution(execution_id)
        
        assert isinstance(result, bool)


class TestMessageBus:
    """Test MessageBus functionality"""
    
    @pytest.mark.asyncio
    async def test_publish_message(self, message_bus):
        """Test message publishing"""
        await message_bus.start()
        
        message_id = await message_bus.publish(
            topic="test.topic",
            payload={"message": "test"}
        )
        
        assert message_id is not None
        await message_bus.stop()
    
    @pytest.mark.asyncio
    async def test_subscribe_to_topic(self, message_bus):
        """Test topic subscription"""
        await message_bus.start()
        
        async def handler(message):
            pass
        
        subscription_id = await message_bus.subscribe("test.topic", handler)
        
        assert subscription_id is not None
        await message_bus.stop()
    
    @pytest.mark.asyncio
    async def test_send_command(self, message_bus):
        """Test command sending"""
        await message_bus.start()
        
        message_id = await message_bus.send_command(
            recipient_id="test_plugin",
            command="test_command",
            payload={"data": True}
        )
        
        assert message_id is not None
        await message_bus.stop()


class TestStateManager:
    """Test StateManager functionality"""
    
    @pytest.mark.asyncio
    async def test_save_and_get_state(self, state_manager):
        """Test state save and retrieve"""
        await state_manager.start()
        
        await state_manager.save_state("test_key", {"value": 123})
        result = await state_manager.get_state("test_key")
        
        assert result is not None
        assert result["value"] == 123
        await state_manager.stop()
    
    @pytest.mark.asyncio
    async def test_update_state(self, state_manager):
        """Test state update"""
        await state_manager.start()
        
        await state_manager.save_state("test_key", {"value": 123})
        success = await state_manager.update_state("test_key", {"value": 456})
        
        assert success is True
        await state_manager.stop()
    
    @pytest.mark.asyncio
    async def test_remove_state(self, state_manager):
        """Test state removal"""
        await state_manager.start()
        
        await state_manager.save_state("test_key", {"value": 123})
        success = await state_manager.remove_state("test_key")
        
        assert success is True
        await state_manager.stop()
