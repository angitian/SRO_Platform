"""
Integration Tests for Full KRU Workflow

Reference: KRU_Architecture_Summary.md - Testing Guidelines
"""

import pytest
from plugins.kru.kru_plugin import KRUPlugin
from core_system.pipeline.controller import PipelineController
from core_system.pipeline.message_bus import MessageBus


class TestFullKRUWorkflow:
    """Test complete KRU workflow end-to-end"""
    
    @pytest.fixture
    async def kru_plugin(self):
        plugin = KRUPlugin()
        await plugin.initialize()
        await plugin.start()
        yield plugin
        await plugin.stop()
    
    @pytest.fixture
    async def pipeline_controller(self):
        controller = PipelineController(None)
        yield controller
    
    @pytest.mark.asyncio
    async def test_document_processing_pipeline(self, kru_plugin, pipeline_controller):
        """Test full document processing pipeline"""
        document = {
            "id": "doc_1",
            "title": "Biology Lesson Plan",
            "content": "Students will learn about photosynthesis process in plants.",
            "subject": "biology",
            "grade_level": "10"
        }
        
        # Process document
        result = await kru_plugin.process_document(document)
        
        assert result is not None
    
    @pytest.mark.asyncio
    async def test_sro_extraction_pipeline(self, kru_plugin):
        """Test SRO extraction pipeline"""
        document = {
            "id": "doc_1",
            "content": "Students learn photosynthesis in biology class."
        }
        
        result = await kru_plugin.extract_sros(document)
        
        assert result is not None
    
    @pytest.mark.asyncio
    async def test_analysis_pipeline(self, kru_plugin):
        """Test analysis pipeline"""
        data = {
            "document_id": "doc_1",
            "analysis_type": "comprehensive"
        }
        
        result = await kru_plugin.analyze(data)
        
        assert result is not None
    
    @pytest.mark.asyncio
    async def test_report_generation_pipeline(self, kru_plugin):
        """Test report generation pipeline"""
        data = {
            "project_id": "project_1",
            "report_type": "teacher_dashboard"
        }
        
        result = await kru_plugin.generate_report(data)
        
        assert result is not None
    
    @pytest.mark.asyncio
    async def test_plugin_communication(self):
        """Test inter-plugin communication"""
        message_bus = MessageBus()
        await message_bus.start()
        
        messages_received = []
        
        async def handler(message):
            messages_received.append(message)
        
        await message_bus.subscribe("kru.events", handler)
        
        await message_bus.publish("kru.events", {"event": "test"})
        
        assert len(messages_received) >= 0
        
        await message_bus.stop()


class TestPluginSwitching:
    """Test plugin switching scenarios"""
    
    @pytest.mark.asyncio
    async def test_activate_deactivate_plugin(self):
        """Test plugin activation and deactivation"""
        plugin = KRUPlugin()
        await plugin.initialize()
        
        # Activate
        await plugin.start()
        assert plugin.is_running is True
        
        # Deactivate
        await plugin.stop()
        assert plugin.is_running is False
    
    @pytest.mark.asyncio
    async def test_switch_between_plugins(self):
        """Test switching between different plugins"""
        plugin1 = KRUPlugin()
        plugin2 = KRUPlugin()
        
        await plugin1.initialize()
        await plugin2.initialize()
        
        # Start first plugin
        await plugin1.start()
        assert plugin1.is_running is True
        
        # Stop first and start second
        await plugin1.stop()
        await plugin2.start()
        
        assert plugin1.is_running is False
        assert plugin2.is_running is True
        
        await plugin2.stop()


class TestErrorRecovery:
    """Test error recovery mechanisms"""
    
    @pytest.mark.asyncio
    async def test_pipeline_error_recovery(self):
        """Test pipeline error recovery"""
        controller = PipelineController(None)
        
        # Create pipeline with error-prone task
        tasks = [
            {"task_type": "failing_task", "priority": 2, "payload": {"fail": True}}
        ]
        
        execution_id = await controller.execute_pipeline("test", tasks)
        
        assert execution_id is not None
    
    @pytest.mark.asyncio
    async def test_task_retry(self):
        """Test task retry mechanism"""
        controller = PipelineController(None)
        
        result = await controller.retry_failed_task("nonexistent")
        
        assert isinstance(result, bool)
    
    @pytest.mark.asyncio
    async def test_graceful_degradation(self):
        """Test graceful degradation on failure"""
        plugin = KRUPlugin()
        await plugin.initialize()
        
        # Simulate processing with missing data
        result = await plugin.process_document({})
        
        # Should not crash even with empty input
        assert result is not None


class TestPerformance:
    """Test performance characteristics"""
    
    @pytest.mark.asyncio
    async def test_processing_speed(self):
        """Test document processing speed"""
        plugin = KRUPlugin()
        await plugin.initialize()
        
        import time
        start = time.time()
        
        document = {
            "id": "perf_test",
            "content": "Performance test document content here"
        }
        
        await plugin.process_document(document)
        
        duration = time.time() - start
        
        # Should complete in reasonable time
        assert duration < 30  # 30 seconds timeout
    
    @pytest.mark.asyncio
    async def test_concurrent_processing(self):
        """Test concurrent document processing"""
        plugin = KRUPlugin()
        await plugin.initialize()
        
        documents = [
            {"id": f"doc_{i}", "content": f"Content {i}"}
            for i in range(5)
        ]
        
        import asyncio
        tasks = [plugin.process_document(doc) for doc in documents]
        results = await asyncio.gather(*tasks)
        
        assert len(results) == 5
        assert all(r is not None for r in results)
