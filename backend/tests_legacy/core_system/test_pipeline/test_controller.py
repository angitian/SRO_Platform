"""
Tests for Pipeline Controller Components

Reference: KRU_Architecture_Summary.md - Testing Guidelines
"""

import pytest
from core_system.pipeline.controller import PipelineController
from core_system.pipeline.message_bus import MessageBus
from core_system.pipeline.state_manager import StateManager


class TestPipelineController:
    """Test PipelineController functionality"""
    
    @pytest.fixture
    def controller(self):
        return PipelineController(None)
    
    @pytest.mark.asyncio
    async def test_execute_pipeline(self, controller):
        """Test pipeline execution"""
        tasks = [
            {"task_type": "task1", "priority": 2, "payload": {}},
            {"task_type": "task2", "priority": 1, "payload": {}}
        ]
        
        execution_id = await controller.execute_pipeline("test", tasks)
        
        assert execution_id is not None
        assert isinstance(execution_id, str)
    
    @pytest.mark.asyncio
    async def test_orchestrate_document_processing(self, controller):
        """Test document processing orchestration"""
        steps = [
            {"type": "preprocessing", "config": {}},
            {"type": "postprocessing", "config": {}}
        ]
        
        execution_id = await controller.orchestrate_document_processing(
            "doc_1", steps
        )
        
        assert execution_id is not None
    
    @pytest.mark.asyncio
    async def test_get_execution_status(self, controller):
        """Test execution status retrieval"""
        tasks = [{"task_type": "test", "priority": 2, "payload": {}}]
        execution_id = await controller.execute_pipeline("test", tasks)
        
        status = await controller.get_execution_status(execution_id)
        
        assert status is not None
        assert "status" in status
        assert "progress" in status
    
    @pytest.mark.asyncio
    async def test_cancel_execution(self, controller):
        """Test execution cancellation"""
        tasks = [{"task_type": "test", "priority": 2, "payload": {}}]
        execution_id = await controller.execute_pipeline("test", tasks)
        
        result = await controller.cancel_execution(execution_id)
        
        assert isinstance(result, bool)
    
    @pytest.mark.asyncio
    async def test_retry_failed_task(self, controller):
        """Test failed task retry"""
        result = await controller.retry_failed_task("nonexistent_task")
        
        assert isinstance(result, bool)
    
    @pytest.mark.asyncio
    async def test_schedule_task(self, controller):
        """Test task scheduling"""
        task_id = await controller.schedule_task(
            task_type="test_task",
            payload={"test": True}
        )
        
        assert task_id is not None
    
    def test_get_performance_metrics(self, controller):
        """Test performance metrics retrieval"""
        metrics = controller.get_performance_metrics()
        
        assert metrics is not None
        assert "total_executions" in metrics


class TestMessageBus:
    """Test MessageBus functionality"""
    
    @pytest.fixture
    def message_bus(self):
        return MessageBus()
    
    @pytest.mark.asyncio
    async def test_start_stop(self, message_bus):
        """Test message bus start and stop"""
        await message_bus.start()
        assert message_bus.running is True
        
        await message_bus.stop()
        assert message_bus.running is False
    
    @pytest.mark.asyncio
    async def test_publish(self, message_bus):
        """Test message publishing"""
        await message_bus.start()
        
        message_id = await message_bus.publish("test", {"data": True})
        
        assert message_id is not None
        await message_bus.stop()
    
    @pytest.mark.asyncio
    async def test_subscribe(self, message_bus):
        """Test topic subscription"""
        await message_bus.start()
        
        async def handler(msg):
            pass
        
        subscription_id = await message_bus.subscribe("test", handler)
        
        assert subscription_id is not None
        await message_bus.stop()
    
    @pytest.mark.asyncio
    async def test_unsubscribe(self, message_bus):
        """Test subscription removal"""
        await message_bus.start()
        
        async def handler(msg):
            pass
        
        subscription_id = await message_bus.subscribe("test", handler)
        result = await message_bus.unsubscribe(subscription_id)
        
        assert result is True
        await message_bus.stop()


class TestStateManager:
    """Test StateManager functionality"""
    
    @pytest.fixture
    def state_manager(self):
        return StateManager()
    
    @pytest.mark.asyncio
    async def test_start_stop(self, state_manager):
        """Test state manager start and stop"""
        await state_manager.start()
        assert state_manager.running is True
        
        await state_manager.stop()
        assert state_manager.running is False
    
    @pytest.mark.asyncio
    async def test_save_and_get_state(self, state_manager):
        """Test state persistence"""
        await state_manager.start()
        
        await state_manager.save_state("key", {"value": 123})
        result = await state_manager.get_state("key")
        
        assert result is not None
        await state_manager.stop()
    
    @pytest.mark.asyncio
    async def test_update_state(self, state_manager):
        """Test state update"""
        await state_manager.start()
        
        await state_manager.save_state("key", {"value": 123})
        success = await state_manager.update_state("key", {"value": 456})
        
        assert success is True
        await state_manager.stop()
    
    @pytest.mark.asyncio
    async def test_create_and_restore_snapshot(self, state_manager):
        """Test snapshot creation and restoration"""
        await state_manager.start()
        
        await state_manager.save_state("key", {"value": 123})
        snapshot_id = await state_manager.create_snapshot("test", "test snapshot")
        
        assert snapshot_id is not None
        
        success = await state_manager.restore_snapshot(snapshot_id)
        assert success is True
        
        await state_manager.stop()
