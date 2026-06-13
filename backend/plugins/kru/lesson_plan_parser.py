"""
KRU Lesson Plan Parser for SRO App V2
Lesson plan parsing and analysis system for educational content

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
