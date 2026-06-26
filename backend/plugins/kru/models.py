"""
KRU Plugin Data Models for SRO App V2
Educational domain models for lesson plans, learning objectives, assessments, and performance tracking

Reference: KRU_Architecture_Summary.md - Database Schema, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

from sqlalchemy import Column, String, Text, Integer, Float, DateTime, Boolean, ForeignKey, JSON, Enum as SQLEnum, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime, timezone
from enum import Enum
import uuid
import logging

from app.database.base import Base

logger = logging.getLogger(__name__)


class AcademicLevel(str, Enum):
    """Academic level enumeration"""
    KINDERGARTEN = "kindergarten"
    PRIMARY = "primary"
    LOWER_SECONDARY = "lower_secondary"
    UPPER_SECONDARY = "upper_secondary"
    HIGH_SCHOOL = "high_school"
    UNIVERSITY = "university"


class SubjectArea(str, Enum):
    """Subject area enumeration"""
    MATHEMATICS = "mathematics"
    SCIENCE = "science"
    LANGUAGE_ARTS = "language_arts"
    SOCIAL_STUDIES = "social_studies"
    PHYSICAL_EDUCATION = "physical_education"
    ARTS = "arts"
    MUSIC = "music"
    TECHNOLOGY = "technology"
    FOREIGN_LANGUAGE = "foreign_language"


class AssessmentType(str, Enum):
    """Assessment type enumeration"""
    FORMATIVE = "formative"
    SUMMATIVE = "summative"
    DIAGNOSTIC = "diagnostic"
    PEER_ASSESSMENT = "peer_assessment"
    SELF_ASSESSMENT = "self_assessment"
    PERFORMANCE_TASK = "performance_task"


class LearningOutcomeLevel(str, Enum):
    """Learning outcome level based on Bloom's taxonomy"""
    REMEMBER = "remember"
    UNDERSTAND = "understand"
    APPLY = "apply"
    ANALYZE = "analyze"
    EVALUATE = "evaluate"
    CREATE = "create"


class PerformanceLevel(str, Enum):
    """Student performance level"""
    EXCELLENT = "excellent"
    GOOD = "good"
    SATISFACTORY = "satisfactory"
    NEEDS_IMPROVEMENT = "needs_improvement"
    UNSATISFACTORY = "unsatisfactory"


class School(Base):
    """School model"""
    __tablename__ = "schools"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    code = Column(String(50), unique=True, nullable=False)
    address = Column(Text)
    district = Column(String(100))
    province = Column(String(100))
    country = Column(String(100), default="Thailand")
    school_type = Column(String(50))  # public, private, charter
    academic_levels = Column(JSON)  # List of academic levels offered
    contact_email = Column(String(255))
    contact_phone = Column(String(50))
    website = Column(String(255))
    school_mode_enabled = Column(Boolean, default=False, nullable=False)
    default_standards = Column(JSON, default=lambda: ["OBEC", "MOE"])
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    # Relationships
    teachers = relationship("Teacher", back_populates="school")
    lesson_plans = relationship("LessonPlan", back_populates="school")
    academic_contexts = relationship("AcademicContext", back_populates="school")
    encryption_keys = relationship("SchoolEncryptionKey", back_populates="school", cascade="all, delete-orphan")
    curriculum_standards = relationship("SchoolCurriculumStandard", back_populates="school", cascade="all, delete-orphan")


class Teacher(Base):
    """Teacher model"""
    __tablename__ = "teachers"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True, unique=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    employee_id = Column(String(50), unique=True)
    department = Column(String(100))
    subjects = Column(JSON)  # List of subjects taught
    academic_levels = Column(JSON)  # List of academic levels taught
    years_of_experience = Column(Integer)
    qualifications = Column(JSON)  # List of degrees and certifications
    specialization = Column(String(255))
    preferred_standards = Column(JSON, default=list)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    # Relationships
    school = relationship("School", back_populates="teachers")
    lesson_plans = relationship("LessonPlan", back_populates="teacher")
    assessment_items = relationship("AssessmentItem", back_populates="teacher")
    classroom_assignments = relationship("TeacherClassroomAssignment", back_populates="teacher", cascade="all, delete-orphan")
    encryption_keys = relationship("TeacherEncryptionKey", back_populates="teacher", cascade="all, delete-orphan")


class AcademicContext(Base):
    """Academic context model"""
    __tablename__ = "academic_contexts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=False)
    name = Column(String(255), nullable=False)
    academic_level = Column(String(50), nullable=False)  # Changed from Enum to String to support custom values
    subject_area = Column(String(100), nullable=False)  # Changed from Enum to String to support custom values
    grade_level = Column(Integer)  # 1-12 for K-12
    semester = Column(String(20))  # e.g., "1/2023", "2/2023"
    academic_year = Column(String(10))  # e.g., "2023"
    curriculum_standards = Column(JSON)  # OBEC, MOE, etc.
    learning_hours = Column(Integer)  # Total learning hours for the context
    class_size = Column(Integer)
    special_needs = Column(JSON)  # Special educational needs considerations
    language_of_instruction = Column(String(50), default="Thai")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    # Relationships
    school = relationship("School", back_populates="academic_contexts")
    lesson_plans = relationship("LessonPlan", back_populates="academic_context")
    learning_objectives = relationship("LearningObjective", back_populates="academic_context")


class LessonPlan(Base):
    """Lesson plan model"""
    __tablename__ = "lesson_plans"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=False)
    teacher_id = Column(UUID(as_uuid=True), ForeignKey("teachers.id"), nullable=False)
    academic_context_id = Column(UUID(as_uuid=True), ForeignKey("academic_contexts.id"), nullable=False)
    title = Column(String(500), nullable=False)
    description = Column(Text)
    subject_area = Column(String(100), nullable=False)  # Changed from Enum to String to support custom values
    academic_level = Column(String(50), nullable=False)  # Changed from Enum to String to support custom values
    grade_level = Column(Integer)
    duration_minutes = Column(Integer, nullable=False)
    lesson_date = Column(DateTime(timezone=True))
    unit_number = Column(Integer)
    unit_title = Column(String(255))
    lesson_number = Column(Integer)
    
    # Content sections
    learning_objectives_text = Column(Text)
    teaching_materials = Column(JSON)
    teaching_methods = Column(JSON)
    assessment_methods = Column(JSON)
    homework_assignment = Column(Text)
    differentiation_strategies = Column(JSON)
    
    # Metadata
    curriculum_standards = Column(JSON)  # Linked curriculum standards
    prerequisite_knowledge = Column(JSON)
    vocabulary_terms = Column(JSON)
    resources_needed = Column(JSON)
    safety_considerations = Column(Text)

    # OBEC curriculum binding
    obec_strand_name = Column(String(200))           # e.g. "จำนวนและพีชคณิต"
    obec_standard_codes = Column(JSON)             # e.g. ["ค1.1", "ค1.2"]
    obec_indicator_ids = Column(JSON)              # e.g. ["ม1_ค1.1_G01"]
    obec_curriculum_year = Column(Integer)         # e.g. 2560
    
    # Processing metadata
    content_hash = Column(String(64))  # For duplicate detection
    processing_status = Column(String(20), default="pending")  # pending, processing, completed, failed
    extraction_confidence = Column(Float)
    sro_extracted_at = Column(DateTime(timezone=True))
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    # Relationships
    school = relationship("School", back_populates="lesson_plans")
    teacher = relationship("Teacher", back_populates="lesson_plans")
    academic_context = relationship("AcademicContext", back_populates="lesson_plans")
    learning_objectives = relationship("LearningObjective", back_populates="lesson_plan")
    assessment_items = relationship("AssessmentItem", back_populates="lesson_plan")
    student_performances = relationship("StudentPerformance", back_populates="lesson_plan")


class LearningObjective(Base):
    """Learning objective model"""
    __tablename__ = "learning_objectives"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lesson_plan_id = Column(UUID(as_uuid=True), ForeignKey("lesson_plans.id"), nullable=False)
    academic_context_id = Column(UUID(as_uuid=True), ForeignKey("academic_contexts.id"))
    
    # Objective content
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=False)
    bloom_taxonomy_level = Column(SQLEnum(LearningOutcomeLevel), nullable=False)
    
    # Objective classification
    objective_type = Column(String(50))  # knowledge, skill, attitude, competency
    cognitive_domain = Column(String(100))
    psychomotor_domain = Column(String(100))
    affective_domain = Column(String(100))
    
    # Measurement and assessment
    is_measurable = Column(Boolean, default=True)
    measurement_criteria = Column(JSON)  # How to measure achievement
    success_indicators = Column(JSON)
    assessment_methods = Column(JSON)
    
    # Curriculum alignment
    curriculum_standards = Column(JSON)  # Linked standards
    prerequisite_objectives = Column(JSON)  # IDs of prerequisite objectives
    
    # Metadata
    difficulty_level = Column(Integer)  # 1-5 scale
    estimated_time_minutes = Column(Integer)
    teaching_strategies = Column(JSON)
    
    # Processing metadata
    extraction_confidence = Column(Float)
    source_text = Column(Text)  # Original text from which objective was extracted
    position_in_lesson = Column(Integer)
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    # Relationships
    lesson_plan = relationship("LessonPlan", back_populates="learning_objectives")
    academic_context = relationship("AcademicContext", back_populates="learning_objectives")
    assessment_items = relationship("AssessmentItem", back_populates="learning_objective")
    student_performances = relationship("StudentPerformance", back_populates="learning_objective")


class AssessmentItem(Base):
    """Assessment item model"""
    __tablename__ = "assessment_items"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lesson_plan_id = Column(UUID(as_uuid=True), ForeignKey("lesson_plans.id"))
    teacher_id = Column(UUID(as_uuid=True), ForeignKey("teachers.id"))
    learning_objective_id = Column(UUID(as_uuid=True), ForeignKey("learning_objectives.id"))
    
    # Assessment content
    title = Column(String(500), nullable=False)
    description = Column(Text)
    assessment_type = Column(SQLEnum(AssessmentType), nullable=False)
    instructions = Column(Text)
    
    # Question content
    question_text = Column(Text)
    question_type = Column(String(50))  # multiple_choice, true_false, short_answer, essay, performance
    options = Column(JSON)  # For multiple choice questions
    correct_answer = Column(Text)
    scoring_rubric = Column(JSON)
    max_points = Column(Float, default=1.0)
    
    # Assessment design
    difficulty_level = Column(Integer)  # 1-5 scale
    estimated_time_minutes = Column(Integer)
    cognitive_demand = Column(String(100))  # Based on Webb's Depth of Knowledge
    content_area = Column(String(100))
    
    # Technical specifications
    allows_multiple_attempts = Column(Boolean, default=False)
    time_limit_minutes = Column(Integer)
    randomize_options = Column(Boolean, default=False)
    requires_manual_grading = Column(Boolean, default=False)
    
    # Curriculum alignment
    curriculum_standards = Column(JSON)
    assessed_skills = Column(JSON)
    
    # Processing metadata
    extraction_confidence = Column(Float)
    source_text = Column(Text)
    position_in_lesson = Column(Integer)
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    # Relationships
    lesson_plan = relationship("LessonPlan", back_populates="assessment_items")
    teacher = relationship("Teacher", back_populates="assessment_items")
    learning_objective = relationship("LearningObjective", back_populates="assessment_items")
    student_performances = relationship("StudentPerformance", back_populates="assessment_item")


class Student(Base):
    """Student model"""
    __tablename__ = "students"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"))
    student_id = Column(String(50), unique=True, nullable=False)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    date_of_birth = Column(DateTime(timezone=True))
    gender = Column(String(10))
    grade_level = Column(Integer)
    classroom = Column(String(20))

    # Encryption / Anonymization fields
    anonymized_id = Column(String(50), nullable=True, unique=True)
    encrypted_name = Column(Text, nullable=True)
    encrypted_student_id = Column(Text, nullable=True)
    encryption_key_version = Column(Integer, nullable=True, server_default='1')
    teacher_id = Column(UUID(as_uuid=True), ForeignKey("teachers.id"), nullable=True)
    school_encryption_key_version = Column(Integer, nullable=True)

    # Academic information
    academic_level = Column(String(50))  # Changed from Enum to String to support custom values
    enrollment_date = Column(DateTime(timezone=True))
    special_needs = Column(JSON)
    language_background = Column(JSON)
    learning_preferences = Column(JSON)
    
    # Contact information
    parent_guardian_name = Column(String(255))
    parent_guardian_phone = Column(String(50))
    parent_guardian_email = Column(String(255))
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    # Relationships
    school = relationship("School")
    teacher = relationship("Teacher")
    performances = relationship("StudentPerformance", back_populates="student")


class StudentPerformance(Base):
    """Student performance model"""
    __tablename__ = "student_performances"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), nullable=False)
    lesson_plan_id = Column(UUID(as_uuid=True), ForeignKey("lesson_plans.id"))
    assessment_item_id = Column(UUID(as_uuid=True), ForeignKey("assessment_items.id"))
    learning_objective_id = Column(UUID(as_uuid=True), ForeignKey("learning_objectives.id"))
    
    # Performance data
    score = Column(Float)
    max_score = Column(Float)
    percentage = Column(Float)
    performance_level = Column(SQLEnum(PerformanceLevel))
    
    # Assessment details
    assessment_date = Column(DateTime(timezone=True), nullable=False)
    time_taken_minutes = Column(Integer)
    attempts = Column(Integer, default=1)
    
    # Response data
    student_response = Column(Text)
    feedback = Column(Text)
    teacher_comments = Column(Text)
    
    # Performance analysis
    strengths = Column(JSON)
    weaknesses = Column(JSON)
    improvement_suggestions = Column(JSON)
    next_steps = Column(JSON)
    
    # Context information
    learning_conditions = Column(JSON)  # Environment, time, etc.
    accommodations = Column(JSON)  # Special accommodations provided
    
    # Processing metadata
    confidence_score = Column(Float)
    auto_graded = Column(Boolean, default=False)
    manual_review_required = Column(Boolean, default=False)
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    # Plaintext Metadata Columns for fast query without decryption
    composite_token = Column(String(50), index=True, nullable=False)  # STD-999-G1-C1-Y2569-MATH
    grade_level = Column(Integer, index=True)  # 1-12
    classroom_token = Column(String(20), index=True)  # ม.1/1
    academic_year = Column(String(10), index=True)  # 2569
    subject_code = Column(String(20), index=True)  # MATH
    
    # Relationships
    student = relationship("Student", back_populates="performances")
    lesson_plan = relationship("LessonPlan", back_populates="student_performances")
    assessment_item = relationship("AssessmentItem", back_populates="student_performances")
    learning_objective = relationship("LearningObjective", back_populates="student_performances")


class KRUSRORelationship(Base):
    """KRU-specific SRO relationships"""
    __tablename__ = "kru_sro_relationships"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_entity_type = Column(String(50), nullable=False)  # lesson_plan, objective, assessment, student
    source_entity_id = Column(UUID(as_uuid=True), nullable=False)
    target_entity_type = Column(String(50), nullable=False)
    target_entity_id = Column(UUID(as_uuid=True), nullable=False)
    
    # Relationship type
    relationship_type = Column(String(100), nullable=False)  # teaches, assesses, requires, demonstrates, etc.
    relationship_strength = Column(Float)  # 0.0-1.0 confidence
    
    # Educational context
    academic_context_id = Column(UUID(as_uuid=True), ForeignKey("academic_contexts.id"))
    subject_area = Column(String(100))  # Changed from Enum to String to support custom values
    academic_level = Column(String(50))  # Changed from Enum to String to support custom values
    
    # Metadata
    extraction_method = Column(String(50))
    confidence_score = Column(Float)
    source_evidence = Column(Text)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    
    # Relationships
    academic_context = relationship("AcademicContext")


class CurriculumStandard(Base):
    """Curriculum standards model"""
    __tablename__ = "curriculum_standards"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    standard_code = Column(String(50), unique=True, nullable=False)
    standard_name = Column(String(500), nullable=False)
    description = Column(Text)
    
    # Standard classification
    standard_body = Column(String(100))  # OBEC, MOE, Common Core, etc.
    subject_area = Column(String(100))  # Changed from Enum to String to support custom values
    academic_level = Column(String(50))  # Changed from Enum to String to support custom values
    grade_level = Column(Integer)
    
    # Standard hierarchy
    strand = Column(String(100))
    substrand = Column(String(100))
    standard_category = Column(String(100))
    
    # Standard content
    learning_expectations = Column(JSON)
    performance_indicators = Column(JSON)
    assessment_criteria = Column(JSON)
    
    # Metadata
    is_active = Column(Boolean, default=True)
    effective_date = Column(DateTime(timezone=True))
    expiry_date = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))


class SchoolCurriculumStandard(Base):
    """Junction table: schools ↔ curriculum_standards"""
    __tablename__ = "school_curriculum_standards"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False)
    standard_id = Column(UUID(as_uuid=True), ForeignKey("curriculum_standards.id", ondelete="CASCADE"), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    effective_date = Column(DateTime(timezone=True))
    expiry_date = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    school = relationship("School")
    standard = relationship("CurriculumStandard")


class KRUMetadata(Base):
    """KRU plugin metadata"""
    __tablename__ = "kru_metadata"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    key = Column(String(100), nullable=False)
    value = Column(JSON)
    description = Column(Text)
    category = Column(String(50))
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))


class TeacherClassroomAssignment(Base):
    """Teacher classroom assignment model for RBAC"""
    __tablename__ = "teacher_classroom_assignments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    teacher_id = Column(UUID(as_uuid=True), ForeignKey("teachers.id", ondelete="CASCADE"), nullable=False)
    classroom = Column(String(20), nullable=False)
    grade_level = Column(Integer, nullable=False)
    academic_year = Column(String(10), nullable=False)
    semester = Column(String(10))
    is_primary = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    # Relationships
    teacher = relationship("Teacher", back_populates="classroom_assignments")
    
    __table_args__ = (
        UniqueConstraint('teacher_id', 'classroom', 'academic_year', 'semester'),
    )


class TeacherEncryptionKey(Base):
    """Teacher encryption key model for student data anonymization"""
    __tablename__ = "teacher_encryption_keys"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    teacher_id = Column(UUID(as_uuid=True), ForeignKey("teachers.id", ondelete="CASCADE"), nullable=False)
    key_hash = Column(String(64), nullable=False)
    key_version = Column(Integer, nullable=False, default=1)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    expires_at = Column(DateTime(timezone=True))
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    
    teacher = relationship("Teacher", back_populates="encryption_keys")
    
    __table_args__ = (UniqueConstraint('teacher_id', 'key_version'),)


class SchoolEncryptionKey(Base):
    """School encryption key model for student data anonymization"""
    __tablename__ = "school_encryption_keys"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id", ondelete="CASCADE"), nullable=False)
    key_hash = Column(String(64), nullable=False)
    key_version = Column(Integer, nullable=False, default=1)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    expires_at = Column(DateTime(timezone=True))
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    
    school = relationship("School", back_populates="encryption_keys")
    
    __table_args__ = (UniqueConstraint('school_id', 'key_version'),)


class TeacherConsent(Base):
    """PDPA Audit Trail for teacher consent logging"""
    __tablename__ = "teacher_consents"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    teacher_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    action_type = Column(String(50), nullable=False)  # UPLOAD_CLASS_LIST_AND_CONFIRMED_PDPA
    classroom_token = Column(String(20))
    academic_year = Column(String(10))
    ip_address = Column(String(45))
    user_agent = Column(Text)
    timestamp = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    
    # Indexes
    __table_args__ = (
        UniqueConstraint('teacher_id', 'action_type', 'classroom_token', 'academic_year', name='uix_teacher_consent'),
    )


class AINarrativeDataset(Base):
    """Pure text data reservoir for ThaiLLM bulk export"""
    __tablename__ = "ai_narrative_dataset"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    composite_token = Column(String(50), index=True, nullable=False)  # No FK to students
    narrative_text = Column(Text, nullable=False)
    extra_metadata = Column(JSON)  # grade_level, subject, bloom_level, etc.
    export_status = Column(String(20), default="pending")  # pending, exported, donated
    anonymization_status = Column(String(20), default="pending")  # pending, scanned, cleaned
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    exported_at = Column(DateTime(timezone=True))


class KeyMigrationLog(Base):
    """Key migration log for tracking encryption key changes"""
    __tablename__ = "key_migration_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=False)
    migration_type = Column(String(20))
    from_key_type = Column(String(20))
    to_key_type = Column(String(20))
    students_migrated = Column(Integer)
    migrated_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    reason = Column(Text)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class Classroom(Base):
    """Classroom model — subject-agnostic, purely structural"""
    __tablename__ = "classrooms"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=False)
    teacher_id = Column(UUID(as_uuid=True), ForeignKey("teachers.id"), nullable=False)
    name = Column(String(100), nullable=False)  # e.g. "ป.4/1", "ม.1/3"
    grade_level = Column(Integer, nullable=False)  # 1-12
    semester = Column(String(20), nullable=False)  # "1", "2", "3"
    academic_year = Column(String(10), nullable=False)
    class_size = Column(Integer, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    school = relationship("School")
    teacher = relationship("Teacher")
    subjects = relationship("ClassroomSubject", back_populates="classroom", cascade="all, delete-orphan")


class ClassroomSubject(Base):
    """Bridge table linking a classroom to one or more subject areas & curriculum years"""
    __tablename__ = "classroom_subjects"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    classroom_id = Column(UUID(as_uuid=True), ForeignKey("classrooms.id", ondelete="CASCADE"), nullable=False)
    subject_area = Column(String(100), nullable=False)  # "mathematics", "science", …
    curriculum_year = Column(Integer, nullable=True)  # 2551, 2560, …
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    # Relationships
    classroom = relationship("Classroom", back_populates="subjects")
