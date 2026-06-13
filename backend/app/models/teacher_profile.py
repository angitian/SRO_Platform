"""
Teacher Profile Model for SRO App V2
Stores teacher personal information including school_id for Zero-Knowledge hashing
"""

from sqlalchemy import Column, String, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from .base import BaseModel


class TeacherProfile(BaseModel):
    """Teacher profile model with school context for identity decoupling"""

    __tablename__ = "teacher_profiles"

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
        comment="Reference to users.id (One-to-One)"
    )

    full_name = Column(
        String(100),
        nullable=False,
        comment="Teacher's full name (real name)"
    )

    teacher_code = Column(
        String(50),
        nullable=True,
        index=True,
        comment="Teacher / civil servant code"
    )

    school_name = Column(
        String(200),
        nullable=False,
        comment="School name in Thai"
    )

    school_id = Column(
        String(10),
        nullable=False,
        index=True,
        comment="10-digit SMIS school ID (รหัสสถานศึกษา สพฐ.)"
    )

    department = Column(
        String(100),
        nullable=True,
        comment="Subject department / กลุ่มสาระการเรียนรู้"
    )

    academic_rank = Column(
        String(100),
        nullable=True,
        comment="Academic rank / วิทยฐานะครู"
    )

    # Relationship back to User
    user = relationship(
        "User",
        back_populates="teacher_profile",
        uselist=False
    )

    # Indexes for performance
    __table_args__ = (
        Index('idx_teacher_profile_school_id', 'school_id'),
        Index('idx_teacher_profile_user_id', 'user_id'),
    )

    def __repr__(self):
        return f"<TeacherProfile(id={self.id}, user_id={self.user_id}, school={self.school_name})>"
