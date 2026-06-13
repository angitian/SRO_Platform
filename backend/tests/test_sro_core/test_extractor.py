"""
Tests for SRO Extraction Components

Reference: KRU_Architecture_Summary.md - Testing Guidelines
"""

import pytest
from plugins.kru.sro_extractor import KRUSROExtractor
from plugins.kru.education_entities import EducationEntityRecognizer


@pytest.fixture
def extractor():
    return KRUSROExtractor()


class TestKRUSROExtractor:
    """Test KRUSROExtractor functionality"""
    
    @pytest.mark.asyncio
    async def test_extract_sros_from_document(self, extractor):
        """Test basic SRO extraction from document"""
        document = {
            "id": "doc_1",
            "title": "Lesson Plan",
            "content": "Students learn about photosynthesis in biology class.",
            "subject": "biology"
        }
        
        result = await extractor.extract_sros(document)
        
        assert result is not None
        assert result.success is True
        assert hasattr(result, 'sros')
        assert hasattr(result, 'metadata')
    
    @pytest.mark.asyncio
    async def test_extract_learning_objectives(self, extractor):
        """Test learning objective extraction"""
        content = "Students will be able to explain photosynthesis process."
        
        result = await extractor.extract_learning_objectives(content)
        
        assert result is not None
    
    @pytest.mark.asyncio
    async def test_extract_assessment_relationships(self, extractor):
        """Test assessment relationship extraction"""
        assessment_data = {
            "questions": ["What is photosynthesis?"],
            "learning_objectives": ["Explain photosynthesis"]
        }
        
        result = await extractor.extract_assessment_relationships(assessment_data)
        
        assert result is not None
    
    @pytest.mark.asyncio
    async def test_extract_student_performance(self, extractor):
        """Test student performance extraction"""
        performance_data = {
            "student_id": "student_1",
            "score": 85,
            "subject": "biology"
        }
        
        result = await extractor.extract_student_performance(performance_data)
        
        assert result is not None
    
    @pytest.mark.asyncio
    async def test_validate_sro(self, extractor):
        """Test SRO validation"""
        sro = {
            "subject": "Student",
            "relationship": "learns",
            "object": "Photosynthesis"
        }
        
        is_valid = await extractor.validate_sro(sro)
        
        assert isinstance(is_valid, bool)


class TestEducationEntityRecognizer:
    """Test EducationEntityRecognizer functionality"""
    
    @pytest.fixture
    def recognizer(self):
        return EducationEntityRecognizer()
    
    @pytest.mark.asyncio
    async def test_recognize_entities(self, recognizer):
        """Test entity recognition"""
        text = "Students learn photosynthesis in Grade 10 Biology."
        
        result = await recognizer.recognize_entities(text)
        
        assert result is not None
    
    @pytest.mark.asyncio
    async def test_map_to_competency_framework(self, recognizer):
        """Test competency framework mapping"""
        entities = [{"text": "photosynthesis", "type": "concept"}]
        
        result = await recognizer.map_to_competency_framework(entities)
        
        assert result is not None
    
    @pytest.mark.asyncio
    async def test_detect_curriculum_alignment(self, recognizer):
        """Test curriculum alignment detection"""
        content = "This lesson covers basic biology concepts."
        
        result = await recognizer.detect_curriculum_alignment(content)
        
        assert result is not None
