"""
KRU Plugin Schemas for SRO App V2
Educational domain schemas for validation and serialization

Reference: KRU_Architecture_Summary.md - Database Schema, API Endpoints, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timezone, date
from enum import Enum
from uuid import UUID
import logging
from pydantic import BaseModel, Field

from .models import (
    AcademicLevel, SubjectArea, AssessmentType, 
    LearningOutcomeLevel, PerformanceLevel
)

logger = logging.getLogger(__name__)


# Base Schemas
class BaseKRUSchema(BaseModel):
    """Base schema for KRU models"""
    id: Optional[str] = Field(None, description="Unique identifier")
    created_at: Optional[datetime] = Field(None, description="Creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp")
    is_active: Optional[bool] = Field(True, description="Active status")
    
    class Config:
        use_enum_values = True


# School Schemas
class SchoolCreateSchema(BaseModel):
    """Schema for creating school"""
    name: str = Field(..., min_length=1, max_length=255, description="School name")
    code: str = Field(..., min_length=1, max_length=50, description="School code")
    address: Optional[str] = Field(None, description="School address")
    district: Optional[str] = Field(None, max_length=100, description="District")
    province: Optional[str] = Field(None, max_length=100, description="Province")
    country: str = Field("Thailand", max_length=100, description="Country")
    school_type: Optional[str] = Field(None, description="School type")
    academic_levels: Optional[List[str]] = Field(default_factory=list, description="Academic levels offered")
    contact_email: Optional[str] = Field(None, description="Contact email")
    contact_phone: Optional[str] = Field(None, description="Contact phone")
    website: Optional[str] = Field(None, description="School website")


class SchoolUpdateSchema(BaseModel):
    """Schema for updating school"""
    name: Optional[str] = Field(None, min_length=1, max_length=255, description="School name")
    address: Optional[str] = Field(None, description="School address")
    district: Optional[str] = Field(None, max_length=100, description="District")
    province: Optional[str] = Field(None, max_length=100, description="Province")
    school_type: Optional[str] = Field(None, description="School type")
    academic_levels: Optional[List[str]] = Field(None, description="Academic levels offered")
    contact_email: Optional[str] = Field(None, description="Contact email")
    contact_phone: Optional[str] = Field(None, description="Contact phone")
    website: Optional[str] = Field(None, description="School website")
    is_active: Optional[bool] = Field(None, description="Active status")


class SchoolResponseSchema(BaseKRUSchema):
    """Schema for school response"""
    name: str = Field(..., description="School name")
    code: str = Field(..., description="School code")
    address: Optional[str] = Field(None, description="School address")
    district: Optional[str] = Field(None, description="District")
    province: Optional[str] = Field(None, description="Province")
    country: str = Field(..., description="Country")
    school_type: Optional[str] = Field(None, description="School type")
    academic_levels: List[str] = Field(default_factory=list, description="Academic levels offered")
    contact_email: Optional[str] = Field(None, description="Contact email")
    contact_phone: Optional[str] = Field(None, description="Contact phone")
    website: Optional[str] = Field(None, description="School website")


# Teacher Schemas
class TeacherCreateSchema(BaseModel):
    """Schema for creating teacher"""
    school_id: str = Field(..., description="School ID")
    first_name: str = Field(..., min_length=1, max_length=100, description="First name")
    last_name: str = Field(..., min_length=1, max_length=100, description="Last name")
    email: str = Field(..., description="Email address")
    employee_id: Optional[str] = Field(None, description="Employee ID")
    department: Optional[str] = Field(None, max_length=100, description="Department")
    subjects: Optional[List[str]] = Field(default_factory=list, description="Subjects taught")
    academic_levels: Optional[List[str]] = Field(default_factory=list, description="Academic levels taught")
    years_of_experience: Optional[int] = Field(None, ge=0, description="Years of experience")
    qualifications: Optional[List[str]] = Field(default_factory=list, description="Qualifications")
    specialization: Optional[str] = Field(None, max_length=255, description="Specialization")


class TeacherUpdateSchema(BaseModel):
    """Schema for updating teacher"""
    first_name: Optional[str] = Field(None, min_length=1, max_length=100, description="First name")
    last_name: Optional[str] = Field(None, min_length=1, max_length=100, description="Last name")
    department: Optional[str] = Field(None, max_length=100, description="Department")
    subjects: Optional[List[str]] = Field(None, description="Subjects taught")
    academic_levels: Optional[List[str]] = Field(None, description="Academic levels taught")
    years_of_experience: Optional[int] = Field(None, ge=0, description="Years of experience")
    qualifications: Optional[List[str]] = Field(None, description="Qualifications")
    specialization: Optional[str] = Field(None, max_length=255, description="Specialization")
    is_active: Optional[bool] = Field(None, description="Active status")


class TeacherResponseSchema(BaseKRUSchema):
    """Schema for teacher response"""
    school_id: str = Field(..., description="School ID")
    first_name: str = Field(..., description="First name")
    last_name: str = Field(..., description="Last name")
    email: str = Field(..., description="Email address")
    employee_id: Optional[str] = Field(None, description="Employee ID")
    department: Optional[str] = Field(None, description="Department")
    subjects: List[str] = Field(default_factory=list, description="Subjects taught")
    academic_levels: List[str] = Field(default_factory=list, description="Academic levels taught")
    years_of_experience: Optional[int] = Field(None, description="Years of experience")
    qualifications: List[str] = Field(default_factory=list, description="Qualifications")
    specialization: Optional[str] = Field(None, description="Specialization")


# Academic Context Schemas
class AcademicContextCreateSchema(BaseModel):
    """Schema for creating academic context"""
    school_id: str = Field(..., description="School ID")
    name: str = Field(..., min_length=1, max_length=255, description="Context name")
    academic_level: AcademicLevel = Field(..., description="Academic level")
    subject_area: SubjectArea = Field(..., description="Subject area")
    grade_level: Optional[int] = Field(None, ge=1, le=12, description="Grade level")
    semester: Optional[str] = Field(None, max_length=20, description="Semester")
    academic_year: Optional[str] = Field(None, max_length=10, description="Academic year")
    curriculum_standards: Optional[List[str]] = Field(default_factory=list, description="Curriculum standards")
    learning_hours: Optional[int] = Field(None, ge=1, description="Learning hours")
    class_size: Optional[int] = Field(None, ge=1, description="Class size")
    special_needs: Optional[List[str]] = Field(default_factory=list, description="Special needs")
    language_of_instruction: str = Field("Thai", max_length=50, description="Language of instruction")


class AcademicContextResponseSchema(BaseKRUSchema):
    """Schema for academic context response"""
    school_id: str = Field(..., description="School ID")
    name: str = Field(..., description="Context name")
    academic_level: AcademicLevel = Field(..., description="Academic level")
    subject_area: SubjectArea = Field(..., description="Subject area")
    grade_level: Optional[int] = Field(None, description="Grade level")
    semester: Optional[str] = Field(None, description="Semester")
    academic_year: Optional[str] = Field(None, description="Academic year")
    curriculum_standards: List[str] = Field(default_factory=list, description="Curriculum standards")
    learning_hours: Optional[int] = Field(None, description="Learning hours")
    class_size: Optional[int] = Field(None, description="Class size")
    special_needs: List[str] = Field(default_factory=list, description="Special needs")
    language_of_instruction: str = Field(..., description="Language of instruction")


# Lesson Plan Schemas
class LessonPlanCreateSchema(BaseModel):
    """Schema for creating lesson plan"""
    school_id: str = Field(..., description="School ID")
    teacher_id: str = Field(..., description="Teacher ID")
    academic_context_id: str = Field(..., description="Academic context ID")
    title: str = Field(..., min_length=1, max_length=500, description="Lesson title")
    description: Optional[str] = Field(None, description="Lesson description")
    subject_area: SubjectArea = Field(..., description="Subject area")
    academic_level: AcademicLevel = Field(..., description="Academic level")
    grade_level: Optional[int] = Field(None, ge=1, le=12, description="Grade level")
    duration_minutes: int = Field(..., gt=0, description="Duration in minutes")
    lesson_date: Optional[datetime] = Field(None, description="Lesson date")
    unit_number: Optional[int] = Field(None, ge=1, description="Unit number")
    unit_title: Optional[str] = Field(None, max_length=255, description="Unit title")
    lesson_number: Optional[int] = Field(None, ge=1, description="Lesson number")
    
    # Content sections
    learning_objectives_text: Optional[str] = Field(None, description="Learning objectives text")
    teaching_materials: Optional[List[str]] = Field(default_factory=list, description="Teaching materials")
    teaching_methods: Optional[List[str]] = Field(default_factory=list, description="Teaching methods")
    assessment_methods: Optional[List[str]] = Field(default_factory=list, description="Assessment methods")
    homework_assignment: Optional[str] = Field(None, description="Homework assignment")
    differentiation_strategies: Optional[List[str]] = Field(default_factory=list, description="Differentiation strategies")
    
    # Metadata
    curriculum_standards: Optional[List[str]] = Field(default_factory=list, description="Curriculum standards")
    prerequisite_knowledge: Optional[List[str]] = Field(default_factory=list, description="Prerequisite knowledge")
    vocabulary_terms: Optional[List[str]] = Field(default_factory=list, description="Vocabulary terms")
    resources_needed: Optional[List[str]] = Field(default_factory=list, description="Resources needed")
    safety_considerations: Optional[str] = Field(None, description="Safety considerations")


class LessonPlanUpdateSchema(BaseModel):
    """Schema for updating lesson plan"""
    title: Optional[str] = Field(None, min_length=1, max_length=500, description="Lesson title")
    description: Optional[str] = Field(None, description="Lesson description")
    duration_minutes: Optional[int] = Field(None, gt=0, description="Duration in minutes")
    lesson_date: Optional[datetime] = Field(None, description="Lesson date")
    unit_number: Optional[int] = Field(None, ge=1, description="Unit number")
    unit_title: Optional[str] = Field(None, max_length=255, description="Unit title")
    lesson_number: Optional[int] = Field(None, ge=1, description="Lesson number")
    
    # Content sections
    learning_objectives_text: Optional[str] = Field(None, description="Learning objectives text")
    teaching_materials: Optional[List[str]] = Field(None, description="Teaching materials")
    teaching_methods: Optional[List[str]] = Field(None, description="Teaching methods")
    assessment_methods: Optional[List[str]] = Field(None, description="Assessment methods")
    homework_assignment: Optional[str] = Field(None, description="Homework assignment")
    differentiation_strategies: Optional[List[str]] = Field(None, description="Differentiation strategies")
    
    # Metadata
    curriculum_standards: Optional[List[str]] = Field(None, description="Curriculum standards")
    prerequisite_knowledge: Optional[List[str]] = Field(None, description="Prerequisite knowledge")
    vocabulary_terms: Optional[List[str]] = Field(None, description="Vocabulary terms")
    resources_needed: Optional[List[str]] = Field(None, description="Resources needed")
    safety_considerations: Optional[str] = Field(None, description="Safety considerations")
    
    processing_status: Optional[str] = Field(None, description="Processing status")
    extraction_confidence: Optional[float] = Field(None, ge=0.0, le=1.0, description="Extraction confidence")
    
    is_active: Optional[bool] = Field(None, description="Active status")


class LessonPlanResponseSchema(BaseKRUSchema):
    """Schema for lesson plan response"""
    school_id: str = Field(..., description="School ID")
    teacher_id: str = Field(..., description="Teacher ID")
    academic_context_id: str = Field(..., description="Academic context ID")
    title: str = Field(..., description="Lesson title")
    description: Optional[str] = Field(None, description="Lesson description")
    subject_area: SubjectArea = Field(..., description="Subject area")
    academic_level: AcademicLevel = Field(..., description="Academic level")
    grade_level: Optional[int] = Field(None, description="Grade level")
    duration_minutes: int = Field(..., description="Duration in minutes")
    lesson_date: Optional[datetime] = Field(None, description="Lesson date")
    unit_number: Optional[int] = Field(None, description="Unit number")
    unit_title: Optional[str] = Field(None, description="Unit title")
    lesson_number: Optional[int] = Field(None, description="Lesson number")
    
    # Content sections
    learning_objectives_text: Optional[str] = Field(None, description="Learning objectives text")
    teaching_materials: List[str] = Field(default_factory=list, description="Teaching materials")
    teaching_methods: List[str] = Field(default_factory=list, description="Teaching methods")
    assessment_methods: List[str] = Field(default_factory=list, description="Assessment methods")
    homework_assignment: Optional[str] = Field(None, description="Homework assignment")
    differentiation_strategies: List[str] = Field(default_factory=list, description="Differentiation strategies")
    
    # Metadata
    curriculum_standards: List[str] = Field(default_factory=list, description="Curriculum standards")
    prerequisite_knowledge: List[str] = Field(default_factory=list, description="Prerequisite knowledge")
    vocabulary_terms: List[str] = Field(default_factory=list, description="Vocabulary terms")
    resources_needed: List[str] = Field(default_factory=list, description="Resources needed")
    safety_considerations: Optional[str] = Field(None, description="Safety considerations")
    
    # Processing metadata
    content_hash: Optional[str] = Field(None, description="Content hash")
    processing_status: str = Field(..., description="Processing status")
    extraction_confidence: Optional[float] = Field(None, description="Extraction confidence")
    sro_extracted_at: Optional[datetime] = Field(None, description="SRO extracted timestamp")


# Learning Objective Schemas
class LearningObjectiveCreateSchema(BaseModel):
    """Schema for creating learning objective"""
    lesson_plan_id: str = Field(..., description="Lesson plan ID")
    academic_context_id: Optional[str] = Field(None, description="Academic context ID")
    
    # Objective content
    title: str = Field(..., min_length=1, max_length=500, description="Objective title")
    description: str = Field(..., min_length=1, description="Objective description")
    bloom_taxonomy_level: LearningOutcomeLevel = Field(..., description="Bloom's taxonomy level")
    
    # Objective classification
    objective_type: Optional[str] = Field(None, description="Objective type")
    cognitive_domain: Optional[str] = Field(None, max_length=100, description="Cognitive domain")
    psychomotor_domain: Optional[str] = Field(None, max_length=100, description="Psychomotor domain")
    affective_domain: Optional[str] = Field(None, max_length=100, description="Affective domain")
    
    # Measurement and assessment
    is_measurable: bool = Field(True, description="Is measurable")
    measurement_criteria: Optional[List[str]] = Field(default_factory=list, description="Measurement criteria")
    success_indicators: Optional[List[str]] = Field(default_factory=list, description="Success indicators")
    assessment_methods: Optional[List[str]] = Field(default_factory=list, description="Assessment methods")
    
    # Curriculum alignment
    curriculum_standards: Optional[List[str]] = Field(default_factory=list, description="Curriculum standards")
    prerequisite_objectives: Optional[List[str]] = Field(default_factory=list, description="Prerequisite objectives")
    
    # Metadata
    difficulty_level: Optional[int] = Field(None, ge=1, le=5, description="Difficulty level")
    estimated_time_minutes: Optional[int] = Field(None, gt=0, description="Estimated time")
    teaching_strategies: Optional[List[str]] = Field(default_factory=list, description="Teaching strategies")


class LearningObjectiveResponseSchema(BaseKRUSchema):
    """Schema for learning objective response"""
    lesson_plan_id: str = Field(..., description="Lesson plan ID")
    academic_context_id: Optional[str] = Field(None, description="Academic context ID")
    
    # Objective content
    title: str = Field(..., description="Objective title")
    description: str = Field(..., description="Objective description")
    bloom_taxonomy_level: LearningOutcomeLevel = Field(..., description="Bloom's taxonomy level")
    
    # Objective classification
    objective_type: Optional[str] = Field(None, description="Objective type")
    cognitive_domain: Optional[str] = Field(None, description="Cognitive domain")
    psychomotor_domain: Optional[str] = Field(None, description="Psychomotor domain")
    affective_domain: Optional[str] = Field(None, description="Affective domain")
    
    # Measurement and assessment
    is_measurable: bool = Field(..., description="Is measurable")
    measurement_criteria: List[str] = Field(default_factory=list, description="Measurement criteria")
    success_indicators: List[str] = Field(default_factory=list, description="Success indicators")
    assessment_methods: List[str] = Field(default_factory=list, description="Assessment methods")
    
    # Curriculum alignment
    curriculum_standards: List[str] = Field(default_factory=list, description="Curriculum standards")
    prerequisite_objectives: List[str] = Field(default_factory=list, description="Prerequisite objectives")
    
    # Metadata
    difficulty_level: Optional[int] = Field(None, description="Difficulty level")
    estimated_time_minutes: Optional[int] = Field(None, description="Estimated time")
    teaching_strategies: List[str] = Field(default_factory=list, description="Teaching strategies")
    
    # Processing metadata
    extraction_confidence: Optional[float] = Field(None, description="Extraction confidence")
    source_text: Optional[str] = Field(None, description="Source text")
    position_in_lesson: Optional[int] = Field(None, description="Position in lesson")


# Assessment Item Schemas
class AssessmentItemCreateSchema(BaseModel):
    """Schema for creating assessment item"""
    lesson_plan_id: Optional[str] = Field(None, description="Lesson plan ID")
    teacher_id: Optional[str] = Field(None, description="Teacher ID")
    learning_objective_id: Optional[str] = Field(None, description="Learning objective ID")
    
    # Assessment content
    title: str = Field(..., min_length=1, max_length=500, description="Assessment title")
    description: Optional[str] = Field(None, description="Assessment description")
    assessment_type: AssessmentType = Field(..., description="Assessment type")
    instructions: Optional[str] = Field(None, description="Instructions")
    
    # Question content
    question_text: Optional[str] = Field(None, description="Question text")
    question_type: Optional[str] = Field(None, description="Question type")
    options: Optional[List[str]] = Field(default_factory=list, description="Options")
    correct_answer: Optional[str] = Field(None, description="Correct answer")
    scoring_rubric: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Scoring rubric")
    max_points: float = Field(1.0, gt=0, description="Maximum points")
    
    # Assessment design
    difficulty_level: Optional[int] = Field(None, ge=1, le=5, description="Difficulty level")
    estimated_time_minutes: Optional[int] = Field(None, gt=0, description="Estimated time")
    cognitive_demand: Optional[str] = Field(None, max_length=100, description="Cognitive demand")
    content_area: Optional[str] = Field(None, max_length=100, description="Content area")
    
    # Technical specifications
    allows_multiple_attempts: bool = Field(False, description="Allows multiple attempts")
    time_limit_minutes: Optional[int] = Field(None, gt=0, description="Time limit")
    randomize_options: bool = Field(False, description="Randomize options")
    requires_manual_grading: bool = Field(False, description="Requires manual grading")
    
    # Curriculum alignment
    curriculum_standards: Optional[List[str]] = Field(default_factory=list, description="Curriculum standards")
    assessed_skills: Optional[List[str]] = Field(default_factory=list, description="Assessed skills")


class AssessmentItemResponseSchema(BaseKRUSchema):
    """Schema for assessment item response"""
    lesson_plan_id: Optional[str] = Field(None, description="Lesson plan ID")
    teacher_id: Optional[str] = Field(None, description="Teacher ID")
    learning_objective_id: Optional[str] = Field(None, description="Learning objective ID")
    
    # Assessment content
    title: str = Field(..., description="Assessment title")
    description: Optional[str] = Field(None, description="Assessment description")
    assessment_type: AssessmentType = Field(..., description="Assessment type")
    instructions: Optional[str] = Field(None, description="Instructions")
    
    # Question content
    question_text: Optional[str] = Field(None, description="Question text")
    question_type: Optional[str] = Field(None, description="Question type")
    options: List[str] = Field(default_factory=list, description="Options")
    correct_answer: Optional[str] = Field(None, description="Correct answer")
    scoring_rubric: Dict[str, Any] = Field(default_factory=dict, description="Scoring rubric")
    max_points: float = Field(..., description="Maximum points")
    
    # Assessment design
    difficulty_level: Optional[int] = Field(None, description="Difficulty level")
    estimated_time_minutes: Optional[int] = Field(None, description="Estimated time")
    cognitive_demand: Optional[str] = Field(None, description="Cognitive demand")
    content_area: Optional[str] = Field(None, description="Content area")
    
    # Technical specifications
    allows_multiple_attempts: bool = Field(..., description="Allows multiple attempts")
    time_limit_minutes: Optional[int] = Field(None, description="Time limit")
    randomize_options: bool = Field(..., description="Randomize options")
    requires_manual_grading: bool = Field(..., description="Requires manual grading")
    
    # Curriculum alignment
    curriculum_standards: List[str] = Field(default_factory=list, description="Curriculum standards")
    assessed_skills: List[str] = Field(default_factory=list, description="Assessed skills")
    
    # Processing metadata
    extraction_confidence: Optional[float] = Field(None, description="Extraction confidence")
    source_text: Optional[str] = Field(None, description="Source text")
    position_in_lesson: Optional[int] = Field(None, description="Position in lesson")


# Student Performance Schemas
class StudentPerformanceCreateSchema(BaseModel):
    """Schema for creating student performance"""
    student_id: str = Field(..., description="Student ID")
    lesson_plan_id: Optional[str] = Field(None, description="Lesson plan ID")
    assessment_item_id: Optional[str] = Field(None, description="Assessment item ID")
    learning_objective_id: Optional[str] = Field(None, description="Learning objective ID")
    
    # Performance data
    score: Optional[float] = Field(None, ge=0, description="Score")
    max_score: Optional[float] = Field(None, gt=0, description="Maximum score")
    percentage: Optional[float] = Field(None, ge=0, le=100, description="Percentage")
    performance_level: Optional[PerformanceLevel] = Field(None, description="Performance level")
    
    # Assessment details
    assessment_date: datetime = Field(..., description="Assessment date")
    time_taken_minutes: Optional[int] = Field(None, ge=0, description="Time taken")
    attempts: int = Field(1, ge=1, description="Number of attempts")
    
    # Response data
    student_response: Optional[str] = Field(None, description="Student response")
    feedback: Optional[str] = Field(None, description="Feedback")
    teacher_comments: Optional[str] = Field(None, description="Teacher comments")
    
    # Performance analysis
    strengths: Optional[List[str]] = Field(default_factory=list, description="Strengths")
    weaknesses: Optional[List[str]] = Field(default_factory=list, description="Weaknesses")
    improvement_suggestions: Optional[List[str]] = Field(default_factory=list, description="Improvement suggestions")
    next_steps: Optional[List[str]] = Field(default_factory=list, description="Next steps")
    
    # Context information
    learning_conditions: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Learning conditions")
    accommodations: Optional[List[str]] = Field(default_factory=list, description="Accommodations")


class StudentPerformanceResponseSchema(BaseKRUSchema):
    """Schema for student performance response"""
    student_id: str = Field(..., description="Student ID")
    lesson_plan_id: Optional[str] = Field(None, description="Lesson plan ID")
    assessment_item_id: Optional[str] = Field(None, description="Assessment item ID")
    learning_objective_id: Optional[str] = Field(None, description="Learning objective ID")
    
    # Performance data
    score: Optional[float] = Field(None, description="Score")
    max_score: Optional[float] = Field(None, description="Maximum score")
    percentage: Optional[float] = Field(None, description="Percentage")
    performance_level: Optional[PerformanceLevel] = Field(None, description="Performance level")
    
    # Assessment details
    assessment_date: datetime = Field(..., description="Assessment date")
    time_taken_minutes: Optional[int] = Field(None, description="Time taken")
    attempts: int = Field(..., description="Number of attempts")
    
    # Response data
    student_response: Optional[str] = Field(None, description="Student response")
    feedback: Optional[str] = Field(None, description="Feedback")
    teacher_comments: Optional[str] = Field(None, description="Teacher comments")
    
    # Performance analysis
    strengths: List[str] = Field(default_factory=list, description="Strengths")
    weaknesses: List[str] = Field(default_factory=list, description="Weaknesses")
    improvement_suggestions: List[str] = Field(default_factory=list, description="Improvement suggestions")
    next_steps: List[str] = Field(default_factory=list, description="Next steps")
    
    # Context information
    learning_conditions: Dict[str, Any] = Field(default_factory=dict, description="Learning conditions")
    accommodations: List[str] = Field(default_factory=list, description="Accommodations")
    
    # Processing metadata
    confidence_score: Optional[float] = Field(None, description="Confidence score")
    auto_graded: bool = Field(..., description="Auto graded")
    manual_review_required: bool = Field(..., description="Manual review required")


# KRU-specific SRO Schemas
class KRUExtractionRequestSchema(BaseModel):
    """Schema for KRU SRO extraction request"""
    content: str = Field(..., min_length=1, description="Lesson plan content")
    academic_context: str = Field(..., description="Academic context")
    extraction_options: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Extraction options")
    confidence_threshold: float = Field(0.7, ge=0.0, le=1.0, description="Confidence threshold")


class KRUExtractionResultSchema(BaseModel):
    """Schema for KRU SRO extraction result"""
    lesson_plan_id: Optional[str] = Field(None, description="Lesson plan ID")
    learning_objectives: List[str] = Field(default_factory=list, description="Learning objective IDs")
    assessment_items: List[str] = Field(default_factory=list, description="Assessment item IDs")
    student_performance_data: List[str] = Field(default_factory=list, description="Performance data IDs")
    sro_relationships: List[Dict[str, Any]] = Field(default_factory=list, description="SRO relationships")
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="Confidence score")
    processing_time: float = Field(..., ge=0.0, description="Processing time")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Metadata")


class KRURelationshipSchema(BaseModel):
    """Schema for KRU SRO relationships"""
    source_entity_type: str = Field(..., description="Source entity type")
    source_entity_id: str = Field(..., description="Source entity ID")
    target_entity_type: str = Field(..., description="Target entity type")
    target_entity_id: str = Field(..., description="Target entity ID")
    relationship_type: str = Field(..., description="Relationship type")
    relationship_strength: Optional[float] = Field(None, ge=0.0, le=1.0, description="Relationship strength")
    academic_context_id: Optional[str] = Field(None, description="Academic context ID")
    subject_area: Optional[SubjectArea] = Field(None, description="Subject area")
    academic_level: Optional[AcademicLevel] = Field(None, description="Academic level")
    confidence_score: Optional[float] = Field(None, ge=0.0, le=1.0, description="Confidence score")
    source_evidence: Optional[str] = Field(None, description="Source evidence")


# Analytics Schemas
class PerformanceAnalyticsSchema(BaseModel):
    """Schema for performance analytics"""
    student_id: str = Field(..., description="Student ID")
    subject_area: Optional[SubjectArea] = Field(None, description="Subject area")
    academic_level: Optional[AcademicLevel] = Field(None, description="Academic level")
    time_period: Optional[Dict[str, Any]] = Field(None, description="Time period")
    
    # Performance metrics
    average_score: Optional[float] = Field(None, ge=0.0, le=100.0, description="Average score")
    trend_analysis: Optional[Dict[str, Any]] = Field(None, description="Trend analysis")
    strength_areas: Optional[List[str]] = Field(None, description="Strength areas")
    improvement_areas: Optional[List[str]] = Field(None, description="Improvement areas")
    
    # Predictions
    predicted_performance: Optional[float] = Field(None, ge=0.0, le=100.0, description="Predicted performance")
    recommended_interventions: Optional[List[str]] = Field(None, description="Recommended interventions")


class LessonPlanAnalyticsSchema(BaseModel):
    """Schema for lesson plan analytics"""
    lesson_plan_id: str = Field(..., description="Lesson plan ID")
    
    # Content analytics
    objective_count: int = Field(..., ge=0, description="Number of objectives")
    assessment_count: int = Field(..., ge=0, description="Number of assessments")
    difficulty_distribution: Optional[Dict[str, int]] = Field(None, description="Difficulty distribution")
    
    # Quality metrics
    content_quality_score: Optional[float] = Field(None, ge=0.0, le=1.0, description="Content quality score")
    alignment_score: Optional[float] = Field(None, ge=0.0, le=1.0, description="Alignment score")
    completeness_score: Optional[float] = Field(None, ge=0.0, le=1.0, description="Completeness score")
    
    # Recommendations
    improvement_suggestions: Optional[List[str]] = Field(None, description="Improvement suggestions")
    resource_recommendations: Optional[List[str]] = Field(None, description="Resource recommendations")


# Validation Schemas
class CurriculumValidationSchema(BaseModel):
    """Schema for curriculum validation"""
    lesson_plan_id: str = Field(..., description="Lesson plan ID")
    curriculum_standards: List[str] = Field(..., description="Curriculum standards to validate against")
    
    # Validation results
    alignment_score: float = Field(..., ge=0.0, le=1.0, description="Alignment score")
    covered_standards: List[str] = Field(default_factory=list, description="Covered standards")
    missing_standards: List[str] = Field(default_factory=list, description="Missing standards")
    
    # Detailed analysis
    standard_coverage: Dict[str, Dict[str, Any]] = Field(default_factory=dict, description="Standard coverage details")
    gaps_analysis: Optional[List[str]] = Field(None, description="Gaps analysis")
    recommendations: Optional[List[str]] = Field(None, description="Recommendations")


# Teacher Classroom Assignment Schemas
class TeacherClassroomAssignmentBase(BaseModel):
    """Base schema for teacher classroom assignment"""
    classroom: str = Field(..., min_length=1, max_length=20, description="Classroom identifier")
    grade_level: int = Field(..., ge=1, le=12, description="Grade level")
    academic_year: str = Field(..., min_length=1, max_length=10, description="Academic year")
    semester: Optional[str] = Field(None, max_length=10, description="Semester")
    is_primary: bool = Field(False, description="Is primary assignment")


class TeacherClassroomAssignmentCreate(TeacherClassroomAssignmentBase):
    """Schema for creating teacher classroom assignment"""
    teacher_id: UUID = Field(..., description="Teacher ID")


class TeacherClassroomAssignmentResponse(TeacherClassroomAssignmentBase):
    """Schema for teacher classroom assignment response"""
    id: UUID = Field(..., description="Assignment ID")
    teacher_id: UUID = Field(..., description="Teacher ID")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")
    
    model_config = {"from_attributes": True}


# Curriculum Standards Schemas
class SchoolCurriculumStandardBase(BaseModel):
    """Base schema for school curriculum standard"""
    school_id: UUID = Field(..., description="School ID")
    standard_id: UUID = Field(..., description="Curriculum standard ID")
    is_active: bool = Field(default=True, description="Whether the standard is active")
    effective_date: date = Field(..., description="Effective date")
    expiry_date: Optional[date] = Field(None, description="Expiry date")


class SchoolCurriculumStandardCreate(SchoolCurriculumStandardBase):
    """Schema for creating school curriculum standard"""
    pass


class SchoolCurriculumStandardResponse(SchoolCurriculumStandardBase):
    """Schema for school curriculum standard response"""
    id: UUID = Field(..., description="School curriculum standard ID")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = {"from_attributes": True}


class CurriculumStandardResponse(BaseModel):
    """Schema for curriculum standard response"""
    id: UUID = Field(..., description="Curriculum standard ID")
    standard_code: str = Field(..., description="Standard code")
    standard_name: str = Field(..., description="Standard name")
    standard_body: str = Field(..., description="Standard body (OBEC, MOE, etc.)")
    subject_area: Optional[str] = Field(None, description="Subject area")
    grade_level: Optional[int] = Field(None, description="Grade level")
    is_active: bool = Field(default=True, description="Whether the standard is active")

    model_config = {"from_attributes": True}


# Error Schemas
class KRUErrorSchema(BaseModel):
    """Schema for KRU error responses"""
    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    details: Optional[Dict[str, Any]] = Field(None, description="Error details")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="Error timestamp")


# Utility Functions
def validate_lesson_plan_content(content: str) -> Tuple[bool, List[str]]:
    """Validate lesson plan content"""
    errors = []
    
    if not content or len(content.strip()) < 100:
        errors.append("Content too short")
    
    if len(content) > 50000:
        errors.append("Content too long")
    
    # Check for required sections
    required_sections = ["objectives", "activities", "assessment"]
    for section in required_sections:
        if section.lower() not in content.lower():
            errors.append(f"Missing section: {section}")
    
    return len(errors) == 0, errors


def validate_assessment_item(item: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """Validate assessment item"""
    errors = []
    
    if not item.get("question_text"):
        errors.append("Question text required")
    
    if not item.get("assessment_type"):
        errors.append("Assessment type required")
    
    if item.get("max_points", 0) <= 0:
        errors.append("Max points must be greater than 0")
    
    return len(errors) == 0, errors


# ---------------------------------------------------------------------------
# API Router Schemas (moved from app/api/v1/kru/router.py)
# ---------------------------------------------------------------------------

class ExtractRequest(BaseModel):
    document_id: str
    academic_context_id: str
    # V2.x: classroom-backed course cards pass their classroom id here; the
    # backend resolves it to (or auto-provisions) an AcademicContext.
    classroom_id: Optional[str] = None
    lesson_title: Optional[str] = None
    subject_area: Optional[str] = SubjectArea.MATHEMATICS.value
    academic_level: Optional[str] = AcademicLevel.PRIMARY.value
    duration_minutes: Optional[int] = 50
    # OBEC curriculum binding
    obec_strand_name: Optional[str] = None
    obec_standard_codes: Optional[List[str]] = None
    obec_indicator_ids: Optional[List[str]] = None
    obec_curriculum_year: Optional[int] = 2560
    # Reuse scan results to avoid context drift and duplicate LLM work
    pre_scanned_objectives: Optional[List[Dict[str, Any]]] = None
    pre_scanned_assessments: Optional[List[Dict[str, Any]]] = None
    pre_scanned_teaching_methods: Optional[List[str]] = None
    pre_scanned_activities: Optional[List[str]] = None
    pre_scanned_resources_needed: Optional[List[str]] = None
    pre_scanned_duration_minutes: Optional[int] = None
    # Metadata from scan
    unit_title: Optional[str] = None
    unit_number: Optional[int] = None
    lesson_number: Optional[int] = None


class CurriculumAlignmentItem(BaseModel):
    strand: Optional[str] = None
    standard_code: Optional[str] = None
    standard_title: Optional[str] = None
    curriculum_year: Optional[int] = None
    indicator_ids: List[str] = []
    indicator_texts: List[str] = []


class ScannedObjective(BaseModel):
    objective_text: str
    bloom_level: str = "understand"
    confidence_score: float = 0.75


class ScannedAssessment(BaseModel):
    assessment_name: str
    assessment_type: str = "formative"
    tool_type: str = "essay"
    max_score: float = 1.0


class ScanMetadataResponse(BaseModel):
    """Response from POST /kru/scan-metadata (2-Wave Adaptive Chunking)"""
    subject_area: Optional[str] = None
    grade_label: Optional[str] = None
    grade_level: Optional[int] = None
    academic_level: Optional[str] = None
    academic_year: Optional[str] = None
    semester: Optional[str] = None
    unit_number: Optional[int] = None
    lesson_number: Optional[int] = None
    unit_title: Optional[str] = None
    lesson_title: Optional[str] = None
    suggested_standard_codes: List[str] = []
    suggested_indicator_numbers: List[str] = []
    wave_used: int = 1
    confidence: Dict[str, float] = {}
    overall_confidence: float = 0.0
    missing_fields: List[str] = []
    message: str = ""
    curriculum_alignment: Optional[CurriculumAlignmentItem] = None
    learning_objectives: List[ScannedObjective] = []
    assessments: List[ScannedAssessment] = []
    teaching_methods: List[str] = []
    activities: List[str] = []
    resources_needed: List[str] = []
    duration_minutes: Optional[int] = None
    # Fine-tuning dataset provenance (populated when project_id is passed)
    document_id: Optional[str] = None
    oversized_warning: bool = False


class ScannedExamItem(BaseModel):
    """ข้อสอบแต่ละข้อที่สกัดได้จาก scan"""
    question_number: int
    question_text: str
    choices: Dict[str, str] = {}
    correct_answer: Optional[str] = None
    question_type: str = "multiple_choice"
    difficulty_level: int = 3
    bloom_level: str = "understand"
    cognitive_demand: str = "low"
    max_score: float = 1.0
    suggested_indicator: Optional[str] = None
    confidence_score: float = 0.75


class AssessmentScanResponse(BaseModel):
    """Response from POST /kru/scan-assessment"""
    subject_area: Optional[str] = None
    grade_label: Optional[str] = None
    grade_level: Optional[int] = None
    academic_level: Optional[str] = None
    academic_year: Optional[str] = None
    semester: Optional[str] = None
    unit_title: Optional[str] = None
    exam_title: Optional[str] = None
    total_items: int = 0
    # P14: declared total score from the exam header (cross-check signal)
    total_score: Optional[float] = None
    exam_items: List[ScannedExamItem] = []
    wave_used: int = 1
    llm_metadata_refined: bool = False
    confidence: Dict[str, float] = {}
    overall_confidence: float = 0.0
    missing_fields: List[str] = []
    message: str = ""
    curriculum_alignment: Optional[CurriculumAlignmentItem] = None
    is_exam_file: bool = True


class AcademicContextCreate(BaseModel):
    name: str
    academic_level: str
    subject_area: str
    grade_level: Optional[int] = None
    semester: Optional[str] = None
    academic_year: Optional[str] = None
    class_size: Optional[int] = None
    curriculum_standards: Optional[List[str]] = None
    language_of_instruction: Optional[str] = "Thai"


class AcademicContextUpdate(BaseModel):
    name: Optional[str] = None
    academic_level: Optional[str] = None
    subject_area: Optional[str] = None
    grade_level: Optional[int] = None
    semester: Optional[str] = None
    academic_year: Optional[str] = None
    class_size: Optional[int] = None
    curriculum_standards: Optional[List[str]] = None
    language_of_instruction: Optional[str] = None


class ClassroomCreate(BaseModel):
    name: str
    grade_level: int
    semester: str
    academic_year: str
    class_size: Optional[int] = None


class ClassroomUpdate(BaseModel):
    name: Optional[str] = None
    grade_level: Optional[int] = None
    semester: Optional[str] = None
    academic_year: Optional[str] = None
    class_size: Optional[int] = None


class BulkStudentItem(BaseModel):
    anonymized_id: str
    encrypted_name: str
    encrypted_student_id: str
    classroom_id: UUID
    encryption_key_version: int


class BulkStudentCreate(BaseModel):
    items: List[BulkStudentItem]


class VerifyLessonPlanRequest(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    learning_objectives_text: Optional[str] = None
    teaching_materials: Optional[List[str]] = None
    teaching_methods: Optional[List[str]] = None
    assessment_methods: Optional[List[str]] = None
    homework_assignment: Optional[str] = None
    vocabulary_terms: Optional[List[str]] = None
    prerequisite_knowledge: Optional[List[str]] = None
    curriculum_standards: Optional[List[str]] = None
    duration_minutes: Optional[int] = None


class ObjectiveUpdate(BaseModel):
    id: Optional[str] = None
    title: str
    description: str = ""
    bloom_taxonomy_level: str
    difficulty_level: Optional[int] = None


class AssessmentUpdate(BaseModel):
    id: Optional[str] = None
    title: str
    assessment_type: str
    question_type: Optional[str] = None
    max_points: float = 1.0


class LessonPlanUpdateRequest(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    unit_number: Optional[int] = None
    unit_title: Optional[str] = None
    lesson_number: Optional[int] = None
    duration_minutes: Optional[int] = None
    teaching_methods: Optional[List[str]] = None
    teaching_materials: Optional[List[str]] = None
    resources_needed: Optional[List[str]] = None
    homework_assignment: Optional[str] = None
    subject_area: Optional[str] = None
    grade_level: Optional[int] = None
    obec_strand_name: Optional[str] = None
    obec_standard_codes: Optional[List[str]] = None
    obec_indicator_ids: Optional[List[str]] = None
    sections: Optional[List[Dict[str, Any]]] = None  # Decision B1 structured sections
    objectives: Optional[List[ObjectiveUpdate]] = None
    assessments: Optional[List[AssessmentUpdate]] = None


class StudentUpdate(BaseModel):
    encrypted_name: Optional[str] = None
    encrypted_student_id: Optional[str] = None


# ---------------------------------------------------------------------------
# Schema v1.2 — Exam Ingestion Pipeline
# ---------------------------------------------------------------------------

class AssociatedObject(BaseModel):
    type: str = Field(..., description="image or equation")
    id: str = Field(..., description="Object reference ID")


class AttachImageRequest(BaseModel):
    parent_image_b64: Optional[str] = Field(None, description="Base64-encoded image data")
    parent_image_url: Optional[str] = Field(None, description="URL path to the image")
    parent_context_type: Optional[str] = Field("image", description="Context type: image, mixed")


class AssessmentItemUpdateRequest(BaseModel):
    """HITL per-item edit (PATCH /assessment-items/{item_id})."""

    question_no: Optional[int] = None
    question_body: Optional[str] = None
    question_type_v2: Optional[str] = None
    choices: Optional[List[str]] = None
    choices_reference: Optional[str] = None
    correct_answer: Optional[str] = None
    correct_answer_explain: Optional[str] = None
    bloom_level: Optional[str] = None
    difficulty_label: Optional[str] = None
    obec_indicator_code: Optional[str] = None
    parent_context_markdown: Optional[str] = None


class FinalizeReviewRequest(BaseModel):
    """HITL review status transition.

    status: "verified" | "needs_review" | "pending_review"
    Only "verified" records verified_at/reviewed_by (audit trail).
    """

    status: str = Field("verified", description="Target review_status")
    note: Optional[str] = Field(None, description="Optional reviewer note")


class VerifyExtractionRequest(BaseModel):
    """Layer-2 LLM verifier input (P5)."""

    source_type: str = Field("exam", description="exam | lesson_plan")
    force_llm: bool = Field(False, description="Skip the deterministic gate and always call LLM")


class AnalyzeTaxonomyRequest(BaseModel):
    force_refresh: bool = Field(False, description="Force LLM re-analysis even if cache exists")


class TaxonomyResultItem(BaseModel):
    question_no: Optional[str] = Field(None)
    question_body_hash: str
    bloom_level: str
    obec_indicators: List[str] = Field(default_factory=list)
    source: str = Field("LLM_ANALYSIS")


class AnalyzeTaxonomyResponse(BaseModel):
    batch_id: str
    total_questions: int
    cache_hits: int
    cache_misses: int
    results: List[TaxonomyResultItem] = Field(default_factory=list)
    estimated_cost_usd: float = 0.0
    estimated_cost_thb: float = 0.0


class LLMUsageSummaryResponse(BaseModel):
    total_requests: int = 0
    total_prompt_tokens: int = 0
    total_output_tokens: int = 0
    total_tokens: int = 0
    total_cost_usd: float = 0.0
    total_cost_thb: float = 0.0
    by_task_type: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
    by_provider: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
    recent_requests: List[Dict[str, Any]] = Field(default_factory=list)
    # Extended platform metrics (Phase 1.5)
    avg_tokens_per_exam_extraction: float = 0.0
    total_users: int = 0
    active_users_7d: int = 0
    active_users_30d: int = 0
    total_uploads: int = 0
    total_assessment_items: int = 0
    total_exam_batches: int = 0
    total_score_records: int = 0


class ExamBatchResponse(BaseModel):
    id: str
    source_filename: str
    status: str
    pipeline_version: Optional[str] = None
    layout_type: Optional[str] = None
    total_items_extracted: Optional[int] = None
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
