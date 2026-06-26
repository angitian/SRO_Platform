"""
KRU Lesson Plan Parser for SRO App V2
Lesson plan parsing and analysis system for educational content

Reference: KRU_Architecture_Summary.md - Database Schema, API Endpoints, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
import re
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timezone
from dataclasses import dataclass
from enum import Enum

from .models import LearningOutcomeLevel

logger = logging.getLogger(__name__)


class SectionType(Enum):
    """Lesson plan section types"""
    OBJECTIVES = "objectives"
    ACTIVITIES = "activities"
    ASSESSMENT = "assessment"
    RESOURCES = "resources"
    TIMELINE = "timeline"
    INTRODUCTION = "introduction"
    CONCLUSION = "conclusion"
    HOMEWORK = "homework"
    DIFFERENTIATION = "differentiation"


@dataclass
class ParsedSection:
    """Parsed lesson plan section"""
    section_type: SectionType
    title: Optional[str]
    content: str
    position: int
    confidence: float
    metadata: Dict[str, Any]


@dataclass
class TimelineItem:
    """Timeline item from lesson plan"""
    activity: str
    duration: int  # in minutes
    start_time: Optional[str]
    description: Optional[str]
    materials: List[str]


@dataclass
class ResourceItem:
    """Resource item from lesson plan"""
    name: str
    type: str  # material, tool, digital, etc.
    quantity: Optional[int]
    description: Optional[str]


@dataclass
class LessonPlanParseResult:
    """Result of lesson plan parsing"""
    success: bool
    sections: List[ParsedSection]
    learning_objectives: List[Dict[str, Any]]
    assessment_items: List[Dict[str, Any]]
    timeline: List[TimelineItem]
    resources: List[ResourceItem]
    metadata: Dict[str, Any]
    confidence_score: float
    parsing_time: float


class LessonPlanParser:
    """Lesson plan parser for KRU educational content"""
    
    def __init__(self):
        # Section detection patterns
        self.section_patterns = {
            SectionType.OBJECTIVES: [
                r'(วัตถุประสงค์|เป้าหมาย|learning\s+objectives|objectives|learning\s+outcomes|goals|targets)[:\s]*',
                r'(ผลการเรียนรู้ที่คาดหวัง|expected\s+learning\s+outcomes)[:\s]*',
                r'(ความคาดหวัง|expectations|intentions)[:\s]*'
            ],
            SectionType.ACTIVITIES: [
                r'(กิจกรรม|activities|learning\s+activities|teaching\s+activities)[:\s]*',
                r'(การสอน|teaching|instruction|learning\s+process)[:\s]*',
                r'(ขั้นตอนการสอน|teaching\s+steps|procedure)[:\s]*'
            ],
            SectionType.ASSESSMENT: [
                r'(การประเมิน|assessment|evaluation|testing)[:\s]*',
                r'(การวัดผล|measurement|evaluation\s+methods)[:\s]*',
                r'(แบบทดสอบ|quiz|exam|test|assessment)[:\s]*'
            ],
            SectionType.RESOURCES: [
                r'(แหล่งเรียนรู้|resources|materials|teaching\s+materials)[:\s]*',
                r'(สื่อการสอน|media|teaching\s+aids|tools)[:\s]*',
                r'(อุปกรณ์|equipment|materials|supplies)[:\s]*'
            ],
            SectionType.TIMELINE: [
                r'(กำหนดเวลา|timeline|schedule|time\s+allocation)[:\s]*',
                r'(ระยะเวลา|duration|time\s+management)[:\s]*',
                r'(การจัดการเวลา|time\s+planning|schedule)[:\s]*'
            ],
            SectionType.INTRODUCTION: [
                r'(บทนำ|introduction|opening|warm-up)[:\s]*',
                r'(การเริ่มต้น|beginning|start|lead-in)[:\s]*'
            ],
            SectionType.CONCLUSION: [
                r'(สรุป|conclusion|summary|wrap-up)[:\s]*',
                r'(การปิดท้าย|closing|end)[:\s]*'
            ],
            SectionType.HOMEWORK: [
                r'(การบ้าน|homework|assignment|take-home)[:\s]*',
                r'(งานที่มอบหมาย|assigned\s+work|practice)[:\s]*'
            ],
            SectionType.DIFFERENTIATION: [
                r'(การจัดการเรียนรู้|differentiation|individualized)[:\s]*',
                r'(ความต่าง|differences|adaptation|modification)[:\s]*'
            ]
        }
        
        # Learning objective patterns
        self.objective_patterns = [
            r'(\d+\.?\s*)?([^.\n]+?(?:จะ|สามารถ|ควร|ต้อง|should|will|can|be\s+able\s+to)[^.\n]*\.)',
            r'(\d+\.?\s*)?([^.\n]*?(?:เข้าใจ|อธิบาย|บอก|คำนวณ|วิเคราะห์|สร้าง|ประเมิน|understand|explain|describe|calculate|analyze|create|evaluate)[^.\n]*\.)',
            r'(\d+\.?\s*)?([^.\n]*?(?:ทักษะ|ความรู้|เจตคติ|skill|knowledge|attitude)[^.\n]*\.)'
        ]
        
        # Assessment item patterns
        self.assessment_patterns = [
            r'(\d+\.?\s*)?([^.\n]*?(?:ทดสอบ|สอบ|ประเมิน|quiz|test|exam|assessment)[^.\n]*\.)',
            r'(\d+\.?\s*)?([^.\n]*?(?:คำถาม|question|problem|exercise)[^.\n]*\.)',
            r'(\d+\.?\s*)?([^.\n]*?(?:แบบฝึกหัด|practice|worksheet|activity)[^.\n]*\.)'
        ]
        
        # Timeline patterns
        self.timeline_patterns = [
            r'(\d+)\s*(?:นาที|minutes|min)[:\s]*([^.\n]*)',
            r'(\d+:\d+)\s*[-–]\s*(\d+:\d+)\s*([^.\n]*)',
            r'(\d+)\s*[:]\s*([^.\n]*?)(?=\d+\s*:|$)',
        ]
        
        # Resource patterns
        self.resource_patterns = [
            r'([^,\n]+)\s*(?:\(([^)]+)\))?',  # Name with optional description
        ]
        
        # Bloom's taxonomy keywords
        self.bloom_keywords = {
            LearningOutcomeLevel.REMEMBER: [
                'จดจำ', 'บอก', 'ระบุ', 'นำ', 'แสดง', 'remember', 'recall', 'list', 'identify', 'state', 'name'
            ],
            LearningOutcomeLevel.UNDERSTAND: [
                'อธิบาย', 'สรุป', 'เปรียบเทียบ', 'แปล', 'interpret', 'explain', 'summarize', 'compare', 'describe'
            ],
            LearningOutcomeLevel.APPLY: [
                'ใช้', 'ประยุกต์', 'ดำเนินการ', 'execute', 'apply', 'implement', 'use', 'carry out'
            ],
            LearningOutcomeLevel.ANALYZE: [
                'วิเคราะห์', 'แยก', 'จัดหมวดหมู่', 'เปรียบเทียบ', 'analyze', 'differentiate', 'organize', 'attribute'
            ],
            LearningOutcomeLevel.EVALUATE: [
                'ประเมิน', 'ตัดสินใจ', 'วิจารณ์', 'สนับสนุน', 'evaluate', 'judge', 'critique', 'justify'
            ],
            LearningOutcomeLevel.CREATE: [
                'สร้าง', 'ออกแบบ', 'ประดิษฐ์', 'ผลิต', 'create', 'design', 'construct', 'produce', 'develop'
            ]
        }
        
        logger.info("LessonPlanParser initialized")
    
    async def parse_lesson_plan(
        self,
        content: str,
        extract_objectives: bool = True,
        extract_assessments: bool = True,
        extract_timeline: bool = True,
        extract_resources: bool = True
    ) -> LessonPlanParseResult:
        """Parse lesson plan content"""
        try:
            start_time = datetime.now(timezone.utc)
            
            # Normalize content
            normalized_content = self._normalize_content(content)
            
            # Detect sections
            sections = await self._detect_sections(normalized_content)
            
            # Extract learning objectives
            learning_objectives = []
            if extract_objectives:
                learning_objectives = await self._extract_learning_objectives(normalized_content, sections)
            
            # Extract assessment items
            assessment_items = []
            if extract_assessments:
                assessment_items = await self._extract_assessment_items(normalized_content, sections)
            
            # Extract timeline
            timeline = []
            if extract_timeline:
                timeline = await self._extract_timeline(normalized_content, sections)
            
            # Extract resources
            resources = []
            if extract_resources:
                resources = await self._extract_resources(normalized_content, sections)
            
            # Calculate confidence score
            confidence_score = await self._calculate_confidence_score(
                sections, learning_objectives, assessment_items, timeline, resources
            )
            
            parsing_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            
            metadata = {
                "content_length": len(content),
                "sections_found": len(sections),
                "objectives_found": len(learning_objectives),
                "assessments_found": len(assessment_items),
                "timeline_items": len(timeline),
                "resources_found": len(resources),
                "parsed_at": datetime.now(timezone.utc).isoformat()
            }
            
            return LessonPlanParseResult(
                success=True,
                sections=sections,
                learning_objectives=learning_objectives,
                assessment_items=assessment_items,
                timeline=timeline,
                resources=resources,
                metadata=metadata,
                confidence_score=confidence_score,
                parsing_time=parsing_time
            )
        
        except Exception as e:
            logger.error(f"Failed to parse lesson plan: {e}")
            return LessonPlanParseResult(
                success=False,
                sections=[],
                learning_objectives=[],
                assessment_items=[],
                timeline=[],
                resources=[],
                metadata={"error": str(e)},
                confidence_score=0.0,
                parsing_time=0.0
            )
    
    def _normalize_content(self, content: str) -> str:
        """Normalize content for parsing"""
        # Remove extra whitespace
        content = re.sub(r'\s+', ' ', content)
        
        # Normalize line endings
        content = re.sub(r'\r\n|\r', '\n', content)
        
        # Add spacing around common punctuation
        content = re.sub(r'([.:;])', r'\1 ', content)
        
        return content.strip()
    
    async def _detect_sections(self, content: str) -> List[ParsedSection]:
        """Detect lesson plan sections"""
        sections = []
        
        for section_type, patterns in self.section_patterns.items():
            for pattern in patterns:
                matches = list(re.finditer(pattern, content, re.IGNORECASE))
                
                for match in matches:
                    start_pos = match.end()
                    
                    # Find section end (next section or end of content)
                    end_pos = len(content)
                    for other_patterns in self.section_patterns.values():
                        for other_pattern in other_patterns:
                            other_matches = list(re.finditer(other_pattern, content[start_pos:], re.IGNORECASE))
                            if other_matches:
                                end_pos = min(end_pos, start_pos + other_matches[0].start())
                    
                    section_content = content[start_pos:end_pos].strip()
                    
                    # Extract section title
                    title = match.group(0).strip()
                    title = re.sub(r'[:\s]+$', '', title)
                    
                    # Calculate confidence based on content length and patterns
                    confidence = self._calculate_section_confidence(section_type, section_content)
                    
                    if confidence > 0.3:  # Only include sections with reasonable confidence
                        section = ParsedSection(
                            section_type=section_type,
                            title=title,
                            content=section_content,
                            position=start_pos,
                            confidence=confidence,
                            metadata={
                                "pattern": pattern,
                                "content_length": len(section_content)
                            }
                        )
                        sections.append(section)
                
                # Break after first pattern match for each section type
                if matches:
                    break
        
        # Sort sections by position
        sections.sort(key=lambda x: x.position)
        
        return sections
    
    async def _extract_learning_objectives(
        self,
        content: str,
        sections: List[ParsedSection]
    ) -> List[Dict[str, Any]]:
        """Extract learning objectives from content"""
        objectives = []
        
        # Focus on objectives section if available
        objectives_content = ""
        objectives_section = next((s for s in sections if s.section_type == SectionType.OBJECTIVES), None)
        
        if objectives_section:
            objectives_content = objectives_section.content
        else:
            # Search entire content
            objectives_content = content
        
        for pattern in self.objective_patterns:
            matches = list(re.finditer(pattern, objectives_content, re.IGNORECASE))
            
            for match in matches:
                objective_text = match.group(2).strip()
                
                if len(objective_text) < 10:  # Skip very short matches
                    continue
                
                # Determine Bloom's taxonomy level
                bloom_level = self._determine_bloom_level(objective_text)
                
                # Extract additional information
                objective_data = {
                    "text": objective_text,
                    "bloom_taxonomy_level": bloom_level.value if bloom_level else None,
                    "position": match.start(),
                    "confidence": self._calculate_objective_confidence(objective_text, bloom_level),
                    "metadata": {
                        "pattern": pattern,
                        "source_section": objectives_section.section_type.value if objectives_section else "general"
                    }
                }
                
                objectives.append(objective_data)
        
        # Remove duplicates and sort by confidence
        objectives = self._deduplicate_objectives(objectives)
        objectives.sort(key=lambda x: x["confidence"], reverse=True)
        
        return objectives
    
    async def _extract_assessment_items(
        self,
        content: str,
        sections: List[ParsedSection]
    ) -> List[Dict[str, Any]]:
        """Extract assessment items from content"""
        assessments = []
        
        # Focus on assessment section if available
        assessment_content = ""
        assessment_section = next((s for s in sections if s.section_type == SectionType.ASSESSMENT), None)
        
        if assessment_section:
            assessment_content = assessment_section.content
        else:
            # Search entire content
            assessment_content = content
        
        for pattern in self.assessment_patterns:
            matches = list(re.finditer(pattern, assessment_content, re.IGNORECASE))
            
            for match in matches:
                assessment_text = match.group(2).strip()
                
                if len(assessment_text) < 10:  # Skip very short matches
                    continue
                
                # Determine assessment type
                assessment_type = self._determine_assessment_type(assessment_text)
                
                # Estimate difficulty
                difficulty = self._estimate_difficulty(assessment_text)
                
                assessment_data = {
                    "text": assessment_text,
                    "assessment_type": assessment_type,
                    "difficulty": difficulty,
                    "position": match.start(),
                    "confidence": self._calculate_assessment_confidence(assessment_text),
                    "metadata": {
                        "pattern": pattern,
                        "source_section": assessment_section.section_type.value if assessment_section else "general"
                    }
                }
                
                assessments.append(assessment_data)
        
        # Remove duplicates and sort by confidence
        assessments = self._deduplicate_assessments(assessments)
        assessments.sort(key=lambda x: x["confidence"], reverse=True)
        
        return assessments
    
    async def _extract_timeline(
        self,
        content: str,
        sections: List[ParsedSection]
    ) -> List[TimelineItem]:
        """Extract timeline information"""
        timeline = []
        
        # Focus on timeline section if available
        timeline_content = ""
        timeline_section = next((s for s in sections if s.section_type == SectionType.TIMELINE), None)
        
        if timeline_section:
            timeline_content = timeline_section.content
        else:
            # Search entire content
            timeline_content = content
        
        for pattern in self.timeline_patterns:
            matches = list(re.finditer(pattern, timeline_content, re.IGNORECASE))
            
            for match in matches:
                if match.groups()[0].isdigit():
                    duration = int(match.groups()[0])
                    activity = match.groups()[1] if len(match.groups()) > 1 else ""
                    
                    # Extract materials from activity description
                    materials = self._extract_materials_from_text(activity)
                    
                    timeline_item = TimelineItem(
                        activity=activity.strip(),
                        duration=duration,
                        start_time=None,
                        description=activity.strip(),
                        materials=materials
                    )
                    
                    timeline.append(timeline_item)
        
        return timeline
    
    async def _extract_resources(
        self,
        content: str,
        sections: List[ParsedSection]
    ) -> List[ResourceItem]:
        """Extract resource information"""
        resources = []
        
        # Focus on resources section if available
        resources_content = ""
        resources_section = next((s for s in sections if s.section_type == SectionType.RESOURCES), None)
        
        if resources_section:
            resources_content = resources_section.content
        else:
            # Search entire content
            resources_content = content
        
        # Split by common delimiters
        resource_items = re.split(r'[,;]\s*', resources_content)
        
        for item in resource_items:
            item = item.strip()
            if len(item) < 3:  # Skip very short items
                continue
            
            # Determine resource type
            resource_type = self._determine_resource_type(item)
            
            resource = ResourceItem(
                name=item,
                type=resource_type,
                quantity=None,
                description=item
            )
            
            resources.append(resource)
        
        return resources
    
    def _determine_bloom_level(self, objective_text: str) -> Optional[LearningOutcomeLevel]:
        """Determine Bloom's taxonomy level from objective text"""
        text_lower = objective_text.lower()
        
        level_scores = {}
        for level, keywords in self.bloom_keywords.items():
            score = sum(1 for keyword in keywords if keyword in text_lower)
            level_scores[level] = score
        
        if not any(level_scores.values()):
            return None
        
        return max(level_scores, key=level_scores.get)
    
    def _determine_assessment_type(self, assessment_text: str) -> str:
        """Determine assessment type from text"""
        text_lower = assessment_text.lower()
        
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
    
    def _estimate_difficulty(self, text: str) -> int:
        """Estimate difficulty level (1-5)"""
        text_lower = text.lower()
        
        # High difficulty indicators
        high_difficulty = ['วิเคราะห์', 'สังเคราะห์', 'evaluate', 'analyze', 'create', 'synthesize']
        
        # Low difficulty indicators
        low_difficulty = ['จดจำ', 'บอก', 'ระบุ', 'remember', 'identify', 'list']
        
        high_score = sum(1 for word in high_difficulty if word in text_lower)
        low_score = sum(1 for word in low_difficulty if word in text_lower)
        
        if high_score > low_score:
            return min(5, 3 + high_score)
        elif low_score > high_score:
            return max(1, 3 - low_score)
        else:
            return 3
    
    def _determine_resource_type(self, resource_text: str) -> str:
        """Determine resource type"""
        text_lower = resource_text.lower()
        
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
    
    def _extract_materials_from_text(self, text: str) -> List[str]:
        """Extract materials from activity text"""
        materials = []
        
        # Common material indicators
        material_patterns = [
            r'ใช้([^,\n]+)',
            r'มี([^,\n]+)',
            r'(?:กระดาษ|หนังสือ|ปากกา|คอมพิวเตอร์|โปรเจคเตอร์|จอ|สื่อ)[^,\n]*'
        ]
        
        for pattern in material_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            materials.extend(matches)
        
        return list(set(materials))  # Remove duplicates
    
    def _calculate_section_confidence(self, section_type: SectionType, content: str) -> float:
        """Calculate confidence score for section detection"""
        base_confidence = 0.5
        
        # Adjust based on content length
        if len(content) > 100:
            base_confidence += 0.2
        elif len(content) > 50:
            base_confidence += 0.1
        
        # Adjust based on section type importance
        if section_type in [SectionType.OBJECTIVES, SectionType.ACTIVITIES, SectionType.ASSESSMENT]:
            base_confidence += 0.2
        
        return min(1.0, base_confidence)
    
    def _calculate_objective_confidence(self, objective_text: str, bloom_level: Optional[LearningOutcomeLevel]) -> float:
        """Calculate confidence score for learning objective"""
        confidence = 0.5
        
        # Length factor
        if 20 <= len(objective_text) <= 200:
            confidence += 0.2
        
        # Bloom's level factor
        if bloom_level:
            confidence += 0.2
        
        # Action verb presence
        action_verbs = ['จะ', 'สามารถ', 'ควร', 'ต้อง', 'should', 'will', 'can', 'be able to']
        if any(verb in objective_text.lower() for verb in action_verbs):
            confidence += 0.1
        
        return min(1.0, confidence)
    
    def _calculate_assessment_confidence(self, assessment_text: str) -> float:
        """Calculate confidence score for assessment item"""
        confidence = 0.5
        
        # Length factor
        if 15 <= len(assessment_text) <= 150:
            confidence += 0.2
        
        # Question indicators
        question_indicators = ['?', 'ทำไม', 'อะไร', 'what', 'why', 'how', 'explain', 'describe']
        if any(indicator in assessment_text.lower() for indicator in question_indicators):
            confidence += 0.2
        
        return min(1.0, confidence)
    
    def _deduplicate_objectives(self, objectives: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Remove duplicate learning objectives"""
        seen = set()
        unique_objectives = []
        
        for obj in objectives:
            # Use first 50 characters as key for deduplication
            key = obj["text"][:50].lower()
            if key not in seen:
                seen.add(key)
                unique_objectives.append(obj)
        
        return unique_objectives
    
    def _deduplicate_assessments(self, assessments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Remove duplicate assessment items"""
        seen = set()
        unique_assessments = []
        
        for assessment in assessments:
            # Use first 50 characters as key for deduplication
            key = assessment["text"][:50].lower()
            if key not in seen:
                seen.add(key)
                unique_assessments.append(assessment)
        
        return unique_assessments
    
    async def _calculate_confidence_score(
        self,
        sections: List[ParsedSection],
        objectives: List[Dict[str, Any]],
        assessments: List[Dict[str, Any]],
        timeline: List[TimelineItem],
        resources: List[ResourceItem]
    ) -> float:
        """Calculate overall confidence score for parsing"""
        score = 0.0
        
        # Sections score (0-0.3)
        key_sections = [s for s in sections if s.section_type in [SectionType.OBJECTIVES, SectionType.ACTIVITIES, SectionType.ASSESSMENT]]
        sections_score = min(0.3, len(key_sections) * 0.1)
        score += sections_score
        
        # Objectives score (0-0.3)
        if objectives:
            avg_objective_confidence = sum(obj["confidence"] for obj in objectives) / len(objectives)
            objectives_score = min(0.3, avg_objective_confidence * 0.3)
            score += objectives_score
        
        # Assessments score (0-0.2)
        if assessments:
            avg_assessment_confidence = sum(ass["confidence"] for ass in assessments) / len(assessments)
            assessments_score = min(0.2, avg_assessment_confidence * 0.2)
            score += assessments_score
        
        # Timeline score (0-0.1)
        if timeline:
            timeline_score = min(0.1, len(timeline) * 0.02)
            score += timeline_score
        
        # Resources score (0-0.1)
        if resources:
            resources_score = min(0.1, len(resources) * 0.02)
            score += resources_score
        
        return min(1.0, score)


# ── Metadata Extraction for 2-Wave Adaptive Chunking Pipeline ──

@dataclass
class MetadataConfidence:
    """Per-field confidence score"""
    subject_area: float = 0.0
    grade_label: float = 0.0
    grade_level: float = 0.0
    academic_level: float = 0.0
    academic_year: float = 0.0
    semester: float = 0.0
    unit_number: float = 0.0
    lesson_number: float = 0.0
    unit_title: float = 0.0
    lesson_title: float = 0.0


@dataclass
class MetadataResult:
    """Result of metadata extraction from lesson plan header"""
    subject_area: Optional[str] = None
    grade_label: Optional[str] = None       # e.g. "ป.4", "ม.1"
    grade_level: Optional[int] = None       # 1-12
    academic_level: Optional[str] = None    # "kindergarten", "primary", "lower_secondary", "upper_secondary"
    academic_year: Optional[str] = None     # e.g. "2567"
    semester: Optional[str] = None          # "1" or "2"
    unit_number: Optional[int] = None
    lesson_number: Optional[int] = None
    unit_title: Optional[str] = None
    lesson_title: Optional[str] = None
    suggested_standard_codes: List[str] = None
    suggested_indicator_numbers: List[str] = None
    wave_used: int = 0
    confidence: MetadataConfidence = None
    raw_text: str = ""

    def __post_init__(self):
        if self.confidence is None:
            self.confidence = MetadataConfidence()

    @property
    def overall_confidence(self) -> float:
        """Average confidence across all non-null fields"""
        scores = []
        if self.subject_area is not None:
            scores.append(self.confidence.subject_area)
        if self.grade_label is not None:
            scores.append(self.confidence.grade_label)
        if self.academic_year is not None:
            scores.append(self.confidence.academic_year)
        if self.semester is not None:
            scores.append(self.confidence.semester)
        if self.unit_number is not None:
            scores.append(self.confidence.unit_number)
        if self.lesson_number is not None:
            scores.append(self.confidence.lesson_number)
        if self.unit_title is not None:
            scores.append(self.confidence.unit_title)
        if self.lesson_title is not None:
            scores.append(self.confidence.lesson_title)
        return sum(scores) / len(scores) if scores else 0.0

    @property
    def all_critical_found(self) -> bool:
        """True if subject_area, grade, and academic_year all found with high confidence"""
        return (
            self.subject_area is not None and self.confidence.subject_area >= 0.75 and
            self.grade_label is not None and self.confidence.grade_label >= 0.75 and
            self.academic_year is not None and self.confidence.academic_year >= 0.75
        )

    @property
    def missing_fields(self) -> List[str]:
        """List of field names that are None"""
        fields = []
        if self.subject_area is None:
            fields.append("subject_area")
        if self.grade_label is None:
            fields.append("grade_label")
        if self.academic_year is None:
            fields.append("academic_year")
        if self.semester is None:
            fields.append("semester")
        if self.unit_number is None:
            fields.append("unit_number")
        if self.lesson_number is None:
            fields.append("lesson_number")
        if self.unit_title is None:
            fields.append("unit_title")
        if self.lesson_title is None:
            fields.append("lesson_title")
        return fields

    def __repr__(self):
        return (
            f"MetadataResult(subject_area={self.subject_area!r}, grade_label={self.grade_label!r}, "
            f"unit_title={self.unit_title!r}, lesson_title={self.lesson_title!r}, "
            f"standards={self.suggested_standard_codes!r}, indicators={self.suggested_indicator_numbers!r})"
        )


class MetadataExtractor:
    """
    Extract lesson plan metadata (subject, grade, year, semester, unit, lesson)
    from the first pages of a Thai educational document using regex.
    
    This is Wave 1 of the Adaptive Chunking Pipeline (zero LLM cost).
    """

    # OBEC standard Thai academic document patterns → canonical subject
    # These are tried FIRST before generic keyword matching (higher confidence)
    OBEC_SUBJECT_PATTERNS: List[Tuple[str, str]] = [
        (r'กลุ่มสาระการเรียนรู้\s*[:\-\s]*\s*ภาษาต่างประเทศ', "foreign_language"),
        (r'กลุ่มสาระการเรียนรู้\s*[:\-\s]*\s*ภาษาไทย', "language_arts"),
        (r'กลุ่มสาระการเรียนรู้\s*[:\-\s]*\s*คณิตศาสตร์', "mathematics"),
        (r'กลุ่มสาระการเรียนรู้\s*[:\-\s]*\s*วิทยาศาสตร์', "science"),
        (r'กลุ่มสาระการเรียนรู้\s*[:\-\s]*\s*สังคมศึกษา', "social_studies"),
        (r'กลุ่มสาระการเรียนรู้\s*[:\-\s]*\s*ประวัติศาสตร์', "social_studies"),
        (r'กลุ่มสาระการเรียนรู้\s*[:\-\s]*\s*ภูมิศาสตร์', "social_studies"),
        (r'กลุ่มสาระการเรียนรู้\s*[:\-\s]*\s*พลศึกษา', "physical_education"),
        (r'กลุ่มสาระการเรียนรู้\s*[:\-\s]*\s*ศิลปะ', "arts"),
        (r'กลุ่มสาระการเรียนรู้\s*[:\-\s]*\s*ดนตรี', "music"),
        (r'กลุ่มสาระการเรียนรู้\s*[:\-\s]*\s*การงานอาชีพ', "technology"),
        (r'กลุ่มสาระการเรียนรู้\s*[:\-\s]*\s*เทคโนโลยี', "technology"),
        (r'กลุ่มสาระ\s*[:\-\s]*\s*ภาษาต่างประเทศ', "foreign_language"),
        (r'กลุ่มสาระ\s*[:\-\s]*\s*ภาษาไทย', "language_arts"),
        (r'กลุ่มสาระ\s*[:\-\s]*\s*คณิตศาสตร์', "mathematics"),
        (r'กลุ่มสาระ\s*[:\-\s]*\s*วิทยาศาสตร์', "science"),
        (r'กลุ่มสาระ\s*[:\-\s]*\s*สังคมศึกษา', "social_studies"),
        (r'กลุ่มสาระ\s*[:\-\s]*\s*พลศึกษา', "physical_education"),
        (r'กลุ่มสาระ\s*[:\-\s]*\s*ศิลปะ', "arts"),
        (r'กลุ่มสาระ\s*[:\-\s]*\s*ดนตรี', "music"),
        (r'กลุ่มสาระ\s*[:\-\s]*\s*เทคโนโลยี', "technology"),
        # Common Thai lesson plan header variations
        (r'สาระการเรียนรู้\s*[:\-\s]*\s*ภาษาต่างประเทศ', "foreign_language"),
        (r'สาระการเรียนรู้\s*[:\-\s]*\s*ภาษาไทย', "language_arts"),
        (r'สาระการเรียนรู้\s*[:\-\s]*\s*คณิตศาสตร์', "mathematics"),
        (r'สาระการเรียนรู้\s*[:\-\s]*\s*วิทยาศาสตร์', "science"),
        (r'สาระการเรียนรู้\s*[:\-\s]*\s*สังคมศึกษา', "social_studies"),
        (r'สาระการเรียนรู้\s*[:\-\s]*\s*พลศึกษา', "physical_education"),
        (r'สาระการเรียนรู้\s*[:\-\s]*\s*ศิลปะ', "arts"),
        (r'สาระการเรียนรู้\s*[:\-\s]*\s*ดนตรี', "music"),
        (r'สาระการเรียนรู้\s*[:\-\s]*\s*เทคโนโลยี', "technology"),
    ]

    # Subject area keyword → canonical value
    SUBJECT_KEYWORDS: Dict[str, str] = {
        # Mathematics
        "คณิต": "mathematics",
        "คณิตศาสตร์": "mathematics",
        "เลข": "mathematics",
        "เลขคณิต": "mathematics",
        "math": "mathematics",
        "mathematics": "mathematics",
        # Science
        "วิทย": "science",
        "วิทยาศาสตร์": "science",
        "science": "science",
        "ฟิสิกส์": "science",
        "เคมี": "science",
        "ชีวะ": "science",
        "ชีววิทยา": "science",
        # Language Arts (Thai)
        "ภาษาไทย": "language_arts",
        "ไทย": "language_arts",
        "thai": "language_arts",
        "language arts": "language_arts",
        # Social Studies
        "สังคม": "social_studies",
        "สังคมศึกษา": "social_studies",
        "social": "social_studies",
        "social studies": "social_studies",
        "history": "social_studies",
        "geography": "social_studies",
        # Physical Education
        "พลศึกษา": "physical_education",
        "พละ": "physical_education",
        "pe": "physical_education",
        "physical education": "physical_education",
        # Arts
        "ศิลปะ": "arts",
        "arts": "arts",
        "art": "arts",
        # Music
        "ดนตรี": "music",
        "music": "music",
        # Technology
        "เทคโนโลยี": "technology",
        "คอมพิวเตอร์": "technology",
        "technology": "technology",
        "ict": "technology",
        # Foreign Language
        "ภาษาอังกฤษ": "foreign_language",
        "english": "foreign_language",
        "ภาษาต่างประเทศ": "foreign_language",
        "foreign language": "foreign_language",
        "ภาษาจีน": "foreign_language",
        "ภาษาญี่ปุ่น": "foreign_language",
    }

    # Grade pattern → (label, grade_level, academic_level)
    GRADE_PATTERNS: List[Tuple[str, str, int, str]] = [
        # Upper secondary
        (r'ม\.\s*6', "ม.6", 12, "upper_secondary"),
        (r'ม\.\s*5', "ม.5", 11, "upper_secondary"),
        (r'ม\.\s*4', "ม.4", 10, "upper_secondary"),
        (r'มัธยมศึกษาปีที่\s*6', "ม.6", 12, "upper_secondary"),
        (r'มัธยมศึกษาปีที่\s*5', "ม.5", 11, "upper_secondary"),
        (r'มัธยมศึกษาปีที่\s*4', "ม.4", 10, "upper_secondary"),
        (r'ชั้นมัธยมศึกษาปีที่\s*6', "ม.6", 12, "upper_secondary"),
        (r'ชั้นมัธยมศึกษาปีที่\s*5', "ม.5", 11, "upper_secondary"),
        (r'ชั้นมัธยมศึกษาปีที่\s*4', "ม.4", 10, "upper_secondary"),
        # Lower secondary
        (r'ม\.\s*3', "ม.3", 9, "lower_secondary"),
        (r'ม\.\s*2', "ม.2", 8, "lower_secondary"),
        (r'ม\.\s*1', "ม.1", 7, "lower_secondary"),
        (r'มัธยมศึกษาปีที่\s*3', "ม.3", 9, "lower_secondary"),
        (r'มัธยมศึกษาปีที่\s*2', "ม.2", 8, "lower_secondary"),
        (r'มัธยมศึกษาปีที่\s*1', "ม.1", 7, "lower_secondary"),
        (r'ชั้นมัธยมศึกษาปีที่\s*3', "ม.3", 9, "lower_secondary"),
        (r'ชั้นมัธยมศึกษาปีที่\s*2', "ม.2", 8, "lower_secondary"),
        (r'ชั้นมัธยมศึกษาปีที่\s*1', "ม.1", 7, "lower_secondary"),
        # Primary
        (r'ป\.\s*6', "ป.6", 6, "primary"),
        (r'ป\.\s*5', "ป.5", 5, "primary"),
        (r'ป\.\s*4', "ป.4", 4, "primary"),
        (r'ป\.\s*3', "ป.3", 3, "primary"),
        (r'ป\.\s*2', "ป.2", 2, "primary"),
        (r'ป\.\s*1', "ป.1", 1, "primary"),
        (r'ประถมศึกษาปีที่\s*6', "ป.6", 6, "primary"),
        (r'ประถมศึกษาปีที่\s*5', "ป.5", 5, "primary"),
        (r'ประถมศึกษาปีที่\s*4', "ป.4", 4, "primary"),
        (r'ประถมศึกษาปีที่\s*3', "ป.3", 3, "primary"),
        (r'ประถมศึกษาปีที่\s*2', "ป.2", 2, "primary"),
        (r'ประถมศึกษาปีที่\s*1', "ป.1", 1, "primary"),
        (r'ชั้นประถมศึกษาปีที่\s*6', "ป.6", 6, "primary"),
        (r'ชั้นประถมศึกษาปีที่\s*5', "ป.5", 5, "primary"),
        (r'ชั้นประถมศึกษาปีที่\s*4', "ป.4", 4, "primary"),
        (r'ชั้นประถมศึกษาปีที่\s*3', "ป.3", 3, "primary"),
        (r'ชั้นประถมศึกษาปีที่\s*2', "ป.2", 2, "primary"),
        (r'ชั้นประถมศึกษาปีที่\s*1', "ป.1", 1, "primary"),
        # Kindergarten
        (r'อ\.\s*3', "อ.3", 3, "kindergarten"),
        (r'อ\.\s*2', "อ.2", 2, "kindergarten"),
        (r'อ\.\s*1', "อ.1", 1, "kindergarten"),
        (r'อนุบาล\s*3', "อ.3", 3, "kindergarten"),
        (r'อนุบาล\s*2', "อ.2", 2, "kindergarten"),
        (r'อนุบาล\s*1', "อ.1", 1, "kindergarten"),
    ]

    # Regex patterns for academic year
    YEAR_PATTERNS: List[Tuple[str, int]] = [
        (r'(?:ปีการศึกษา|พ\.ศ\.|ป\.พ\.ศ\.|ปี\s*พ\.ศ\.)\s*(25\d{2})', 1),  # capture group 1 = year
        (r'(?:ปีการศึกษา|ปี)\s*(\d{4})', 1),
        (r'ป\.ศ\.\s*(25\d{2})', 1),
        (r'ค\.ศ\.\s*(20\d{2})', 1),  # Western year → convert to BE
    ]

    # Regex patterns for semester
    SEMESTER_PATTERNS: List[Tuple[str, int]] = [
        (r'ภาคเรียนที่\s*([12])', 1),
        (r'เทอม\s*([12])', 1),
        (r'(?:semester|term)\s*([12])', 1),
        (r'ภาค\s*(?:ต้น|ปลาย)', 0),  # special: ต้น=1, ปลาย=2
    ]

    # Unit / lesson number patterns
    UNIT_PATTERNS: List[Tuple[str, int]] = [
        (r'(?:หน่วยที่|หน่วย\s*ที่|unit\s*#?)\s*(\d+)', 1),
        (r'(?:หน่วยการเรียนรู้ที่|หน่วยการเรียนที่)\s*(\d+)', 1),
    ]

    LESSON_PATTERNS: List[Tuple[str, int]] = [
        (r'(?:แผนที่|แผน\s*ที่|lesson\s*#?)\s*(\d+)', 1),
        (r'(?:คาบที่|คาบ\s*ที่|period\s*#?)\s*(\d+)', 1),
        (r'(?:ครั้งที่|ครั้ง\s*ที่)\s*(\d+)', 1),
    ]

    # Unit title text patterns → capture group index
    UNIT_TITLE_PATTERNS: List[Tuple[str, int]] = [
        (r'ชื่อหน่วย(?:การเรียนรู้|การเรียน)?\s*[:\-\s]*\s*([^\n]+?)(?=\n|ชื่อแผน|เวลา|วันที่|ชั่วโมง|\Z)', 1),
        (r'หน่วยการ(?:เรียนรู้|เรียน)\s*(?:ที่\s*\d+)?\s*[:\-\s]*\s*([^\n]+?)(?=\n|ชื่อแผน|เวลา|วันที่|ชั่วโมง|\Z)', 1),
        (r'หน่วยที่\s*\d+\s*[:\-\s]*\s*([^\n]+?)(?=\n|ชื่อแผน|เวลา|วันที่|ชั่วโมง|\Z)', 1),
    ]

    # Lesson title text patterns → capture group index
    # Fix: removed ? so qualifier is NON-optional; added stop terms to prevent body-text capture
    LESSON_TITLE_PATTERNS: List[Tuple[str, int]] = [
        (r'ชื่อ(?:แผนการจัดการเรียนรู้|แผนการสอน|เรื่อง|บทเรียน)\s*[:\-\s]*\s*([^\n]+?)(?=\n|เวลา|วันที่|ชั่วโมง|วัตถุประสงค์|กิจกรรม|\Z)', 1),
        (r'แผนการ(?:จัดการเรียนรู้|สอน)\s*(?:ที่\s*\d+)?\s*เรื่อง\s*([^\n]+?)(?=\n|เวลา|วันที่|ชั่วโมง|วัตถุประสงค์|กิจกรรม|\Z)', 1),
        (r'(?:^|\n) *เรื่อง\s*[:\-\s]*\s*([^\n]+?)(?=\n|เวลา|วันที่|ชั่วโมง|วัตถุประสงค์|กิจกรรม|\Z)', 1),
    ]

    # OBEC standard code patterns → canonical form "ต 1.2", "ค 3.4", "ส 2.1"
    # group_idx=0 → full match; we extract consonant+number from inside it
    OBEC_STANDARD_PATTERNS: List[Tuple[str, int]] = [
        (r'(?:มาตรฐาน|ตัวชี้วัด|ผลการเรียนรู้)\s*[:\-\s]*\s*([ก-ฮ])\s*[:\-\s]*\s*(\d+(?:\.\d+)?)', 0),
        (r'(?:มาตรฐาน|ตัวชี้วัด|ผลการเรียนรู้)\s*([ก-ฮ])\s*(\d+(?:\.\d+)?)', 0),
        (r'สาระ\s*[:\-\s]*\s*([ก-ฮ])\s*[:\-\s]*\s*(\d+(?:\.\d+)?)', 0),
        (r'(?:^|\s)([ก-ฮ])\s*(\d+(?:\.\d+)?)(?:\s|$)', 0),  # \b doesn't work for Thai chars
    ]

    # OBEC indicator number patterns → extract just the number (e.g., "1" from "ป.2/1") to match API format
    OBEC_INDICATOR_PATTERNS: List[Tuple[str, int]] = [
        (r'(?:ตัวชี้วัด|ต\.ช\.ว\.|ต\.ช\.ว|indicator)\s*[:\-\s]*\s*[ก-ฮ]\.\d+/(\d+)', 1),
        (r'(?:ตัวชี้วัด|ต\.ช\.ว\.|ต\.ช\.ว|indicator)\s*[:\-\s]*\s*\d+/(\d+)', 1),
        (r'(?:ตัวชี้วัด|ต\.ช\.ว\.|ต\.ช\.ว|indicator)\s*[:\-\s]*\s*ป\.\d+/(\d+)', 1),
        (r'(?:ตัวชี้วัด|ต\.ช\.ว\.|ต\.ช\.ว|indicator)\s*[:\-\s]*\s*ม\.\d+/(\d+)', 1),
        (r'(?:ตัวชี้วัด|ต\.ช\.ว\.|ต\.ช\.ว|indicator)\s*[:\-\s]*\s*อ\.\d+/(\d+)', 1),
        (r'(?:^|\s)ป\.\d+/(\d+)(?:\s|$)', 1),
        (r'(?:^|\s)ม\.\d+/(\d+)(?:\s|$)', 1),
        (r'(?:^|\s)อ\.\d+/(\d+)(?:\s|$)', 1),
        (r'(?:^|\s)[ก-ฮ]\.\d+/(\d+)(?:\s|$)', 1),
    ]

    def __init__(self):
        self.logger = logging.getLogger(__name__ + ".MetadataExtractor")

    def extract(self, text: str) -> MetadataResult:
        """
        Extract metadata from raw text (first 2 pages of document).
        Returns MetadataResult with confidence scores for each field.
        """
        result = MetadataResult(raw_text=text[:2000])

        # Normalize: keep Thai text clean but preserve numbers
        normalized = self._normalize(text)

        # 1. Extract subject area
        subject, subject_conf = self._extract_subject(normalized)
        result.subject_area = subject
        result.confidence.subject_area = subject_conf

        # 2. Extract grade
        grade_label, grade_level, academic_level, grade_conf = self._extract_grade(normalized)
        result.grade_label = grade_label
        result.grade_level = grade_level
        result.academic_level = academic_level
        result.confidence.grade_label = grade_conf
        result.confidence.grade_level = grade_conf
        result.confidence.academic_level = grade_conf

        # 3. Extract academic year
        year, year_conf = self._extract_year(normalized)
        result.academic_year = year
        result.confidence.academic_year = year_conf

        # 4. Extract semester
        semester, sem_conf = self._extract_semester(normalized)
        result.semester = semester
        result.confidence.semester = sem_conf

        # 5. Extract unit number
        unit, unit_conf = self._extract_number(normalized, self.UNIT_PATTERNS)
        result.unit_number = unit
        result.confidence.unit_number = unit_conf

        # 6. Extract lesson number
        lesson, lesson_conf = self._extract_number(normalized, self.LESSON_PATTERNS)
        result.lesson_number = lesson
        result.confidence.lesson_number = lesson_conf

        # 7. Extract unit title
        unit_title, unit_title_conf = self._extract_title_text(normalized, self.UNIT_TITLE_PATTERNS)
        result.unit_title = unit_title
        result.confidence.unit_title = unit_title_conf

        # 8. Extract lesson title
        lesson_title, lesson_title_conf = self._extract_title_text(normalized, self.LESSON_TITLE_PATTERNS)
        result.lesson_title = lesson_title
        result.confidence.lesson_title = lesson_title_conf

        # 9. Extract OBEC standard codes & indicator numbers
        result.suggested_standard_codes, result.suggested_indicator_numbers = self._extract_obec_codes(normalized)

        result.wave_used = 1
        self.logger.info(
            "Wave-1 metadata extraction: subject=%s grade=%s year=%s sem=%s unit=%s lesson=%s unit_title=%s lesson_title=%s conf=%.2f",
            result.subject_area, result.grade_label, result.academic_year,
            result.semester, result.unit_number, result.lesson_number,
            result.unit_title, result.lesson_title,
            result.overall_confidence,
        )
        return result

    # ── Internal helpers ──

    def _normalize(self, text: str) -> str:
        """Normalize text for matching: lower-case, collapse spaces, keep Thai, preserve line breaks."""
        text = text.replace('\u00a0', ' ')  # non-breaking space
        text = re.sub(r'[ \t]+', ' ', text)          # collapse horizontal whitespace only
        text = re.sub(r'\n[ \t]*\n', '\n', text)    # collapse blank lines
        return text.lower()

    def _extract_subject(self, text: str) -> Tuple[Optional[str], float]:
        """Return (canonical_subject, confidence).

        Priority:
        1. OBEC standard patterns (e.g. 'กลุ่มสาระการเรียนรู้: ภาษาต่างประเทศ') → 0.97
        2. Generic keyword boundary match → 0.50-0.95
        3. Simple substring fallback → 0.40-0.70
        """
        # ── Wave 1-A: OBEC standard document patterns ──
        for pattern, canonical in self.OBEC_SUBJECT_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                return canonical, 0.97

        # ── Wave 1-B: Generic keyword boundary match ──
        best_match = None
        best_len = 0
        best_conf = 0.0

        for keyword, canonical in self.SUBJECT_KEYWORDS.items():
            # Word-boundary-ish search to avoid partial matches
            pattern = r'(?:^|[\s\(\)\[\]\/])' + re.escape(keyword) + r'(?:$|[\s\(\)\[\]\/])'
            for m in re.finditer(pattern, text, re.IGNORECASE):
                match_len = len(keyword)
                # Longer keyword match = higher confidence (e.g. "คณิตศาสตร์" > "คณิต")
                conf = min(0.95, 0.5 + match_len * 0.05)
                if match_len > best_len or (match_len == best_len and conf > best_conf):
                    best_match = canonical
                    best_len = match_len
                    best_conf = conf

        # ── Fallback: simple substring if no boundary match ──
        if not best_match:
            for keyword, canonical in self.SUBJECT_KEYWORDS.items():
                if keyword in text:
                    conf = min(0.70, 0.40 + len(keyword) * 0.03)
                    if conf > best_conf:
                        best_match = canonical
                        best_conf = conf

        return best_match, round(best_conf, 2)

    def _extract_grade(self, text: str) -> Tuple[Optional[str], Optional[int], Optional[str], float]:
        """Return (grade_label, grade_level, academic_level, confidence)."""
        for pattern, label, level, acad_level in self.GRADE_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                # Confidence based on specificity: "ชั้นประถมศึกษาปีที่ 4" > "ป.4"
                conf = 0.95 if len(pattern) > 15 else 0.90
                return label, level, acad_level, conf
        return None, None, None, 0.0

    def _extract_year(self, text: str) -> Tuple[Optional[str], float]:
        """Return (year_BE_string, confidence)."""
        for pattern, group_idx in self.YEAR_PATTERNS:
            m = re.search(pattern, text, re.IGNORECASE)
            if m:
                raw = m.group(group_idx)
                # Convert CE to BE if needed
                if raw.startswith("20") and len(raw) == 4:
                    year_be = str(int(raw) + 543)
                else:
                    year_be = raw
                # Validate reasonable range
                if 2540 <= int(year_be) <= 2600:
                    conf = 0.95 if "พ.ศ." in pattern or "ปีการศึกษา" in pattern else 0.80
                    return year_be, conf
        return None, 0.0

    def _extract_semester(self, text: str) -> Tuple[Optional[str], float]:
        """Return ("1" or "2", confidence)."""
        for pattern, group_idx in self.SEMESTER_PATTERNS:
            m = re.search(pattern, text, re.IGNORECASE)
            if m:
                if group_idx == 0:
                    # Special pattern: ต้น=1, ปลาย=2
                    matched_text = m.group(0)
                    if "ต้น" in matched_text:
                        return "1", 0.90
                    elif "ปลาย" in matched_text:
                        return "2", 0.90
                else:
                    val = m.group(group_idx)
                    if val in ("1", "2"):
                        conf = 0.95 if "ภาคเรียนที่" in pattern else 0.85
                        return val, conf
        return None, 0.0

    def _extract_number(
        self,
        text: str,
        patterns: List[Tuple[str, int]]
    ) -> Tuple[Optional[int], float]:
        """Extract first numeric match from patterns."""
        for pattern, group_idx in patterns:
            m = re.search(pattern, text, re.IGNORECASE)
            if m:
                try:
                    val = int(m.group(group_idx))
                    if 1 <= val <= 100:
                        conf = 0.90 if "หน่วยที่" in pattern or "แผนที่" in pattern else 0.75
                        return val, conf
                except (ValueError, IndexError):
                    continue
        return None, 0.0

    def _extract_obec_codes(self, text: str) -> Tuple[List[str], List[str]]:
        """Extract OBEC standard codes (e.g. 'ต1.2') and indicator numbers (e.g. '1')."""
        standards = set()
        indicators = set()

        for pattern, group_idx in self.OBEC_STANDARD_PATTERNS:
            for m in re.finditer(pattern, text, re.IGNORECASE):
                try:
                    raw = m.group(group_idx).strip()
                    # Extract just consonant + number from the matched text
                    sub = re.search(r'([ก-ฮ])\s*[.\-:\s]*\s*(\d+(?:\.\d+)?)', raw)
                    if sub:
                        # Match API format: no space (e.g., "ต1.2")
                        cleaned = f"{sub.group(1)}{sub.group(2)}"
                        if re.match(r'^[ก-ฮ]\d+(?:\.\d+)?$', cleaned):
                            standards.add(cleaned)
                except (ValueError, IndexError):
                    continue

        for pattern, group_idx in self.OBEC_INDICATOR_PATTERNS:
            for m in re.finditer(pattern, text, re.IGNORECASE):
                try:
                    raw = m.group(group_idx).strip()
                    # Accept just the number (e.g., "1") to match API format
                    if re.match(r'^\d+$', raw):
                        indicators.add(raw)
                except (ValueError, IndexError):
                    continue

        std_list = sorted(standards)
        ind_list = sorted(indicators)
        return std_list, ind_list

    def _extract_title_text(
        self,
        text: str,
        patterns: List[Tuple[str, int]]
    ) -> Tuple[Optional[str], float]:
        """Extract first textual title match from patterns and clean it."""
        for pattern, group_idx in patterns:
            m = re.search(pattern, text, re.IGNORECASE)
            if m:
                try:
                    raw = m.group(group_idx).strip()
                    # Clean: remove trailing colons, numbers-only artifacts, extra spaces
                    cleaned = re.sub(r'[:\-\s]+$', '', raw)
                    cleaned = re.sub(r'^[:\-\s]+', '', cleaned)
                    # Drop if result is just a number or empty
                    if cleaned and not re.match(r'^\d+$', cleaned):
                        # Safety cap: max 150 characters
                        cleaned = cleaned[:150]
                        # Confidence based on pattern specificity
                        conf = 0.95 if "ชื่อ" in pattern else 0.85
                        return cleaned, conf
                except (ValueError, IndexError):
                    continue
        return None, 0.0
