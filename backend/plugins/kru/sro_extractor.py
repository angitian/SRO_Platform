"""
KRU SRO Extractor for SRO App V2
SRO extraction system specialized for educational domain and KRU architecture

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

from .models import (
    CurriculumStandard, LearningOutcomeLevel
)
from .schemas import validate_lesson_plan_content

logger = logging.getLogger(__name__)


class SROType(Enum):
    """SRO types for educational domain"""
    LEARNING_OBJECTIVE = "learning_objective"
    ASSESSMENT_ITEM = "assessment_item"
    STUDENT_PERFORMANCE = "student_performance"
    TEACHING_ACTIVITY = "teaching_activity"
    LEARNING_RESOURCE = "learning_resource"
    CURRICULUM_STANDARD = "curriculum_standard"
    COMPETENCY = "competency"
    SKILL = "skill"


class RelationshipType(Enum):
    """Educational relationship types"""
    TEACHES = "teaches"
    ASSESSES = "assesses"
    REQUIRES = "requires"
    BUILDS_ON = "builds_on"
    DEMONSTRATES = "demonstrates"
    SUPPORTS = "supports"
    PREREQUISITE_FOR = "prerequisite_for"
    ALIGNED_WITH = "aligned_with"
    MEASURES = "measures"
    ENABLES = "enables"


@dataclass
class ExtractedSRO:
    """Extracted SRO entity"""
    sro_type: SROType
    entity_id: str
    text: str
    confidence: float
    metadata: Dict[str, Any]
    source_position: int


@dataclass
class ExtractedRelationship:
    """Extracted SRO relationship"""
    source_type: SROType
    source_id: str
    target_type: SROType
    target_id: str
    relationship_type: RelationshipType
    confidence: float
    evidence: str
    metadata: Dict[str, Any]


@dataclass
class SROExtractionResult:
    """Result of SRO extraction"""
    success: bool
    sros: List[ExtractedSRO]
    relationships: List[ExtractedRelationship]
    metadata: Dict[str, Any]
    confidence_score: float
    extraction_time: float


class KRUSROExtractor:
    """SRO extractor specialized for KRU educational domain"""
    
    def __init__(self):
        # Education-specific SRO patterns
        self.learning_objective_patterns = [
            r'(?:วัตถุประสงค์|เป้าหมาย|learning\s+objectives?|objectives?|learning\s+outcomes?|goals?|targets?)[:\s]*([^.\n]+)',
            r'(?:ผลการเรียนรู้ที่คาดหวัง|expected\s+learning\s+outcomes?)[:\s]*([^.\n]+)',
            r'(?:ความคาดหวัง|expectations?|intentions?)[:\s]*([^.\n]+)',
            r'(\d+\.?\s*[^.\n]*?(?:จะ|สามารถ|ควร|ต้อง|should|will|can|be\s+able\s+to)[^.\n]*\.)',
            r'(\d+\.?\s*[^.\n]*?(?:เข้าใจ|อธิบาย|บอก|คำนวณ|วิเคราะห์|สร้าง|ประเมิน|understand|explain|describe|calculate|analyze|create|evaluate)[^.\n]*\.)'
        ]
        
        self.assessment_patterns = [
            r'(?:การประเมิน|assessment|evaluation|testing?)[:\s]*([^.\n]+)',
            r'(?:การวัดผล|measurement|evaluation\s+methods?)[:\s]*([^.\n]+)',
            r'(?:แบบทดสอบ|quiz|exam|test|assessment?)[:\s]*([^.\n]+)',
            r'(\d+\.?\s*[^.\n]*?(?:ทดสอบ|สอบ|ประเมิน|quiz|test|exam|assessment)[^.\n]*\.)',
            r'(\d+\.?\s*[^.\n]*?(?:คำถาม|question|problem|exercise)[^.\n]*\.)'
        ]
        
        self.teaching_activity_patterns = [
            r'(?:กิจกรรม|activities?|learning\s+activities?|teaching\s+activities?)[:\s]*([^.\n]+)',
            r'(?:การสอน|teaching|instruction|learning\s+process?)[:\s]*([^.\n]+)',
            r'(?:ขั้นตอนการสอน|teaching\s+steps?|procedure?)[:\s]*([^.\n]+)'
        ]
        
        self.learning_resource_patterns = [
            r'(?:แหล่งเรียนรู้|resources?|materials?|teaching\s+materials?)[:\s]*([^.\n]+)',
            r'(?:สื่อการสอน|media|teaching\s+aids?|tools?)[:\s]*([^.\n]+)',
            r'(?:อุปกรณ์|equipment|materials?|supplies?)[:\s]*([^.\n]+)'
        ]
        
        self.student_performance_patterns = [
            r'(?:ผลการเรียนรู้|learning\s+outcomes?|student\s+performance?)[:\s]*([^.\n]+)',
            r'((?:คะแนน|score|grade|percentage))[:\s]*([^.\n]+)',
            r'(?:ระดับความสามารถ|performance\s+level|competency\s+level?)[:\s]*([^.\n]+)'
        ]
        
        # Relationship patterns
        self.relationship_patterns = {
            RelationshipType.TEACHES: [
                r'([^.\n]*?)\s*(?:สอน|สอนให้|teaches?|instructs?)\s*([^.\n]*?)',
                r'([^.\n]*?)\s*(?:เพื่อให้|so\s+that|in\s+order\s+to)\s*([^.\n]*?)'
            ],
            RelationshipType.ASSESSES: [
                r'([^.\n]*?)\s*(?:ประเมิน|วัดผล|assesses?|measures?|evaluates?)\s*([^.\n]*?)',
                r'([^.\n]*?)\s*(?:ทดสอบ|tests?|examines?)\s*([^.\n]*?)'
            ],
            RelationshipType.REQUIRES: [
                r'([^.\n]*?)\s*(?:ต้องการ|จำเป็นต้อง|requires?|needs?)\s*([^.\n]*?)',
                r'([^.\n]*?)\s*(?:อาศัย|depends\s+on)\s*([^.\n]*?)'
            ],
            RelationshipType.BUILDS_ON: [
                r'([^.\n]*?)\s*(?:ต่อยอดจาก|สืบเนื่องจาก|builds\s+on|extends?)\s*([^.\n]*?)',
                r'([^.\n]*?)\s*(?:พัฒนาจาก|develops\s+from)\s*([^.\n]*?)'
            ],
            RelationshipType.DEMONSTRATES: [
                r'([^.\n]*?)\s*(?:แสดง|สาธิต|demonstrates?|shows?)\s*([^.\n]*?)',
                r'([^.\n]*?)\s*(?:เป็นหลักฐาน|proves?|evidence\s+of)\s*([^.\n]*?)'
            ],
            RelationshipType.SUPPORTS: [
                r'([^.\n]*?)\s*(?:สนับสนุน|supports?|reinforces?)\s*([^.\n]*?)',
                r'([^.\n]*?)\s*(?:ช่วย|helps?|aids?)\s*([^.\n]*?)'
            ],
            RelationshipType.ALIGNED_WITH: [
                r'([^.\n]*?)\s*(?:สอดคล้องกับ|aligned\s+with|corresponds\s+to)\s*([^.\n]*?)',
                r'([^.\n]*?)\s*(?:ตรงตาม|matches?|fits?)\s*([^.\n]*?)'
            ]
        }
        
        # Thai curriculum standards
        self.curriculum_standards = {
            'obec_core': ['ความรู้พื้นฐาน', 'ทักษะกระบวนการ', 'ลักษณะนิสัย'],
            'obec_subjects': ['ภาษาไทย', 'คณิตศาสตร์', 'วิทยาศาสตร์', 'สังคมศึกษา', 'สุขศึกษา', 'ศิลปะ', 'การงานอาชีพ', 'ภาษาต่างประเทศ'],
            'competency_levels': ['ระดับที่ 1', 'ระดับที่ 2', 'ระดับที่ 3', 'ระดับที่ 4', 'ระดับที่ 5']
        }
        
        # Bloom's taxonomy mapping
        self.bloom_taxonomy = {
            LearningOutcomeLevel.REMEMBER: ['จดจำ', 'บอก', 'ระบุ', 'นำ', 'แสดง', 'remember', 'recall', 'list', 'identify', 'state', 'name'],
            LearningOutcomeLevel.UNDERSTAND: ['อธิบาย', 'สรุป', 'เปรียบเทียบ', 'แปล', 'interpret', 'explain', 'summarize', 'compare', 'describe'],
            LearningOutcomeLevel.APPLY: ['ใช้', 'ประยุกต์', 'ดำเนินการ', 'execute', 'apply', 'implement', 'use', 'carry out'],
            LearningOutcomeLevel.ANALYZE: ['วิเคราะห์', 'แยก', 'จัดหมวดหมู่', 'เปรียบเทียบ', 'analyze', 'differentiate', 'organize', 'attribute'],
            LearningOutcomeLevel.EVALUATE: ['ประเมิน', 'ตัดสินใจ', 'วิจารณ์', 'สนับสนุน', 'evaluate', 'judge', 'critique', 'justify'],
            LearningOutcomeLevel.CREATE: ['สร้าง', 'ออกแบบ', 'ประดิษฐ์', 'ผลิต', 'create', 'design', 'construct', 'produce', 'develop']
        }
        
        logger.info("KRUSROExtractor initialized")
    
    async def extract_sros(
        self,
        content: str,
        academic_context: Optional[Dict[str, Any]] = None,
        extraction_options: Optional[Dict[str, Any]] = None
    ) -> SROExtractionResult:
        """Extract SROs from educational content"""
        try:
            start_time = datetime.now(timezone.utc)
            
            # Validate content
            is_valid, validation_errors = validate_lesson_plan_content(content)
            if not is_valid:
                return SROExtractionResult(
                    success=False,
                    sros=[],
                    relationships=[],
                    metadata={"validation_errors": validation_errors},
                    confidence_score=0.0,
                    extraction_time=0.0
                )
            
            # Extract different types of SROs
            sros = []
            
            # Extract learning objectives
            learning_objectives = await self._extract_learning_objectives(content)
            sros.extend(learning_objectives)
            
            # Extract assessment items
            assessment_items = await self._extract_assessment_items(content)
            sros.extend(assessment_items)
            
            # Extract teaching activities
            teaching_activities = await self._extract_teaching_activities(content)
            sros.extend(teaching_activities)
            
            # Extract learning resources
            learning_resources = await self._extract_learning_resources(content)
            sros.extend(learning_resources)
            
            # Extract student performance indicators
            student_performances = await self._extract_student_performances(content)
            sros.extend(student_performances)
            
            # Extract relationships between SROs
            relationships = await self._extract_relationships(content, sros)
            
            # Calculate confidence score
            confidence_score = await self._calculate_overall_confidence(sros, relationships)
            
            extraction_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            
            metadata = {
                "content_length": len(content),
                "sros_extracted": len(sros),
                "relationships_extracted": len(relationships),
                "academic_context": academic_context,
                "extraction_options": extraction_options,
                "extracted_at": datetime.now(timezone.utc).isoformat()
            }
            
            return SROExtractionResult(
                success=True,
                sros=sros,
                relationships=relationships,
                metadata=metadata,
                confidence_score=confidence_score,
                extraction_time=extraction_time
            )
        
        except Exception as e:
            logger.error(f"Failed to extract SROs: {e}")
            return SROExtractionResult(
                success=False,
                sros=[],
                relationships=[],
                metadata={"error": str(e)},
                confidence_score=0.0,
                extraction_time=0.0
            )
    
    async def extract_learning_objectives_sros(self, content: str) -> List[ExtractedSRO]:
        """Extract learning objective SROs specifically"""
        return await self._extract_learning_objectives(content)
    
    async def extract_assessment_relationship_sros(self, content: str) -> List[ExtractedRelationship]:
        """Extract assessment relationship SROs specifically"""
        assessment_sros = await self._extract_assessment_items(content)
        objective_sros = await self._extract_learning_objectives(content)
        
        relationships = []
        for assessment in assessment_sros:
            for objective in objective_sros:
                # Check if assessment aligns with objective
                alignment_score = self._calculate_alignment_score(assessment.text, objective.text)
                if alignment_score > 0.3:
                    relationship = ExtractedRelationship(
                        source_type=SROType.ASSESSMENT_ITEM,
                        source_id=assessment.entity_id,
                        target_type=SROType.LEARNING_OBJECTIVE,
                        target_id=objective.entity_id,
                        relationship_type=RelationshipType.ASSESSES,
                        confidence=alignment_score,
                        evidence=f"Assessment '{assessment.text[:50]}...' aligns with objective '{objective.text[:50]}...'",
                        metadata={"alignment_score": alignment_score}
                    )
                    relationships.append(relationship)
        
        return relationships
    
    async def extract_student_performance_sros(self, content: str) -> List[ExtractedSRO]:
        """Extract student performance SROs specifically"""
        return await self._extract_student_performances(content)
    
    async def _extract_learning_objectives(self, content: str) -> List[ExtractedSRO]:
        """Extract learning objective SROs"""
        objectives = []
        
        for pattern in self.learning_objective_patterns:
            matches = list(re.finditer(pattern, content, re.IGNORECASE | re.MULTILINE))
            
            for match in matches:
                objective_text = match.group(1).strip() if match.groups() else match.group(0).strip()
                
                if len(objective_text) < 10:  # Skip very short matches
                    continue
                
                # Determine Bloom's taxonomy level
                bloom_level = self._determine_bloom_level(objective_text)
                
                # Calculate confidence
                confidence = self._calculate_objective_confidence(objective_text, bloom_level)
                
                sro = ExtractedSRO(
                    sro_type=SROType.LEARNING_OBJECTIVE,
                    entity_id=f"objective_{len(objectives)}_{hash(objective_text) % 10000}",
                    text=objective_text,
                    confidence=confidence,
                    metadata={
                        "bloom_level": bloom_level.value if bloom_level else None,
                        "pattern": pattern,
                        "position": match.start(),
                        "source_text": objective_text
                    },
                    source_position=match.start()
                )
                objectives.append(sro)
        
        # Remove duplicates
        objectives = self._deduplicate_sros(objectives)
        
        return objectives
    
    async def _extract_assessment_items(self, content: str) -> List[ExtractedSRO]:
        """Extract assessment item SROs"""
        assessments = []
        
        for pattern in self.assessment_patterns:
            matches = list(re.finditer(pattern, content, re.IGNORECASE | re.MULTILINE))
            
            for match in matches:
                assessment_text = match.group(1).strip() if match.groups() else match.group(0).strip()
                
                if len(assessment_text) < 10:  # Skip very short matches
                    continue
                
                # Determine assessment type
                assessment_type = self._determine_assessment_type(assessment_text)
                
                # Calculate confidence
                confidence = self._calculate_assessment_confidence(assessment_text)
                
                sro = ExtractedSRO(
                    sro_type=SROType.ASSESSMENT_ITEM,
                    entity_id=f"assessment_{len(assessments)}_{hash(assessment_text) % 10000}",
                    text=assessment_text,
                    confidence=confidence,
                    metadata={
                        "assessment_type": assessment_type,
                        "pattern": pattern,
                        "position": match.start(),
                        "source_text": assessment_text
                    },
                    source_position=match.start()
                )
                assessments.append(sro)
        
        # Remove duplicates
        assessments = self._deduplicate_sros(assessments)
        
        return assessments
    
    async def _extract_teaching_activities(self, content: str) -> List[ExtractedSRO]:
        """Extract teaching activity SROs"""
        activities = []
        
        for pattern in self.teaching_activity_patterns:
            matches = list(re.finditer(pattern, content, re.IGNORECASE | re.MULTILINE))
            
            for match in matches:
                activity_text = match.group(1).strip() if match.groups() else match.group(0).strip()
                
                if len(activity_text) < 10:  # Skip very short matches
                    continue
                
                # Calculate confidence
                confidence = self._calculate_activity_confidence(activity_text)
                
                sro = ExtractedSRO(
                    sro_type=SROType.TEACHING_ACTIVITY,
                    entity_id=f"activity_{len(activities)}_{hash(activity_text) % 10000}",
                    text=activity_text,
                    confidence=confidence,
                    metadata={
                        "pattern": pattern,
                        "position": match.start(),
                        "source_text": activity_text
                    },
                    source_position=match.start()
                )
                activities.append(sro)
        
        # Remove duplicates
        activities = self._deduplicate_sros(activities)
        
        return activities
    
    async def _extract_learning_resources(self, content: str) -> List[ExtractedSRO]:
        """Extract learning resource SROs"""
        resources = []
        
        for pattern in self.learning_resource_patterns:
            matches = list(re.finditer(pattern, content, re.IGNORECASE | re.MULTILINE))
            
            for match in matches:
                resource_text = match.group(1).strip() if match.groups() else match.group(0).strip()
                
                if len(resource_text) < 5:  # Skip very short matches
                    continue
                
                # Determine resource type
                resource_type = self._determine_resource_type(resource_text)
                
                # Calculate confidence
                confidence = self._calculate_resource_confidence(resource_text)
                
                sro = ExtractedSRO(
                    sro_type=SROType.LEARNING_RESOURCE,
                    entity_id=f"resource_{len(resources)}_{hash(resource_text) % 10000}",
                    text=resource_text,
                    confidence=confidence,
                    metadata={
                        "resource_type": resource_type,
                        "pattern": pattern,
                        "position": match.start(),
                        "source_text": resource_text
                    },
                    source_position=match.start()
                )
                resources.append(sro)
        
        # Remove duplicates
        resources = self._deduplicate_sros(resources)
        
        return resources
    
    async def _extract_student_performances(self, content: str) -> List[ExtractedSRO]:
        """Extract student performance SROs"""
        performances = []
        
        for pattern in self.student_performance_patterns:
            matches = list(re.finditer(pattern, content, re.IGNORECASE | re.MULTILINE))
            
            for match in matches:
                performance_text = match.group(1).strip() if match.groups() else match.group(0).strip()
                
                if len(performance_text) < 5:  # Skip very short matches
                    continue
                
                # Determine performance level
                performance_level = self._determine_performance_level(performance_text)
                
                # Calculate confidence
                confidence = self._calculate_performance_confidence(performance_text)
                
                sro = ExtractedSRO(
                    sro_type=SROType.STUDENT_PERFORMANCE,
                    entity_id=f"performance_{len(performances)}_{hash(performance_text) % 10000}",
                    text=performance_text,
                    confidence=confidence,
                    metadata={
                        "performance_level": performance_level,
                        "pattern": pattern,
                        "position": match.start(),
                        "source_text": performance_text
                    },
                    source_position=match.start()
                )
                performances.append(sro)
        
        # Remove duplicates
        performances = self._deduplicate_sros(performances)
        
        return performances
    
    async def _extract_relationships(self, content: str, sros: List[ExtractedSRO]) -> List[ExtractedRelationship]:
        """Extract relationships between SROs"""
        relationships = []
        
        for relationship_type, patterns in self.relationship_patterns.items():
            for pattern in patterns:
                matches = list(re.finditer(pattern, content, re.IGNORECASE))
                
                for match in matches:
                    source_text = match.group(1).strip()
                    target_text = match.group(2).strip()
                    
                    # Find matching SROs
                    source_sro = self._find_matching_sro(source_text, sros)
                    target_sro = self._find_matching_sro(target_text, sros)
                    
                    if source_sro and target_sro:
                        confidence = self._calculate_relationship_confidence(match, source_sro, target_sro)
                        
                        relationship = ExtractedRelationship(
                            source_type=source_sro.sro_type,
                            source_id=source_sro.entity_id,
                            target_type=target_sro.sro_type,
                            target_id=target_sro.entity_id,
                            relationship_type=relationship_type,
                            confidence=confidence,
                            evidence=match.group(0),
                            metadata={
                                "pattern": pattern,
                                "position": match.start(),
                                "source_confidence": source_sro.confidence,
                                "target_confidence": target_sro.confidence
                            }
                        )
                        relationships.append(relationship)
        
        # Remove duplicates
        relationships = self._deduplicate_relationships(relationships)
        
        return relationships
    
    def _determine_bloom_level(self, text: str) -> Optional[LearningOutcomeLevel]:
        """Determine Bloom's taxonomy level from text"""
        text_lower = text.lower()
        
        level_scores = {}
        for level, keywords in self.bloom_taxonomy.items():
            score = sum(1 for keyword in keywords if keyword in text_lower)
            level_scores[level] = score
        
        if not any(level_scores.values()):
            return None
        
        return max(level_scores, key=level_scores.get)
    
    def _determine_assessment_type(self, text: str) -> str:
        """Determine assessment type from text"""
        text_lower = text.lower()
        
        if any(word in text_lower for word in ['quiz', 'แบบทดสอบ', 'test']):
            return "quiz"
        elif any(word in text_lower for word in ['exam', 'การสอบ', 'final']):
            return "exam"
        elif any(word in text_lower for word in ['project', 'โปรเจค', 'presentation']):
            return "project"
        elif any(word in text_lower for word in ['observation', 'การสังเกต', 'performance']):
            return "performance"
        else:
            return "activity"
    
    def _determine_resource_type(self, text: str) -> str:
        """Determine resource type from text"""
        text_lower = text.lower()
        
        if any(word in text_lower for word in ['คอมพิวเตอร์', 'computer', 'โปรแกรม', 'software']):
            return "digital"
        elif any(word in text_lower for word in ['หนังสือ', 'book', 'ตำรา', 'textbook']):
            return "book"
        elif any(word in text_lower for word in ['กระดาษ', 'paper', 'ปากกา', 'pen']):
            return "material"
        elif any(word in text_lower for word in ['โปรเจคเตอร์', 'projector', 'จอ', 'screen']):
            return "equipment"
        else:
            return "other"
    
    def _determine_performance_level(self, text: str) -> str:
        """Determine performance level from text"""
        text_lower = text.lower()
        
        if any(word in text_lower for word in ['ดีมาก', 'excellent', 'outstanding']):
            return "excellent"
        elif any(word in text_lower for word in ['ดี', 'good', 'satisfactory']):
            return "good"
        elif any(word in text_lower for word in ['พอใช้', 'average', 'moderate']):
            return "satisfactory"
        elif any(word in text_lower for word in ['ต้องปรับปรุง', 'needs_improvement', 'weak']):
            return "needs_improvement"
        else:
            return "unsatisfactory"
    
    def _calculate_objective_confidence(self, text: str, bloom_level: Optional[LearningOutcomeLevel]) -> float:
        """Calculate confidence score for learning objective"""
        confidence = 0.5
        
        # Length factor
        if 20 <= len(text) <= 200:
            confidence += 0.2
        
        # Bloom's level factor
        if bloom_level:
            confidence += 0.2
        
        # Action verb presence
        action_verbs = ['จะ', 'สามารถ', 'ควร', 'ต้อง', 'should', 'will', 'can', 'be able to']
        if any(verb in text.lower() for verb in action_verbs):
            confidence += 0.1
        
        return min(1.0, confidence)
    
    def _calculate_assessment_confidence(self, text: str) -> float:
        """Calculate confidence score for assessment item"""
        confidence = 0.5
        
        # Length factor
        if 15 <= len(text) <= 150:
            confidence += 0.2
        
        # Question indicators
        question_indicators = ['?', 'ทำไม', 'อะไร', 'what', 'why', 'how', 'explain', 'describe']
        if any(indicator in text.lower() for indicator in question_indicators):
            confidence += 0.2
        
        return min(1.0, confidence)
    
    def _calculate_activity_confidence(self, text: str) -> float:
        """Calculate confidence score for teaching activity"""
        confidence = 0.5
        
        # Length factor
        if 10 <= len(text) <= 100:
            confidence += 0.2
        
        # Action verb presence
        action_verbs = ['ทำ', 'ดำเนินการ', 'ให้', 'do', 'conduct', 'provide', 'facilitate']
        if any(verb in text.lower() for verb in action_verbs):
            confidence += 0.2
        
        return min(1.0, confidence)
    
    def _calculate_resource_confidence(self, text: str) -> float:
        """Calculate confidence score for learning resource"""
        confidence = 0.5
        
        # Length factor
        if 5 <= len(text) <= 50:
            confidence += 0.2
        
        # Specific resource indicators
        resource_indicators = ['หนังสือ', 'คอม', 'กระดาษ', 'จอ', 'book', 'computer', 'paper', 'screen']
        if any(indicator in text.lower() for indicator in resource_indicators):
            confidence += 0.2
        
        return min(1.0, confidence)
    
    def _calculate_performance_confidence(self, text: str) -> float:
        """Calculate confidence score for student performance"""
        confidence = 0.5
        
        # Length factor
        if 5 <= len(text) <= 30:
            confidence += 0.2
        
        # Performance level indicators
        level_indicators = ['ดี', 'พอใช้', 'ปรับปรุง', 'good', 'satisfactory', 'improvement']
        if any(indicator in text.lower() for indicator in level_indicators):
            confidence += 0.2
        
        return min(1.0, confidence)
    
    def _calculate_relationship_confidence(self, match, source_sro: ExtractedSRO, target_sro: ExtractedSRO) -> float:
        """Calculate confidence score for relationship"""
        confidence = 0.5
        
        # Base confidence from SROs
        avg_sro_confidence = (source_sro.confidence + target_sro.confidence) / 2
        confidence += avg_sro_confidence * 0.3
        
        # Pattern specificity
        pattern_length = len(match.group(0))
        if pattern_length > 50:
            confidence += 0.2
        
        return min(1.0, confidence)
    
    def _calculate_alignment_score(self, text1: str, text2: str) -> float:
        """Calculate alignment score between two texts"""
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        
        # Jaccard similarity
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        if not union:
            return 0.0
        
        return len(intersection) / len(union)
    
    def _find_matching_sro(self, text: str, sros: List[ExtractedSRO]) -> Optional[ExtractedSRO]:
        """Find SRO that matches given text"""
        best_match = None
        best_score = 0.0
        
        for sro in sros:
            score = self._calculate_alignment_score(text, sro.text)
            if score > best_score and score > 0.3:
                best_score = score
                best_match = sro
        
        return best_match
    
    def _deduplicate_sros(self, sros: List[ExtractedSRO]) -> List[ExtractedSRO]:
        """Remove duplicate SROs"""
        seen = set()
        unique_sros = []
        
        for sro in sros:
            # Use first 50 characters as key for deduplication
            key = (sro.sro_type, sro.text[:50].lower())
            if key not in seen:
                seen.add(key)
                unique_sros.append(sro)
        
        return unique_sros
    
    def _deduplicate_relationships(self, relationships: List[ExtractedRelationship]) -> List[ExtractedRelationship]:
        """Remove duplicate relationships"""
        seen = set()
        unique_relationships = []
        
        for rel in relationships:
            # Use tuple as key for deduplication
            key = (rel.source_type, rel.source_id, rel.target_type, rel.target_id, rel.relationship_type)
            if key not in seen:
                seen.add(key)
                unique_relationships.append(rel)
        
        return unique_relationships
    
    async def _calculate_overall_confidence(self, sros: List[ExtractedSRO], relationships: List[ExtractedRelationship]) -> float:
        """Calculate overall confidence score for extraction"""
        if not sros and not relationships:
            return 0.0
        
        sro_confidence = sum(sro.confidence for sro in sros) / len(sros) if sros else 0.0
        relationship_confidence = sum(rel.confidence for rel in relationships) / len(relationships) if relationships else 0.0
        
        # Weight SROs more heavily
        overall_confidence = (sro_confidence * 0.7) + (relationship_confidence * 0.3)
        
        return min(1.0, overall_confidence)
