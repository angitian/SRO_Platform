"""
Tests for KRU Plugin Components

Reference: KRU_Architecture_Summary.md - Testing Guidelines
"""

import pytest
from plugins.kru.kru_plugin import KRUPlugin
from plugins.kru.document_processor import KRUDocumentProcessor
from plugins.kru.sro_extractor import KRUSROExtractor


class TestKRUPlugin:
    """Test KRUPlugin functionality"""
    
    @pytest.fixture
    def kru_plugin(self):
        return KRUPlugin()
    
    @pytest.mark.asyncio
    async def test_kru_plugin_initialization(self, kru_plugin):
        """Test KRU plugin initialization"""
        await kru_plugin.initialize()
        
        assert kru_plugin.is_initialized is True
    
    @pytest.mark.asyncio
    async def test_kru_plugin_start_stop(self, kru_plugin):
        """Test KRU plugin start and stop"""
        await kru_plugin.initialize()
        await kru_plugin.start()
        
        assert kru_plugin.is_running is True
        
        await kru_plugin.stop()
        assert kru_plugin.is_running is False
    
    @pytest.mark.asyncio
    async def test_process_document(self, kru_plugin):
        """Test document processing"""
        await kru_plugin.initialize()
        
        document = {
            "id": "doc_1",
            "title": "Test Document",
            "content": "Test content for processing"
        }
        
        result = await kru_plugin.process_document(document)
        
        assert result is not None
    
    @pytest.mark.asyncio
    async def test_extract_sros(self, kru_plugin):
        """Test SRO extraction"""
        await kru_plugin.initialize()
        
        document = {
            "id": "doc_1",
            "content": "Students learn about biology."
        }
        
        result = await kru_plugin.extract_sros(document)
        
        assert result is not None


class TestKRUDocumentProcessor:
    """Test KRUDocumentProcessor functionality"""
    
    @pytest.fixture
    def processor(self):
        return KRUDocumentProcessor()
    
    @pytest.mark.asyncio
    async def test_process_document(self, processor):
        """Test document processing"""
        document = {
            "id": "doc_1",
            "content": "Lesson plan content here"
        }
        
        result = await processor.process_document(document)
        
        assert result is not None
    
    @pytest.mark.asyncio
    async def test_extract_content(self, processor):
        """Test content extraction"""
        document = {
            "id": "doc_1",
            "title": "Test",
            "content": "Content"
        }
        
        result = await processor.extract_content(document)
        
        assert result is not None


class TestKRUSROExtractor:
    """Test KRUSROExtractor functionality"""
    
    @pytest.fixture
    def extractor(self):
        return KRUSROExtractor()
    
    @pytest.mark.asyncio
    async def test_extract_sros(self, extractor):
        """Test SRO extraction"""
        document = {
            "content": "Students learn biology in Grade 10"
        }
        
        result = await extractor.extract_sros(document)
        
        assert result is not None
