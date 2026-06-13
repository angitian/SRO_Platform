"""
KRU Education Entities for SRO App V2
Education entity recognition and mapping system for KRU architecture

Reference: KRU_Architecture_Summary.md - Database Schema, API Endpoints, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
import re
from typing import Dict, List, Optional, Any
from datetime import datetime, timezone
from dataclasses import dataclass
from enum import Enum

class CompetencyFramework(Enum):
    """Competency frameworks"""
    THAI_CORE_CURRICULUM = "thai_core_curriculum"
    OBEC_STANDARDS = "obec_standards"
    INTERNATIONAL_BACCALAUREATE = "ib"
    CAMBRIDGE = "cambridge"
    COMMON_CORE = "common_core"
    NEXT_GENERATION = "next_generation"

class TaxonomyType(Enum):
    """Educational taxonomy types"""
    BLOOM = "bloom"
    WEBB_DEPTH_OF_KNOWLEDGE = "webb_dok"
    MARZANO = "marzano"
    SOLO = "solo"
    ANDERSON_KRATHWOHL = "anderson_krathwohl"

logger = logging.getLogger(__name__)


class EntityType(Enum):
    """Types of educational entities"""
    SUBJECT = "subject"
    GRADE_LEVEL = "grade_level"
    COMPETENCY = "competency"
    SKILL = "skill"
    STANDARD = "standard"
    CONCEPT = "concept"
    VOCABULARY = "vocabulary"
    ASSESSMENT_METHOD = "assessment_method"
    TEACHING_STRATEGY = "teaching_strategy"
    LEARNING_RESOURCE = "learning_resource"




@dataclass
class RecognizedEntity:
    """Recognized educational entity"""
    entity_type: EntityType
    entity_id: str
    text: str
    confidence: float
    metadata: Dict[str, Any]
    source_position: int


@dataclass
class MappedStandard:
    """Mapped curriculum standard"""
    standard_id: str
    standard_code: str
    description: str
    subject: str
    grade_level: str
    competency_area: str
    alignment_score: float
    evidence: str


@dataclass
class CompetencyMapping:
    """Mapped competency"""
    competency_id: str
    competency_name: str
    framework: CompetencyFramework
    level: int
    description: str
    alignment_score: float
    evidence: str


@dataclass
class TaxonomyLevel:
    """Educational taxonomy level"""
    taxonomy_type: TaxonomyType
    level: str
    description: str
    keywords: List[str]
    confidence: float


@dataclass
class EntityRecognitionResult:
    """Result of entity recognition"""
    success: bool
    entities: List[RecognizedEntity]
    mapped_standards: List[MappedStandard]
    competency_mappings: List[CompetencyMapping]
    taxonomy_levels: List[TaxonomyLevel]
    metadata: Dict[str, Any]
    confidence_score: float
    processing_time: float


class EducationEntityRecognizer:
    """Education entity recognition and mapping system"""
    
    def __init__(self):
        # Thai curriculum standards mapping
        self.thai_curriculum_standards = {
            "ความรู้พื้นฐาน": {
                "ภาษาไทย": ["การอ่าน", "การเขียน", "การฟัง", "การพูด", "ภาษาใช้"],
                "คณิตศาสตร์": ["จำนวนและการดำเนินการ", "การวัด", "เรขาคณิต", "พีชคณิต", "สถิติ"],
                "วิทยาศาสตร์": ["ชีววิทยา", "เคมี", "ฟิสิกส์", "วิทยาศาสตร์โลก", "วิทยาศาสตร์ดาราศาสตร์"],
                "สังคมศึกษา": ["ประวัติศาสตร์", "ภูมิศาสตร์", "พลเมือง", "เศรษฐศาสตร์", "สังคมวิทยา"],
                "สุขศึกษา": ["สุขภาพร่างกาย", "สุขภาพจิต", "สุขอนามัย", "ความปลอดภัย", "สิ่งแวดล้อม"],
                "ศิลปะ": ["ศิลปะทัศนศึกษา", "ดนตรี", "นาฏศิลป์", "ศิลปะประยุกต์", "นาฏศิลป์ไทย"],
                "การงานอาชีพ": ["เทคโนโลยี", "คอมพิวเตอร์", "ช่าง", "อุตสาหกรรม", "เกษตรกรรม"],
                "ภาษาต่างประเทศ": ["ภาษาอังกฤษ", "ภาษาจีน", "ภาษาญี่ปุ่น", "ภาษาฝรั่งเศส", "ภาษาเยอรมัน"]
            },
            "ทักษะกระบวนการ": {
                "การคิด": ["การคิดวิเคราะห์", "การคิดสังเคราะห์", "การคิดสร้างสรรค์", "การคิดวิจารณ์", "การแก้ปัญหา"],
                "การวิจัย": ["การสืบค้นข้อมูล", "การวิเคราะห์ข้อมูล", "การสรุปผล", "การนำเสนอ", "การประเมิน"],
                "การสื่อสาร": ["การพูด", "การฟัง", "การอ่าน", "การเขียน", "การนำเสนอ"],
                "การทำงานร่วมกัน": ["การทำงานเป็นทีม", "การแบ่งปัน", "การรับฟังความคิดเห็น", "การแก้ไขข้อขัดแย้ง", "การสนับสนุนซึ่งกันและกัน"],
                "การจัดการตน": ["การวางแผน", "การจัดการเวลา", "การควบคุมอารมณ์", "การพัฒนาตนเอง", "การประเมินตนเอง"]
            },
            "ลักษณะนิสัย": {
                "คุณธรรม": ["ความซื่อสัตย์", "ความรับผิดชอบ", "ความมีวินัย", "ความเสียสละ", "ความกรุณา"],
                "ค่านิยม": ["ความรักชาติบ้านเกิด", "ความภูมิใจในชาติ", "ความเคารพสิทธิ์มนุษย์", "ความเท่าเทียม", "ความยุติธรรม"],
                "จิตวิญญาณ": ["ความมองโลกในแง่ดี", "ความขยันหมั่นเพียร", "ความอดทน", "ความกล้าหาญ", "ความมีความสุข"]
            }
        }
        
        # OBEC subject areas
        self.obec_subjects = {
            "ภาษาไทย": ["การอ่าน", "การเขียน", "วรรณคดี", "ไวยากรณ์", "การใช้ภาษา"],
            "คณิตศาสตร์": ["จำนวน", "พีชคณิต", "เรขาคณิต", "การวัด", "สถิติ", "ความน่าจะเป็น"],
            "วิทยาศาสตร์": ["ชีววิทยา", "เคมี", "ฟิสิกส์", "วิทยาศาสตร์โลก", "ดาราศาสตร์", "วิทยาศาสตร์สิ่งแวดล้อม"],
            "สังคมศึกษาศาสนาและวัฒนธรรม": ["ประวัติศาสตร์", "ภูมิศาสตร์", "พลเมือง", "เศรษฐศาสตร์", "ศาสนา", "วัฒนธรรม"],
            "สุขศึกษาและพลศึกษา": ["สุขภาพ", "กีฬา", "ความปลอดภัย", "อนามัย", "การออกกำลังกาย"],
            "ศิลปะ": ["ศิลปะทัศนศึกษา", "ดนตรี", "นาฏศิลป์", "ศิลปะไทย", "ศิลปะสมัยใหม่"],
            "การงานอาชีพและเทคโนโลยี": ["คอมพิวเตอร์", "เทคโนโลยีสารสนเทศ", "ช่าง", "อุตสาหกรรม", "เกษตรกรรม"],
            "ภาษาต่างประเทศ": ["ภาษาอังกฤษ", "ภาษาจีน", "ภาษาญี่ปุ่น", "ภาษาฝรั่งเศส", "ภาษาเยอรมัน", "ภาษาอาหรับ"]
        }
        
        # Grade levels
        self.grade_levels = {
            "อนุบาล": ["อนุบาล 1", "อนุบาล 2", "อนุบาล 3"],
            "ประถมศึกษา": ["ประถมศึกษาปีที่ 1", "ประถมศึกษาปีที่ 2", "ประถมศึกษาปีที่ 3", 
                              "ประถมศึกษาปีที่ 4", "ประถมศึกษาปีที่ 5", "ประถมศึกษาปีที่ 6"],
            "มัธยมศึกษาตอนต้น": ["มัธยมศึกษาปีที่ 1", "มัธยมศึกษาปีที่ 2", "มัธยมศึกษาปีที่ 3"],
            "มัธยมศึกษาตอนปลาย": ["มัธยมศึกษาปีที่ 4", "มัธยมศึกษาปีที่ 5", "มัธยมศึกษาปีที่ 6"]
        }
        
        # Competency frameworks
        self.competency_frameworks = {
            CompetencyFramework.THAI_CORE_CURRICULUM: {
                "communication": ["การสื่อสาร", "ภาษา", "การพูด", "การฟัง", "การอ่าน", "การเขียน"],
                "thinking": ["การคิด", "การวิเคราะห์", "การสร้างสรรค์", "การแก้ปัญหา"],
                "collaboration": ["การทำงานร่วมกัน", "ทีม", "การแบ่งปัน", "การสนับสนุน"],
                "digital_literacy": ["ดิจิทัล", "คอมพิวเตอร์", "เทคโนโลยี", "อินเทอร์เน็ต"],
                "lifelong_learning": ["การเรียนรู้ตลอดชีวิต", "การพัฒนาตนเอง", "การค้นคว้า"]
            },
            CompetencyFramework.OBEC_STANDARDS: {
                "literacy": ["การรู้หนังสือ", "การเขียน", "การคำนวณ"],
                "numeracy": ["คณิตศาสตร์", "ตัวเลข", "การคำนวณ", "การวัด"],
                "scientific_literacy": ["วิทยาศาสตร์", "การทดลอง", "การสังเกต", "การวิเคราะห์ข้อมูล"],
                "digital_literacy": ["คอมพิวเตอร์", "ซอฟต์แวร์", "อินเทอร์เน็ต", "ดิจิทัล"],
                "financial_literacy": ["การเงิน", "การออม", "การลงทุน", "การบริหารเงิน"],
                "cultural_literacy": ["วัฒนธรรม", "ประวัติศาสตร์", "ศิลปะ", "ภูมิปัญญา"]
            }
        }
        
        # Educational taxonomies
        self.taxonomy_keywords = {
            TaxonomyType.BLOOM: {
                "remember": ["จดจำ", "บอก", "ระบุ", "นำ", "แสดง", "remember", "recall", "list", "identify", "state"],
                "understand": ["อธิบาย", "สรุป", "เปรียบเทียบ", "แปล", "interpret", "explain", "summarize", "describe"],
                "apply": ["ใช้", "ประยุกต์", "ดำเนินการ", "execute", "apply", "implement", "use", "carry out"],
                "analyze": ["วิเคราะห์", "แยก", "จัดหมวดหมู่", "เปรียบเทียบ", "analyze", "differentiate", "organize"],
                "evaluate": ["ประเมิน", "ตัดสินใจ", "วิจารณ์", "สนับสนุน", "evaluate", "judge", "critique"],
                "create": ["สร้าง", "ออกแบบ", "ประดิษฐ์", "ผลิต", "create", "design", "construct", "produce"]
            },
            TaxonomyType.WEBB_DEPTH_OF_KNOWLEDGE: {
                "recall": ["จดจำ", "บอก", "ระบุ", "recall", "identify", "list"],
                "skill": ["ทำตามขั้นตอน", "ใช้", "apply", "use", "follow"],
                "strategic_thinking": ["วิเคราะห์", "เปรียบเทียบ", "analyze", "compare", "reason"],
                "extended_thinking": ["สร้าง", "ออกแบบ", "วิจัย", "create", "design", "research"]
            },
            TaxonomyType.SOLO: {
                "prestructural": ["ไม่มีความเข้าใจ", "ไม่รู้", "no understanding", "don't know"],
                "unistructural": ["เข้าใจข้อเดียว", "รู้ข้อเดียว", "one aspect", "single point"],
                "multistructural": ["เข้าใจหลายข้อ", "รู้หลายข้อ", "several aspects", "multiple points"],
                "relational": ["เชื่อมโยง", "เปรียบเทียบ", "relate", "compare", "connect"],
                "extended_abstract": ["สรุป", "ทั่วไป", "generalize", "abstract", "extend"]
            }
        }
        
        # Assessment methods
        self.assessment_methods = {
            "formative": ["สังเกต", "ถาม-ตอบ", "การสนทนา", "กิจกรรมในชั้นเรียน", "observation", "questioning", "discussion"],
            "summative": ["แบบทดสอบ", "การสอบ", "โปรเจค", "การนำเสนอ", "test", "exam", "project", "presentation"],
            "performance": ["การแสดง", "การปฏิบัติ", "ทักษะ", "performance", "demonstration", "practical"],
            "authentic": ["งานจริง", "สถานการณ์จริง", "ปัญหาจริง", "real tasks", "authentic", "real-world"]
        }
        
        # Teaching strategies
        self.teaching_strategies = {
            "direct_instruction": ["สอนโดยตรง", "บรรยาย", "อธิบาย", "lecture", "direct instruction", "explanation"],
            "inquiry_based": ["สืบเสาะ", "ค้นคว้า", "inquiry", "investigation", "discovery"],
            "cooperative_learning": ["ทำงานกลุ่ม", "ร่วมมือ", "cooperative", "group work", "collaboration"],
            "problem_based": ["แก้ปัญหา", "problem-based", "problem solving", "case study"],
            "project_based": ["โปรเจค", "project-based", "project", "inquiry project"],
            "experiential": ["ประสบการณ์", "experiential", "hands-on", "learning by doing"]
        }
        
        logger.info("EducationEntityRecognizer initialized")
    
    async def recognize_entities(
        self,
        content: str,
        academic_context: Optional[Dict[str, Any]] = None,
        mapping_options: Optional[Dict[str, Any]] = None
    ) -> EntityRecognitionResult:
        """Recognize educational entities from content"""
        try:
            start_time = datetime.now(timezone.utc)
            
            # Recognize different types of entities
            entities = []
            
            # Recognize subjects
            subject_entities = await self._recognize_subjects(content)
            entities.extend(subject_entities)
            
            # Recognize grade levels
            grade_entities = await self._recognize_grade_levels(content)
            entities.extend(grade_entities)
            
            # Recognize competencies
            competency_entities = await self._recognize_competencies(content)
            entities.extend(competency_entities)
            
            # Recognize skills
            skill_entities = await self._recognize_skills(content)
            entities.extend(skill_entities)
            
            # Recognize vocabulary
            vocabulary_entities = await self._recognize_vocabulary(content)
            entities.extend(vocabulary_entities)
            
            # Recognize assessment methods
            assessment_entities = await self._recognize_assessment_methods(content)
            entities.extend(assessment_entities)
            
            # Recognize teaching strategies
            strategy_entities = await self._recognize_teaching_strategies(content)
            entities.extend(strategy_entities)
            
            # Map to curriculum standards
            mapped_standards = await self._map_to_curriculum_standards(content, entities)
            
            # Map to competencies
            competency_mappings = await self._map_to_competencies(content, entities)
            
            # Identify taxonomy levels
            taxonomy_levels = await self._identify_taxonomy_levels(content)
            
            # Calculate confidence score
            confidence_score = await self._calculate_overall_confidence(entities, mapped_standards, competency_mappings)
            
            processing_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            
            metadata = {
                "content_length": len(content),
                "entities_recognized": len(entities),
                "standards_mapped": len(mapped_standards),
                "competencies_mapped": len(competency_mappings),
                "taxonomy_levels_identified": len(taxonomy_levels),
                "academic_context": academic_context,
                "mapping_options": mapping_options,
                "processed_at": datetime.now(timezone.utc).isoformat()
            }
            
            return EntityRecognitionResult(
                success=True,
                entities=entities,
                mapped_standards=mapped_standards,
                competency_mappings=competency_mappings,
                taxonomy_levels=taxonomy_levels,
                metadata=metadata,
                confidence_score=confidence_score,
                processing_time=processing_time
            )
        
        except Exception as e:
            logger.error(f"Failed to recognize entities: {e}")
            return EntityRecognitionResult(
                success=False,
                entities=[],
                mapped_standards=[],
                competency_mappings=[],
                taxonomy_levels=[],
                metadata={"error": str(e)},
                confidence_score=0.0,
                processing_time=0.0
            )
    
    async def _recognize_subjects(self, content: str) -> List[RecognizedEntity]:
        """Recognize subject entities"""
        entities = []
        content_lower = content.lower()
        
        for subject, keywords in self.obec_subjects.items():
            for keyword in keywords:
                if keyword in content_lower:
                    confidence = self._calculate_entity_confidence(keyword, content_lower)
                    if confidence > 0.3:
                        entity = RecognizedEntity(
                            entity_type=EntityType.SUBJECT,
                            entity_id=f"subject_{hash(subject) % 10000}",
                            text=subject,
                            confidence=confidence,
                            metadata={
                                "keyword": keyword,
                                "subject_area": subject,
                                "position": content_lower.find(keyword)
                            },
                            source_position=content_lower.find(keyword)
                        )
                        entities.append(entity)
                        break  # Add subject only once
        
        return entities
    
    async def _recognize_grade_levels(self, content: str) -> List[RecognizedEntity]:
        """Recognize grade level entities"""
        entities = []
        content_lower = content.lower()
        
        for level, grades in self.grade_levels.items():
            for grade in grades:
                if grade in content_lower:
                    confidence = self._calculate_entity_confidence(grade, content_lower)
                    if confidence > 0.3:
                        entity = RecognizedEntity(
                            entity_type=EntityType.GRADE_LEVEL,
                            entity_id=f"grade_{hash(grade) % 10000}",
                            text=grade,
                            confidence=confidence,
                            metadata={
                                "grade_level": grade,
                                "education_level": level,
                                "position": content_lower.find(grade)
                            },
                            source_position=content_lower.find(grade)
                        )
                        entities.append(entity)
        
        return entities
    
    async def _recognize_competencies(self, content: str) -> List[RecognizedEntity]:
        """Recognize competency entities"""
        entities = []
        content_lower = content.lower()
        
        for framework, competencies in self.competency_frameworks.items():
            for competency, keywords in competencies.items():
                for keyword in keywords:
                    if keyword in content_lower:
                        confidence = self._calculate_entity_confidence(keyword, content_lower)
                        if confidence > 0.3:
                            entity = RecognizedEntity(
                                entity_type=EntityType.COMPETENCY,
                                entity_id=f"competency_{hash(competency) % 10000}",
                                text=competency,
                                confidence=confidence,
                                metadata={
                                    "keyword": keyword,
                                    "framework": framework.value,
                                    "position": content_lower.find(keyword)
                                },
                                source_position=content_lower.find(keyword)
                            )
                            entities.append(entity)
                            break  # Add competency only once
        
        return entities
    
    async def _recognize_skills(self, content: str) -> List[RecognizedEntity]:
        """Recognize skill entities"""
        entities = []
        content_lower = content.lower()
        
        # Common educational skills
        skills = [
            "การคิดวิเคราะห์", "การคิดสร้างสรรค์", "การแก้ปัญหา", "การสื่อสาร",
            "การทำงานร่วมกัน", "การใช้เทคโนโลยี", "การวิจัย", "การนำเสนอ",
            "critical thinking", "creative thinking", "problem solving", "communication",
            "collaboration", "technology use", "research", "presentation"
        ]
        
        for skill in skills:
            if skill in content_lower:
                confidence = self._calculate_entity_confidence(skill, content_lower)
                if confidence > 0.3:
                    entity = RecognizedEntity(
                        entity_type=EntityType.SKILL,
                        entity_id=f"skill_{hash(skill) % 10000}",
                        text=skill,
                        confidence=confidence,
                        metadata={
                            "position": content_lower.find(skill)
                        },
                        source_position=content_lower.find(skill)
                    )
                    entities.append(entity)
        
        return entities
    
    async def _recognize_vocabulary(self, content: str) -> List[RecognizedEntity]:
        """Recognize vocabulary entities"""
        entities = []
        
        # Extract technical terms and key vocabulary
        # This is a simplified implementation
        words = re.findall(r'\b[ก-๙a-zA-Z]{4,}\b', content)
        
        # Filter for likely educational vocabulary
        educational_keywords = [
            "คณิตศาสตร์", "วิทยาศาสตร์", "ภาษา", "สังคม", "ประวัติศาสตร์", "ภูมิศาสตร์",
            "ความรู้", "ทักษะ", "ความเข้าใจ", "การประยุกต์", "การวิเคราะห์", "การประเมิน",
            "mathematics", "science", "language", "social", "history", "geography",
            "knowledge", "skill", "understanding", "application", "analysis", "evaluation"
        ]
        
        for word in set(words):  # Remove duplicates
            if word.lower() in [kw.lower() for kw in educational_keywords]:
                confidence = 0.6  # Moderate confidence for vocabulary
                entity = RecognizedEntity(
                    entity_type=EntityType.VOCABULARY,
                    entity_id=f"vocab_{hash(word) % 10000}",
                    text=word,
                    confidence=confidence,
                    metadata={
                        "type": "educational_vocabulary"
                    },
                    source_position=content.find(word)
                )
                entities.append(entity)
        
        return entities
    
    async def _recognize_assessment_methods(self, content: str) -> List[RecognizedEntity]:
        """Recognize assessment method entities"""
        entities = []
        content_lower = content.lower()
        
        for method_type, keywords in self.assessment_methods.items():
            for keyword in keywords:
                if keyword in content_lower:
                    confidence = self._calculate_entity_confidence(keyword, content_lower)
                    if confidence > 0.3:
                        entity = RecognizedEntity(
                            entity_type=EntityType.ASSESSMENT_METHOD,
                            entity_id=f"assessment_{hash(keyword) % 10000}",
                            text=keyword,
                            confidence=confidence,
                            metadata={
                                "method_type": method_type,
                                "position": content_lower.find(keyword)
                            },
                            source_position=content_lower.find(keyword)
                        )
                        entities.append(entity)
        
        return entities
    
    async def _recognize_teaching_strategies(self, content: str) -> List[RecognizedEntity]:
        """Recognize teaching strategy entities"""
        entities = []
        content_lower = content.lower()
        
        for strategy_type, keywords in self.teaching_strategies.items():
            for keyword in keywords:
                if keyword in content_lower:
                    confidence = self._calculate_entity_confidence(keyword, content_lower)
                    if confidence > 0.3:
                        entity = RecognizedEntity(
                            entity_type=EntityType.TEACHING_STRATEGY,
                            entity_id=f"strategy_{hash(keyword) % 10000}",
                            text=keyword,
                            confidence=confidence,
                            metadata={
                                "strategy_type": strategy_type,
                                "position": content_lower.find(keyword)
                            },
                            source_position=content_lower.find(keyword)
                        )
                        entities.append(entity)
        
        return entities
    
    async def _map_to_curriculum_standards(self, content: str, entities: List[RecognizedEntity]) -> List[MappedStandard]:
        """Map content to curriculum standards"""
        mapped_standards = []
        content_lower = content.lower()
        
        for core_area, subjects in self.thai_curriculum_standards.items():
            for subject, standards in subjects.items():
                for standard in standards:
                    if standard in content_lower:
                        alignment_score = self._calculate_alignment_score(standard, content_lower)
                        if alignment_score > 0.3:
                            mapped_standard = MappedStandard(
                                standard_id=f"standard_{hash(standard) % 10000}",
                                standard_code=f"{core_area}.{subject}.{standard}",
                                description=standard,
                                subject=subject,
                                grade_level="unknown",  # Would need more context
                                competency_area=core_area,
                                alignment_score=alignment_score,
                                evidence=f"Found '{standard}' in content"
                            )
                            mapped_standards.append(mapped_standard)
        
        return mapped_standards
    
    async def _map_to_competencies(self, content: str, entities: List[RecognizedEntity]) -> List[CompetencyMapping]:
        """Map content to competency frameworks"""
        competency_mappings = []
        content_lower = content.lower()
        
        for framework, competencies in self.competency_frameworks.items():
            for competency, keywords in competencies.items():
                for keyword in keywords:
                    if keyword in content_lower:
                        alignment_score = self._calculate_alignment_score(keyword, content_lower)
                        if alignment_score > 0.3:
                            mapping = CompetencyMapping(
                                competency_id=f"comp_{hash(competency) % 10000}",
                                competency_name=competency,
                                framework=framework,
                                level=1,  # Would need more sophisticated analysis
                                description=competency,
                                alignment_score=alignment_score,
                                evidence=f"Found '{keyword}' in content"
                            )
                            competency_mappings.append(mapping)
                            break  # Add competency only once
        
        return competency_mappings
    
    async def _identify_taxonomy_levels(self, content: str) -> List[TaxonomyLevel]:
        """Identify educational taxonomy levels"""
        taxonomy_levels = []
        content_lower = content.lower()
        
        for taxonomy_type, levels in self.taxonomy_keywords.items():
            for level, keywords in levels.items():
                for keyword in keywords:
                    if keyword in content_lower:
                        confidence = self._calculate_entity_confidence(keyword, content_lower)
                        if confidence > 0.3:
                            taxonomy_level = TaxonomyLevel(
                                taxonomy_type=taxonomy_type,
                                level=level,
                                description=f"{taxonomy_type.value} - {level}",
                                keywords=[keyword],
                                confidence=confidence
                            )
                            taxonomy_levels.append(taxonomy_level)
                            break  # Add level only once per taxonomy
        
        return taxonomy_levels
    
    def _calculate_entity_confidence(self, entity: str, content: str) -> float:
        """Calculate confidence score for entity recognition"""
        confidence = 0.5
        
        # Base confidence on entity length
        if len(entity) > 3:
            confidence += 0.1
        
        # Increase confidence if entity appears multiple times
        count = content.count(entity)
        if count > 1:
            confidence += min(0.2, count * 0.05)
        
        # Increase confidence if entity is in educational context
        educational_context_words = ['การเรียนรู้', 'การสอน', 'การประเมิน', 'วัตถุประสงค์', 'กิจกรรม',
                                   'learning', 'teaching', 'assessment', 'objective', 'activity']
        if any(word in content for word in educational_context_words):
            confidence += 0.1
        
        return min(1.0, confidence)
    
    def _calculate_alignment_score(self, standard: str, content: str) -> float:
        """Calculate alignment score between standard and content"""
        # Simple keyword-based alignment
        words = standard.split()
        matches = sum(1 for word in words if word in content)
        
        if not words:
            return 0.0
        
        return matches / len(words)
    
    async def _calculate_overall_confidence(
        self,
        entities: List[RecognizedEntity],
        mapped_standards: List[MappedStandard],
        competency_mappings: List[CompetencyMapping]
    ) -> float:
        """Calculate overall confidence score for entity recognition"""
        if not entities and not mapped_standards and not competency_mappings:
            return 0.0
        
        entity_confidence = sum(entity.confidence for entity in entities) / len(entities) if entities else 0.0
        standard_confidence = sum(standard.alignment_score for standard in mapped_standards) / len(mapped_standards) if mapped_standards else 0.0
        competency_confidence = sum(mapping.alignment_score for mapping in competency_mappings) / len(competency_mappings) if competency_mappings else 0.0
        
        # Weight entities more heavily
        overall_confidence = (entity_confidence * 0.5) + (standard_confidence * 0.3) + (competency_confidence * 0.2)
        
        return min(1.0, overall_confidence)
    
    def get_supported_entities(self) -> List[EntityType]:
        """Get list of supported entity types"""
        return list(EntityType)
    
    def get_supported_frameworks(self) -> List[CompetencyFramework]:
        """Get list of supported competency frameworks"""
        return list(CompetencyFramework)
    
    def get_supported_taxonomies(self) -> List[TaxonomyType]:
        """Get list of supported educational taxonomies"""
        return list(TaxonomyType)
