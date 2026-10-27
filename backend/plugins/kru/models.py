"""
KRU Plugin Data Models for SRO App V2
Educational domain models for lesson plans, learning objectives, assessments, and performance tracking

Reference: KRU_Architecture_Summary.md - Database Schema, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

from sqlalchemy import Column, String, Text, Integer, Float, DateTime, Boolean, ForeignKey, JSON, Enum as SQLEnum, UniqueConstraint, Numeric, BigInteger, Index
from sqlalchemy.orm import relationship, validates
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime, timezone
from enum import Enum
import uuid
import logging

from app.database.base import Base
from app.models.project import Project  # noqa: F401 — referenced by AcademicContext relationship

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
    """Subject area enumeration.

    Legacy values (mathematics, science, language_arts, social_studies,
    physical_education, arts, music, technology, foreign_language) are kept
    for backward compatibility with existing DB records.

    OBEC canonical additions (per สพฐ. 8 core subjects):
      - CAREER: การงานอาชีพ (was incorrectly merged into "technology" before)
      - HEALTH_PHYSICAL: สุขศึกษาและพลศึกษา (canonical merge of health + PE)
    """
    MATHEMATICS = "mathematics"
    SCIENCE = "science"
    LANGUAGE_ARTS = "language_arts"
    SOCIAL_STUDIES = "social_studies"
    PHYSICAL_EDUCATION = "physical_education"
    ARTS = "arts"
    MUSIC = "music"
    TECHNOLOGY = "technology"
    FOREIGN_LANGUAGE = "foreign_language"
    # OBEC canonical additions
    CAREER = "career"                       # การงานอาชีพ
    HEALTH_PHYSICAL = "health_physical"     # สุขศึกษาและพลศึกษา


class AssessmentType(str, Enum):
    """Assessment type enumeration"""
    FORMATIVE = "formative"
    SUMMATIVE = "summative"
    DIAGNOSTIC = "diagnostic"
    PEER_ASSESSMENT = "peer_assessment"
    SELF_ASSESSMENT = "self_assessment"
    PERFORMANCE_TASK = "performance_task"


class AssessmentSourceType(str, Enum):
    """Assessment source type enumeration"""
    LESSON_PLAN = "lesson_plan"
    EXAM = "exam"
    MANUAL = "manual"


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
    teacher_code = Column(String(50), index=True, nullable=True)
    department = Column(String(100), nullable=True)
    program_type = Column(String(20), nullable=True)  # regular | mep | ep (sro 2.01 — MEP head scope)
    academic_rank = Column(String(100), nullable=True)
    title = Column(String(20), nullable=True)  # คำนำหน้า: นาย | นาง | นางสาว | อื่นๆ
    academic_roles = Column(JSON, nullable=True)  # บทบาทพิเศษ: ["หัวหน้ากลุ่มสาระ", ...]
    status = Column(String(20), nullable=True, default="active")  # active | on_leave | seconded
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
    user = relationship("User", back_populates="teacher", uselist=False)
    school = relationship("School", back_populates="teachers")
    lesson_plans = relationship("LessonPlan", back_populates="teacher")
    assessment_items = relationship("AssessmentItem", back_populates="teacher")
    classroom_assignments = relationship("TeacherClassroomAssignment", back_populates="teacher", cascade="all, delete-orphan")
    term_assignments = relationship("TeacherTermAssignment", back_populates="teacher", cascade="all, delete-orphan")
    encryption_keys = relationship("TeacherEncryptionKey", back_populates="teacher", cascade="all, delete-orphan")

    @property
    def full_name(self) -> str:
        """Helper property to return full name"""
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}".strip()
        return self.first_name or self.last_name or ""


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
    
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="SET NULL"), nullable=True)
    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True, index=True)
    # Optional link to the school subject catalog (school_subjects) — set when
    # the card's วิชา name resolves in the catalog (ไม่ auto-link แบบเดา).
    subject_id = Column(UUID(as_uuid=True), ForeignKey("school_subjects.id", ondelete="SET NULL"), nullable=True)
    
    # Relationships
    school = relationship("School", back_populates="academic_contexts")
    project = relationship("Project")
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

    # ── Structured sections (Decision B1, plan-92aded7d932311d8) ──────────
    # [{section_key, section_type, title, content_markdown, order}] — enables
    # section-level regeneration / HITL editing without re-extraction.
    sections = Column(JSON, nullable=True)

    # ── Plan versioning (Decision B2) ─────────────────────────────────────
    version = Column(Integer, default=1, nullable=False)
    derived_from_plan_id = Column(
        UUID(as_uuid=True), ForeignKey("lesson_plans.id", ondelete="SET NULL"), nullable=True
    )

    # ── Human-in-the-loop review (Decision C1) ────────────────────────────
    review_status = Column(String(20), default="pending_review", index=True, nullable=False)
    verified_at = Column(DateTime(timezone=True), nullable=True)
    reviewed_by = Column(UUID(as_uuid=True), nullable=True)  # stores User.id

    # Processing metadata
    content_hash = Column(String(64))  # For duplicate detection
    processing_status = Column(String(20), default="pending")  # pending, processing, completed, failed
    extraction_confidence = Column(Float)
    sro_extracted_at = Column(DateTime(timezone=True))

    # ── Source document link (Decision: store raw DOCX/PDF for fine-tuning) ──
    # Points to the documents row holding the original uploaded file so the
    # raw source can be retrieved later for dataset assembly without
    # re-extraction. Nullable for legacy rows created before this column.
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="SET NULL"), nullable=True, index=True)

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
    lesson_plan_id = Column(UUID(as_uuid=True), ForeignKey("lesson_plans.id", ondelete="SET NULL"), nullable=True)
    document_id = Column(String(36), nullable=True)  # SQLite: store UUID as TEXT
    teacher_id = Column(UUID(as_uuid=True), ForeignKey("teachers.id", ondelete="SET NULL"), nullable=True)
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

    # ── Universal Academic Dimensions (Open API Filter Keys) ──────
    subject_area_code = Column(String(10), index=True, nullable=True)  # e.g. T01, MA, SC
    subject_area_name_th = Column(String(100), nullable=True)
    grade_level = Column(String(5), index=True, nullable=True)  # P1-P6, M1-M6
    obec_indicator_code = Column(String(30), index=True, nullable=True)  # e.g. ต 1.1 ป.3/2
    obec_indicator_text = Column(Text, nullable=True)
    difficulty_label = Column(String(20), index=True, nullable=True)  # easy, medium, hard

    # ── Atomic Question Content (from AI Pipeline) ────────────────
    question_no = Column(Integer, nullable=True)  # order in source document
    question_body = Column(Text, nullable=True)  # cleaned question body
    question_type_v2 = Column(String(30), nullable=True)  # MULTIPLE_CHOICE, UNSCRAMBLE, etc.
    choices = Column(JSON, nullable=True)  # structured choices (JSONB in PostgreSQL via migration)
    correct_answer_explain = Column(Text, nullable=True)

    # ── Context Flattening Fields ─────────────────────────────────
    has_parent_context = Column(Boolean, default=False, nullable=False)
    parent_context_type = Column(String(20), nullable=True)  # text, table, image, mixed
    parent_context_markdown = Column(Text, nullable=True)
    parent_image_b64 = Column(Text, nullable=True)  # Base64 inline (PDF source only)
    parent_image_url = Column(Text, nullable=True)  # URL path (image source)

    # ── Schema v1.2 Fields ─────────────────────────────────────────
    question_body_hash = Column(String(64), nullable=True, index=True)
    choices_reference = Column(String(100), nullable=True)
    bloom_level = Column(String(30), nullable=True, index=True)
    obec_indicators = Column(JSON, nullable=True)
    associated_objects = Column(JSON, nullable=True)

    # ── Deterministic/LLM verification report (Decision C2) ───────────────
    # {score, passed, checks: [...], verifier: "deterministic"|"llm"} from
    # extraction_validator / verify-extraction endpoint.
    verification_report = Column(JSON, nullable=True)

    # ── Pipeline Audit Fields ─────────────────────────────────────
    parser_pipeline_version = Column(String(30), default="atomic-v1.0.0", nullable=True)
    extraction_batch_id = Column(UUID(as_uuid=True), ForeignKey("exam_batches.id", ondelete="SET NULL"), nullable=True)
    source_type = Column(String(30), default="manual", nullable=False, index=True)  # lesson_plan, exam, manual
    ai_confidence_score = Column(Numeric(4, 3), nullable=True)
    raw_extracted_json = Column(JSON, nullable=True)  # JSONB in PostgreSQL via migration
    review_status = Column(String(20), default="pending_review", index=True, nullable=False)
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    # Relationships
    lesson_plan = relationship("LessonPlan", back_populates="assessment_items")
    teacher = relationship("Teacher", back_populates="assessment_items")
    learning_objective = relationship("LearningObjective", back_populates="assessment_items")
    student_performances = relationship("StudentPerformance", back_populates="assessment_item")
    exam_batch = relationship("ExamBatch", back_populates="assessment_items", foreign_keys=[extraction_batch_id])


class Student(Base):
    """Student model"""
    __tablename__ = "students"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"))
    student_id = Column(String(50), unique=True, nullable=True)
    first_name = Column(String(100), nullable=True)
    last_name = Column(String(100), nullable=True)
    date_of_birth = Column(DateTime(timezone=True))
    gender = Column(String(10))
    grade_level = Column(Integer)
    classroom = Column(String(20))

    # Encryption / Anonymization fields
    anonymized_id = Column(String(50), nullable=True, unique=True, index=True)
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

    # ── PDPA Zero-Knowledge guards ────────────────────────────────────────
    # The plaintext columns first_name / last_name / student_id must never
    # hold a non-null value. They exist only for legacy schema compatibility
    # and are kept nullable so old migrations can run. Any attempt to write
    # a truthy value is rejected at the ORM layer so regressions fail fast.
    @validates("first_name", "last_name")
    def _reject_plaintext_name(self, _key, value):
        if value:
            raise ValueError(
                f"Student.{_key} must be NULL — PDPA Zero-Knowledge rule. "
                "Use encrypted_name / anonymized_id instead."
            )
        return None

    @validates("student_id")
    def _reject_plaintext_student_id(self, _key, value):
        if value:
            raise ValueError(
                "Student.student_id must be NULL — PDPA Zero-Knowledge rule. "
                "Use encrypted_student_id / anonymized_id instead."
            )
        return None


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


class ScoreAnalysisReport(Base):
    """Persistent score analysis report card (history of score uploads + analytics)."""
    __tablename__ = "score_analysis_reports"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    teacher_id = Column(UUID(as_uuid=True), ForeignKey("teachers.id"), nullable=False, index=True)
    exam_batch_id = Column(UUID(as_uuid=True), ForeignKey("exam_batches.id", ondelete="SET NULL"), nullable=True, index=True)
    classroom_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    academic_context_id = Column(UUID(as_uuid=True), ForeignKey("academic_contexts.id", ondelete="SET NULL"), nullable=True, index=True)
    classroom_name = Column(String(50), nullable=True)
    academic_year = Column(String(10), nullable=True)

    title = Column(String(300), nullable=False)
    source_filename = Column(String(500), nullable=True)
    saved_count = Column(Integer, default=0)

    # Analytics snapshot stored as JSON
    statistics_json = Column(JSON, nullable=True)
    grouping_json = Column(JSON, nullable=True)
    item_analysis_json = Column(JSON, nullable=True)
    records_json = Column(JSON, nullable=True)
    ai_diagnostic_json = Column(JSON, nullable=True)
    term_summary_json = Column(JSON, nullable=True)

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))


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
    academic_context_id = Column(UUID(as_uuid=True), ForeignKey("academic_contexts.id"), index=True)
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


class DocumentAsset(Base):
    """Optimized image extracted from a DOCX/PDF for fine-tuning dataset.

    The original image bytes are resized/compressed by Pillow (see
    ``plugins/kru/image_assets.py``) and written to ``uploads/images/``.
    This table holds only metadata — the file lives on disk so the JSON
    columns (``exam_batches.structured_json``, ``lesson_plans.sections``)
    stay small (they reference the asset by path, not by base64 blob).
    """
    __tablename__ = "document_assets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    source_type = Column(String(20), nullable=True)           # exam | lesson_plan
    asset_type = Column(String(20), default="image", nullable=False)
    file_path = Column(String(500), nullable=False)           # uploads/images/<uuid>.<ext>
    mime_type = Column(String(100), nullable=True)
    file_hash = Column(String(64), nullable=True, index=True) # SHA-256 (dedup)
    file_size = Column(BigInteger, nullable=True)             # bytes after optimize
    original_size = Column(BigInteger, nullable=True)         # bytes before optimize
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    position = Column(Integer, nullable=True)                 # order in document
    context_ref = Column(String(200), nullable=True)          # e.g. "question_3"
    extra_metadata = Column(JSON, nullable=True)              # {compression_ratio, animated, ...}
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index("idx_document_assets_doc", "document_id"),
        Index("idx_document_assets_hash", "file_hash"),
    )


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
    # kru-staff rooms registry (additive, all nullable) — ประเภทห้อง/อาคาร/ชั้น/แท็ก
    room_type = Column(String(30), nullable=True)   # homeroom | lab | special
    building = Column(String(50), nullable=True)
    floor = Column(String(20), nullable=True)
    tags = Column(JSON, nullable=True)              # ["วิทย์", "คอมพิวเตอร์"]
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


class ExamBatch(Base):
    """Exam extraction batch tracking (Schema v1.2)"""
    __tablename__ = "exam_batches"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_filename = Column(String(500), nullable=False)
    document_id = Column(UUID(as_uuid=True), nullable=True)
    lesson_plan_id = Column(UUID(as_uuid=True), nullable=True)
    teacher_id = Column(UUID(as_uuid=True), nullable=True)  # Stores User.id, NOT Teacher.id
    status = Column(String(30), default="pending", nullable=False, index=True)
    pipeline_version = Column(String(30), default="spatial-graph-v1.0.0", nullable=True)
    layout_type = Column(String(30), nullable=True)
    total_items_extracted = Column(Integer, nullable=True)
    raw_llm_response = Column(JSON, nullable=True)
    filtered_telemetry = Column(JSON, nullable=True)
    # Deterministic structured exam JSON (Decision A1) — parts/passages/
    # context tables from the DOCX parser, kept independent of LLM output so
    # future exam-assembly features do not need to re-extract.
    structured_json = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    assessment_items = relationship("AssessmentItem", back_populates="exam_batch", foreign_keys="AssessmentItem.extraction_batch_id")
    llm_usage_logs = relationship("LLMUsageLog", back_populates="exam_batch")


class TaxonomyCache(Base):
    """SHA256-based taxonomy cache for Bloom/OBEC analysis results"""
    __tablename__ = "taxonomy_cache"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    question_body_hash = Column(String(64), nullable=False, unique=True, index=True)
    bloom_level = Column(String(30), nullable=True)
    obec_indicators = Column(JSON, nullable=True)
    source = Column(String(30), default="LLM_ANALYSIS", nullable=False)
    llm_model = Column(String(100), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))


class LLMUsageLog(Base):
    """LLM usage telemetry for billing and monitoring"""
    __tablename__ = "llm_usage_log"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    exam_batch_id = Column(UUID(as_uuid=True), ForeignKey("exam_batches.id", ondelete="SET NULL"), nullable=True, index=True)
    provider = Column(String(50), nullable=False)
    model = Column(String(100), nullable=False)
    task_type = Column(String(50), nullable=False, index=True)
    prompt_tokens = Column(Integer, nullable=True)
    output_tokens = Column(Integer, nullable=True)
    total_tokens = Column(Integer, nullable=True)
    estimated_cost_usd = Column(Numeric(10, 6), nullable=True)
    estimated_cost_thb = Column(Numeric(10, 4), nullable=True)
    latency_ms = Column(Integer, nullable=True)
    success = Column(Boolean, default=True, nullable=False)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)

    # Relationships
    exam_batch = relationship("ExamBatch", back_populates="llm_usage_logs")


class KruAssessmentMap(Base):
    """Operational mapping: teacher ↔ assessment item (per-classroom usage)"""
    __tablename__ = "kru_assessment_maps"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # ── Teacher side ───────────────────────────────────────────────
    teacher_id = Column(UUID(as_uuid=True), ForeignKey("teachers.id", ondelete="CASCADE"), nullable=False, index=True)
    classroom_id = Column(UUID(as_uuid=True), ForeignKey("classrooms.id", ondelete="SET NULL"), nullable=True, index=True)
    academic_context_id = Column(UUID(as_uuid=True), ForeignKey("academic_contexts.id", ondelete="SET NULL"), nullable=True)

    # ── Exam item side (central repository — read-only reference) ──
    exam_item_id = Column(UUID(as_uuid=True), ForeignKey("assessment_items.id", ondelete="CASCADE"), nullable=False, index=True)

    # ── Usage context ───────────────────────────────────────────────
    usage_type = Column(String(30), default="online_exam", nullable=False)
    display_order = Column(Integer, nullable=True)
    custom_points = Column(Numeric(5, 2), nullable=True)
    is_shuffled = Column(Boolean, default=False)

    # ── Lifecycle ───────────────────────────────────────────────────
    assigned_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    expires_at = Column(DateTime(timezone=True), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # ── Relationships ─────────────────────────────────────────────
    teacher = relationship("Teacher")
    classroom = relationship("Classroom")
    exam_item = relationship("AssessmentItem")

    __table_args__ = (
        UniqueConstraint("teacher_id", "exam_item_id", "usage_type", name="uq_kru_map_teacher_item_usage"),
    )


# ═══════════════════════════════════════════════════════════════════════════
# Timetable (M5/M6 — PLAN_V2_MVP_BUILD.md) · feature docs/v2/features/timetable.md
#
# 3-layer non-destructive stack (academic-mission-control.md):
#   Layer 1 (frozen master) = timetable_entries, generated by OR-Tools CP-SAT
#   from timetable_lesson_blocks and published via timetable_publish_logs.
#   substitute_logs = Substitute Workload Ledger (sro 2.01 มิติ 2).
#
# N-teacher activity blocks (engineering checkpoint #1): lesson blocks whose
# grade_group activity (ลูกเสือ/ชุมนุม/โฮมรูม) is supervised by N teachers carry
# `class_teachers` (JSON array of Teacher UUIDs). The solver locks ALL bound
# teachers into the same time slot, but each teacher's workload contribution is
# a constant 1 period/week regardless of how many teachers share the block.
# ═══════════════════════════════════════════════════════════════════════════


class GradeGroup(str, Enum):
    """ช่วงชั้น (grade band) used to lock activity periods school-wide."""
    PRIMARY_LOW = "primary_low"          # ป.ต้น (ป.1–ป.3)
    PRIMARY_HIGH = "primary_high"        # ป.ปลาย (ป.4–ป.6)
    LOWER_SECONDARY = "lower_secondary"  # ม.ต้น (ม.1–ม.3)
    UPPER_SECONDARY = "upper_secondary"  # ม.ปลาย (ม.4–ม.6)


class SubstituteLogStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class TimetableLessonBlock(Base):
    """Master lesson block definition fed into the CP-SAT solver.

    One row = one weekly teaching block (e.g. "คณิตศาสตร์ ม.1/1 3 คาบ/สัปดาห์").
    The solver materializes concrete (day, period) slots into
    ``timetable_entries``. ``fixed_day``/``fixed_period`` optionally pre-lock a
    slot (e.g. foreign-teacher co-teaching windows).
    """
    __tablename__ = "timetable_lesson_blocks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=False)
    teacher_id = Column(UUID(as_uuid=True), ForeignKey("teachers.id"), nullable=False)
    # Co-teaching (MEP/EP — ครูไทยคู่ครูต่างชาติ): single partner teacher.
    secondary_teacher_id = Column(UUID(as_uuid=True), ForeignKey("teachers.id"), nullable=True)
    # N-teacher activity blocks (grade_group: ลูกเสือ/ชุมนุม/โฮมรูม): array of
    # Teacher UUID strings. Solver locks all of them to the same slot; each
    # teacher's workload = 1 period/week constant (checkpoint #1).
    class_teachers = Column(JSON, nullable=True)
    classroom_id = Column(UUID(as_uuid=True), ForeignKey("classrooms.id"), nullable=False)
    subject_area = Column(String(100), nullable=False)
    periods_per_week = Column(Integer, nullable=False)
    is_double_period = Column(Boolean, default=False)
    fixed_day = Column(Integer, nullable=True)      # 1–7, optional pre-lock (legacy single slot)
    fixed_period = Column(Integer, nullable=True)   # 1–12
    # Multi-slot pins (SRO_Timetable Fixed_Slots: "6,7" / "5,6,7") —
    # [{"day": 5, "period": 6}, {"day": 5, "period": 7}]. Takes precedence over
    # fixed_day/fixed_period when present; legacy columns stay readable.
    fixed_slots = Column(JSON, nullable=True)
    # Shared-activity key: blocks expanded from one activity row (e.g. ลูกเสือ
    # over ป.1–ป.3) carry the same key → solver places them on identical slots
    # and counts shared supervisors once (POC class-list semantics).
    activity_group = Column(String(50), nullable=True)
    # Lab periods/week within periods_per_week — sessions that must land in
    # room_id (คาบแล็บ column of the real Course_Mapping file).
    lab_periods = Column(Integer, nullable=True)
    is_homeroom = Column(Boolean, default=False)
    grade_group = Column(String(20), nullable=True)  # GradeGroup value (activity lock band)
    # ── Facility & pedagogy flags (SRO_Timetable/logic.md constraints) ─────
    room_id = Column(UUID(as_uuid=True), ForeignKey("rooms.id"), nullable=True)  # ห้อง/ห้องพิเศษ (lab, computer_room…)
    is_outdoor_pe = Column(Boolean, default=False)     # พละกลางแจ้ง — ห้ามคาบ 4–6 (แดดร้อน 11:00–13:30)
    is_heavy_subject = Column(Boolean, default=False)  # วิชาหนัก (คณิต/ฟิสิกส์/อังกฤษ) — ชอบช่วงเช้า, ≤3 วิชาหนัก/วัน
    # Owning timetable (multiple schedules per term). NULL = legacy term scope.
    schedule_id = Column(UUID(as_uuid=True), ForeignKey("timetable_schedules.id"), nullable=True)

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index("ix_timetable_blocks_school", "school_id", "is_active"),
        Index("ix_lesson_blocks_schedule", "schedule_id"),
    )


class TimetableEntry(Base):
    """Materialized timetable slot (Layer 1 frozen master — never edited by
    rolling horizon; daily instances are materialized in
    ``daily_schedule_instances`` instead)."""
    __tablename__ = "timetable_entries"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=False)
    academic_year = Column(String(10), nullable=False)
    semester = Column(String(10), nullable=False)
    day_of_week = Column(Integer, nullable=False)     # 1–5 (จ–ศ)
    period_number = Column(Integer, nullable=False)   # 1–8
    lesson_block_id = Column(UUID(as_uuid=True), ForeignKey("timetable_lesson_blocks.id"), nullable=False)
    # Owning timetable (multiple schedules per term). NULL = legacy term scope.
    schedule_id = Column(UUID(as_uuid=True), ForeignKey("timetable_schedules.id"), nullable=True)

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        # No double-booking per classroom — scoped per schedule so multiple
        # timetables per term can coexist.
        UniqueConstraint(
            "classroom_id", "day_of_week", "period_number",
            "academic_year", "semester", "schedule_id",
            name="uq_timetable_entry_classroom_slot",
        ),
        # One row per block per slot (idempotent re-publish). Teacher/
        # co-teacher double-booking is enforced by the solver — a joint
        # band activity legitimately places the same supervisor on many
        # classrooms at the same slot, so a teacher-slot unique would be
        # wrong here.
        UniqueConstraint(
            "lesson_block_id", "day_of_week", "period_number",
            "academic_year", "semester", "schedule_id",
            name="uq_timetable_entry_block_slot",
        ),
        Index("ix_timetable_entries_school_term", "school_id", "academic_year", "semester"),
        Index("ix_timetable_entries_schedule", "schedule_id"),
    )

    # Denormalized for solver output readability + unique-constraint columns.
    classroom_id = Column(UUID(as_uuid=True), ForeignKey("classrooms.id"), nullable=False)
    teacher_id = Column(UUID(as_uuid=True), ForeignKey("teachers.id"), nullable=False)
    secondary_teacher_id = Column(UUID(as_uuid=True), ForeignKey("teachers.id"), nullable=True)

    # Relationships
    lesson_block = relationship("TimetableLessonBlock")


class TimetablePublishLog(Base):
    """Audit trail of every solver publish (who/when/how many + constraints
    snapshot so later disputes can be resolved against the exact input set)."""
    __tablename__ = "timetable_publish_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=False)
    academic_year = Column(String(10), nullable=False)
    semester = Column(String(10), nullable=False)
    published_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    entries_count = Column(Integer, nullable=False)
    constraints_snapshot = Column(JSON, nullable=True)
    result = Column(String(20), nullable=True)  # OPTIMAL | FEASIBLE | INFEASIBLE
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class SubstituteLog(Base):
    """Substitute Workload Ledger (sro 2.01 มิติ 2) — cumulative substitute
    hours per teacher, the fairness evidence for งานสอนแทน."""
    __tablename__ = "substitute_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=False)
    original_teacher_id = Column(UUID(as_uuid=True), ForeignKey("teachers.id"), nullable=False)
    substitute_teacher_id = Column(UUID(as_uuid=True), ForeignKey("teachers.id"), nullable=False)
    timetable_entry_id = Column(UUID(as_uuid=True), ForeignKey("timetable_entries.id"), nullable=False)
    date = Column(DateTime(timezone=True), nullable=False)
    period = Column(Integer, nullable=False)
    reason = Column(Text, nullable=True)
    status = Column(String(20), default=SubstituteLogStatus.PENDING.value, nullable=False)
    approved_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index("ix_substitute_logs_school_date", "school_id", "date"),
    )


class Room(Base):
    """School rooms / facilities (capacity-aware) for timetable lesson blocks.

    ``facility_type`` is a free-form tag (e.g. "lab", "computer_room", "gym")
    matching the SRO_Timetable ``requires_facility`` concept. The solver treats
    rooms as a unique resource per (day, period) — one room hosts at most one
    lesson block per slot.
    """
    __tablename__ = "rooms"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=False)
    name = Column(String(100), nullable=False)
    capacity = Column(Integer, default=40, nullable=False)
    facility_type = Column(String(50), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index("ix_rooms_school", "school_id", "is_active"),
    )


class TimetableVariantDayStatus(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"


class TimetableVariantEntryMode(str, Enum):
    PINNED = "pinned"    # ตรึงคาบ — block ล็อกอยู่ที่ period เดิม/ที่กำหนด
    SOLVED = "solved"    # ผลลัพธ์จาก day-solver
    CUT = "cut"          # ตัดออกจากวันนี้ (period เป็น NULL)


class TimetableVariantDay(Base):
    """Per-date override of the master timetable (master stays untouched).

    One row = one calendar date that deviates from the weekly master, e.g.
    วันกีฬาสี / ครูไปอบรม / คาบกิจกรรมพิเศษ. Blocks of that weekday are
    either PINNED (keep slot), CUT (removed) or re-SOLVED by the day solver.
    """
    __tablename__ = "timetable_variant_days"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=False)
    academic_year = Column(String(10), nullable=False)
    semester = Column(String(10), nullable=False)
    variant_date = Column(DateTime(timezone=True), nullable=False)  # วันที่ใช้ variant นี้ (00:00 UTC)
    day_of_week = Column(Integer, nullable=False)                    # 1–5 (จ–ศ) — derived จาก variant_date
    label = Column(String(255), nullable=True)                       # เช่น "วันกีฬาสี", "ครูไปอบรม"
    reason = Column(Text, nullable=True)
    status = Column(String(20), default=TimetableVariantDayStatus.DRAFT.value, nullable=False)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("school_id", "variant_date", name="uq_variant_day_school_date"),
        Index("ix_variant_days_school", "school_id", "variant_date"),
    )


class TimetableVariantEntry(Base):
    """One block's placement (or removal) inside a variant day.

    * PINNED / SOLVED → ``period`` 1–8 (PINNED = user-locked, SOLVED = solver output)
    * CUT → ``period`` NULL (block is dropped from that day; the master is unchanged)
    """
    __tablename__ = "timetable_variant_entries"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    variant_day_id = Column(UUID(as_uuid=True), ForeignKey("timetable_variant_days.id", ondelete="CASCADE"), nullable=False)
    block_id = Column(UUID(as_uuid=True), ForeignKey("timetable_lesson_blocks.id"), nullable=False)
    period = Column(Integer, nullable=True)          # 1–8; NULL เมื่อ mode == cut
    mode = Column(String(20), default=TimetableVariantEntryMode.SOLVED.value, nullable=False)

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("variant_day_id", "block_id", name="uq_variant_day_block"),
        Index("ix_variant_entries_day", "variant_day_id"),
    )


class TimetableShareLink(Base):
    """Public share link for a term timetable (SRO_Timetable time_table.md §6.2/6.3).

    One link per (school, academic_year, semester) — a random unguessable token
    so the public viewer can be opened without login. The public schedule
    exposes ONLY classroom / subject / teacher / period (no student names —
    PDPA). Toggle ``is_active`` to revoke the link.
    """
    __tablename__ = "timetable_share_links"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=False)
    token = Column(String(43), nullable=False, unique=True)  # secrets.token_urlsafe(32)
    academic_year = Column(String(10), nullable=False)
    semester = Column(String(10), nullable=False)
    label = Column(String(255), nullable=True)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("school_id", "academic_year", "semester", name="uq_share_link_school_term"),
        Index("ix_share_links_school", "school_id", "is_active"),
    )


class TimetableConstraintMode(str, Enum):
    """Optional solver constraint strength — OFF = no constraint, SOFT =
    objective penalty, HARD = hard CP-SAT constraint (may make the solve
    infeasible)."""
    OFF = "off"
    SOFT = "soft"
    HARD = "hard"


class TimetableSchedule(Base):
    """One named timetable for a (school, year, semester) — multiple per term.

    Carries the schedule SHAPE (days/periods/lunch/assembly/PE-hot) and the
    OPTIONAL solver constraints so each timetable can run with a different
    rule set (SRO_Timetable ScheduleTemplate). Blocks/entries stay scoped to
    (school, year, semester) — a schedule selects a slice; ``schedule_id`` on
    blocks/entries links them to a specific timetable.
    """
    __tablename__ = "timetable_schedules"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    academic_year = Column(String(10), nullable=False)
    semester = Column(String(10), nullable=False)

    # ── schedule shape ──────────────────────────────────────────────────
    days_per_week = Column(Integer, nullable=False, default=5)
    periods_per_day = Column(Integer, nullable=False, default=8)  # 1–12
    lunch_periods = Column(JSON, nullable=True)       # e.g. [5]
    assembly_slots = Column(JSON, nullable=True)      # e.g. [{"day":1,"period":1}]
    pe_hot_periods = Column(JSON, nullable=True)      # e.g. [4,5,6]

    # ── optional solver constraints (off | soft | hard) ─────────────────
    max_consecutive_mode = Column(String(10), nullable=False, default=TimetableConstraintMode.SOFT.value)
    max_consecutive_limit = Column(Integer, nullable=False, default=4)
    heavy_morning_mode = Column(String(10), nullable=False, default=TimetableConstraintMode.SOFT.value)

    # ── POC parity: solver modes & rule packs (SRO_Timetable logic.md) ───
    # fast | balanced | deep — deep enables gap clustering + heavier objective.
    optimization_mode = Column(String(20), nullable=False, default="balanced")
    workload_balance_mode = Column(String(10), nullable=False, default=TimetableConstraintMode.SOFT.value)
    subject_day_spacing_mode = Column(String(10), nullable=False, default=TimetableConstraintMode.SOFT.value)
    gap_clustering_mode = Column(String(10), nullable=False, default=TimetableConstraintMode.OFF.value)
    am_pm_free_mode = Column(String(10), nullable=False, default=TimetableConstraintMode.OFF.value)
    # Subject day/time rules —
    # [{"subject_area": "...", "allowed_days": [1..7], "forbidden_days": [...],
    #   "preferred_time": "morning|afternoon|none", "grade_levels": [..],
    #   "mode": "soft|hard"}]
    subject_time_rules = Column(JSON, nullable=True)
    # Per-teacher constraints (POC Teacher_Constraints sheet) —
    # {teacher_id: {"unavailable_slots": [{"day":d,"period":p}],
    #   "admin_role": "discipline|finance|admin", "min_periods_per_week": n,
    #   "max_periods_per_week": n, "max_periods_per_day": n,
    #   "no_first_period": bool, "no_last_period": bool,
    #   "spread_free_periods": bool, "max_consecutive_teaching": n}}
    teacher_constraints = Column(JSON, nullable=True)

    # ── provenance ──────────────────────────────────────────────────────
    source = Column(String(20), nullable=False, default="manual")  # manual|clone|excel
    source_schedule_id = Column(UUID(as_uuid=True), ForeignKey("timetable_schedules.id"), nullable=True)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    periods = relationship("TimetableSchedulePeriod", back_populates="schedule",
                           cascade="all, delete-orphan", order_by="TimetableSchedulePeriod.period_num")
    schedule_classrooms = relationship("TimetableScheduleClassroom", back_populates="schedule",
                                       cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_timetable_schedules_term", "school_id", "academic_year", "semester"),
    )


class TimetableSchedulePeriod(Base):
    """Per-schedule period definition — maps period_num → time + type."""
    __tablename__ = "timetable_schedule_periods"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    schedule_id = Column(UUID(as_uuid=True), ForeignKey("timetable_schedules.id", ondelete="CASCADE"), nullable=False)
    period_num = Column(Integer, nullable=False)
    start_time = Column(String(5), nullable=True)   # "08:30"
    end_time = Column(String(5), nullable=True)     # "09:20"
    period_type = Column(String(20), nullable=False, default="class")  # class|break|lunch|assembly
    label = Column(String(100), nullable=True)

    schedule = relationship("TimetableSchedule", back_populates="periods")

    __table_args__ = (
        UniqueConstraint("schedule_id", "period_num", name="uq_schedule_period_num"),
        Index("ix_schedule_periods_schedule", "schedule_id"),
    )


class TimetableScheduleClassroom(Base):
    """Classroom snapshot for one schedule — reuse central classrooms OR add
    term-specific extras (``is_extra=True``) without touching central data."""
    __tablename__ = "timetable_schedule_classrooms"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    schedule_id = Column(UUID(as_uuid=True), ForeignKey("timetable_schedules.id", ondelete="CASCADE"), nullable=False)
    classroom_id = Column(UUID(as_uuid=True), ForeignKey("classrooms.id"), nullable=True)
    name = Column(String(100), nullable=False)
    grade_level = Column(Integer, nullable=True)
    is_extra = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    schedule = relationship("TimetableSchedule", back_populates="schedule_classrooms")
    classroom = relationship("Classroom")

    __table_args__ = (
        UniqueConstraint("schedule_id", "classroom_id", name="uq_schedule_classroom"),
        Index("ix_schedule_classrooms_schedule", "schedule_id"),
    )


# ═══════════════════════════════════════════════════════════════════════════
# Academic Mission Control (M10 core — PLAN_V2_MVP_BUILD.md)
# feature docs/v2/features/academic-mission-control.md §7
#
# 3-layer non-destructive stack:
#   Layer 1 = timetable_entries (frozen master — never edited here)
#   Layer 2 = academic_calendar_events (overlay) → suppresses slots into
#             daily_schedule_instances + lost_teaching_periods (deficit ledger)
#   Layer 3 = teacher_action_tasks (from GovDoc/SmartDoc or manual)
# Idempotency (engineering checkpoint #2): the rolling-horizon generator only
# updates instances whose operational_status == 'SCHEDULED' and never
# overwrites manual overrides (SUBSTITUTED/CANCELLED/attendance_checked).
# ═══════════════════════════════════════════════════════════════════════════


class CalendarEventType(str, Enum):
    HOLIDAY = "HOLIDAY"
    CEREMONY = "CEREMONY"
    EXAM_PERIOD = "EXAM_PERIOD"
    ACTIVITY = "ACTIVITY"


class DailyScheduleStatus(str, Enum):
    SCHEDULED = "SCHEDULED"
    SUPPRESSED_BY_EVENT = "SUPPRESSED_BY_EVENT"
    SUBSTITUTED = "SUBSTITUTED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class PacingStatus(str, Enum):
    ON_TRACK = "ON_TRACK"
    BEHIND = "BEHIND"
    AT_RISK_HOURS = "AT_RISK_HOURS"


class TaskCategory(str, Enum):
    PP5_SUBMISSION = "PP5_SUBMISSION"
    EXAM_PREP = "EXAM_PREP"
    PROJECT_REPORT = "PROJECT_REPORT"
    DUTY = "DUTY"


class AcademicCalendarEvent(Base):
    """Layer 2 — school-wide events (holidays/ceremonies/exams/activities)
    that overlay the master timetable without mutating it."""
    __tablename__ = "academic_calendar_events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=False)
    academic_year = Column(String(10), nullable=False)
    term = Column(String(10), nullable=False)
    title = Column(String(255), nullable=False)
    event_type = Column(String(20), nullable=False)  # CalendarEventType value
    start_date = Column(DateTime(timezone=True), nullable=False)
    end_date = Column(DateTime(timezone=True), nullable=False)
    start_period_num = Column(Integer, nullable=True)   # NULL = whole day
    end_period_num = Column(Integer, nullable=True)
    affects_teaching = Column(Boolean, default=True, nullable=False)
    affected_grade_levels = Column(JSON, nullable=True)
    event_metadata = Column(JSON, nullable=True)  # smartdoc_id dedupe anchor

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index("ix_calendar_events_school_dates", "school_id", "start_date", "end_date"),
    )


class DailyScheduleInstance(Base):
    """Materialized daily timetable (rolling horizon 7–14 days).

    UNIQUE(date, slot_index, class_id) — one row per class per slot per day.
    Idempotency rule (checkpoint #2): the nightly generator only touches rows
    with operational_status == 'SCHEDULED'; manual overrides
    (SUBSTITUTED/CANCELLED/attendance_checked) are never overwritten.
    """
    __tablename__ = "daily_schedule_instances"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=False)
    calendar_date = Column(DateTime(timezone=True), nullable=False)
    slot_index = Column(Integer, nullable=False)          # period 1–8
    class_id = Column(UUID(as_uuid=True), ForeignKey("classrooms.id"), nullable=False)
    subject_id = Column(String(100), nullable=True)       # subject_area string
    assigned_teacher_id = Column(UUID(as_uuid=True), ForeignKey("teachers.id"), nullable=False)
    actual_teacher_id = Column(UUID(as_uuid=True), ForeignKey("teachers.id"), nullable=True)  # substitute
    room_id = Column(String(100), nullable=True)
    operational_status = Column(String(30), default=DailyScheduleStatus.SCHEDULED.value, nullable=False)
    event_disruption_id = Column(UUID(as_uuid=True), ForeignKey("academic_calendar_events.id"), nullable=True)
    attendance_checked = Column(Boolean, default=False, nullable=False)

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("calendar_date", "slot_index", "class_id", name="uq_daily_schedule_slot"),
        Index("ix_daily_schedule_date_class", "calendar_date", "class_id"),
        Index("ix_daily_schedule_date_teacher", "calendar_date", "assigned_teacher_id"),
    )


class CoursePacingTracker(Base):
    """Per (class, subject, year, term) pacing + 80% hours burn-down telemetry."""
    __tablename__ = "course_pacing_trackers"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=False)
    academic_year = Column(String(10), nullable=False)
    term = Column(String(10), nullable=False)
    class_id = Column(UUID(as_uuid=True), ForeignKey("classrooms.id"), nullable=False)
    subject_id = Column(String(100), nullable=False)
    mandated_total_periods = Column(Integer, nullable=False, default=40)
    min_attendance_threshold_pct = Column(Integer, nullable=False, default=80)
    total_scheduled_periods = Column(Integer, nullable=False, default=0)
    total_lost_periods = Column(Integer, nullable=False, default=0)
    total_actual_taught_periods = Column(Integer, nullable=False, default=0)
    total_made_up_periods = Column(Integer, nullable=False, default=0)
    expected_curriculum_milestone = Column(String(255), nullable=True)
    actual_verified_milestone = Column(String(255), nullable=True)
    pacing_status = Column(String(20), default=PacingStatus.ON_TRACK.value, nullable=False)

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        UniqueConstraint("class_id", "subject_id", "academic_year", "term", name="uq_pacing_class_subject_term"),
    )

    @property
    def projected_effective_periods(self) -> int:
        """Actual Taught + Remaining Scheduled − Suppressed + Make-up (spec §6)."""
        return self.total_actual_taught_periods + self.total_made_up_periods


class LostTeachingPeriod(Base):
    """Deficit ledger — every suppressed/cancelled slot with make-up tracking."""
    __tablename__ = "lost_teaching_periods"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tracker_id = Column(UUID(as_uuid=True), ForeignKey("course_pacing_trackers.id", ondelete="CASCADE"), nullable=False)
    disrupted_date = Column(DateTime(timezone=True), nullable=False)
    slot_index = Column(Integer, nullable=False)
    reason = Column(String(255), nullable=True)
    event_id = Column(UUID(as_uuid=True), ForeignKey("academic_calendar_events.id"), nullable=True)
    is_made_up = Column(Boolean, default=False, nullable=False)
    make_up_date = Column(DateTime(timezone=True), nullable=True)
    make_up_slot_index = Column(Integer, nullable=True)

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index("ix_lost_periods_tracker", "tracker_id"),
    )


class TeacherActionTask(Base):
    """Layer 3 — checklist tasks with deadlines (from GovDoc/SmartDoc or manual)."""
    __tablename__ = "teacher_action_tasks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey("schools.id"), nullable=False)
    teacher_id = Column(UUID(as_uuid=True), ForeignKey("teachers.id"), nullable=False)
    title = Column(String(500), nullable=False)
    task_category = Column(String(30), nullable=False)  # TaskCategory value
    due_datetime = Column(DateTime(timezone=True), nullable=False)
    source_smartdoc_id = Column(UUID(as_uuid=True), nullable=True)  # school_documents.id (Phase 4)
    source_document_title = Column(String(500), nullable=True)
    is_completed = Column(Boolean, default=False, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    reminder_days_before = Column(Integer, default=3, nullable=False)

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index("ix_action_tasks_teacher_due", "teacher_id", "due_datetime"),
    )
