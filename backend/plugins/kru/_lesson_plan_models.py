# -*- coding: utf-8 -*-
"""Data models, enums, and dataclasses for lesson plan parsing."""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum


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
