"""
User Model for SRO App V2
"""

from sqlalchemy import Column, String, Boolean, DateTime, Index, Integer, CheckConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from .base import BaseModel


class User(BaseModel):
    """User model with authentication fields"""
    
    __tablename__ = "users"
    
    # Authentication fields
    email = Column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
        comment="User's unique email address"
    )
    
    username = Column(
        String(50),
        unique=True,
        index=True,
        nullable=False,
        comment="User's unique username"
    )
    
    password_hash = Column(
        String(255),
        nullable=False,
        comment="Hashed password using bcrypt"
    )
    
    # Profile fields
    full_name = Column(
        String(100),
        nullable=False,
        comment="User's full name"
    )
    
    # Onboarding fields
    onboarding_completed = Column(
        Boolean,
        default=False,
        nullable=False,
        index=True,
        comment="Whether user has completed onboarding"
    )
    
    persona = Column(
        String(50),
        nullable=True,
        comment="User's persona (teacher, researcher, both, etc.)"
    )
    
    # Status flags
    is_active = Column(
        Boolean,
        default=True,
        nullable=False,
        comment="Whether the user account is active"
    )
    
    is_superuser = Column(
        Boolean,
        default=False,
        nullable=False,
        comment="Whether the user has superuser privileges"
    )

    role = Column(
        String(20),
        nullable=False,
        default='teacher',
        server_default='teacher',
        comment="User role: admin, school_admin, teacher, viewer, mep_head, academic_head, director"
    )

    # Email verification fields
    email_verified = Column(
        Boolean,
        default=False,
        nullable=False,
        server_default='0',
        index=True,
        comment="Whether the user has verified their email address"
    )

    email_verification_token = Column(
        String(255),
        nullable=True,
        index=True,
        comment="Single-use token for email verification"
    )

    email_verification_sent_at = Column(
        DateTime(timezone=True),
        nullable=True,
        comment="When the verification email was sent (for expiry)"
    )

    # Password reset fields
    password_reset_token = Column(
        String(255),
        nullable=True,
        index=True,
        comment="Single-use token for password reset"
    )

    password_reset_sent_at = Column(
        DateTime(timezone=True),
        nullable=True,
        comment="When the password reset email was sent (for expiry)"
    )

    # Account lockout fields (Phase 2.4)
    failed_login_attempts = Column(
        Integer,
        nullable=False,
        default=0,
        server_default='0',
        comment="Consecutive failed login attempts (reset on success)"
    )

    locked_until = Column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
        comment="If set, account is locked until this timestamp"
    )

    # Timestamps
    last_login = Column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp of last login"
    )
    
    # Relationships
    # projects = relationship(
    #     "Project",
    #     back_populates="owner",
    #     cascade="all, delete-orphan"
    # )
    
    plugin_settings = relationship(
        "UserPluginSetting",
        back_populates="user",
        cascade="all, delete-orphan"
    )

    teacher = relationship(
        "Teacher",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan"
    )
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_user_email_active', 'email', 'is_active'),
        Index('idx_user_username_active', 'username', 'is_active'),
        Index('idx_user_created_at', 'created_at'),
        Index('idx_user_onboarding_completed', 'onboarding_completed'),
        # RBAC v2 (M1): 7 roles — matches Alembic migration ck_users_role
        # (String + DB CHECK constraint, not a Python Enum — backward compat
        # with existing rows/auth code).
        CheckConstraint(
            "role IN ('admin','school_admin','teacher','viewer',"
            "'mep_head','academic_head','director')",
            name="ck_users_role",
        ),
    )
    
    def __repr__(self):
        """String representation of the user"""
        return f"<User(id={self.id}, username={self.username}, email={self.email})>"
    
    def update_last_login(self):
        """Update last login timestamp"""
        self.last_login = func.now()
    
    def complete_onboarding(self, persona: str = None):
        """Mark onboarding as completed"""
        self.onboarding_completed = True
        if persona:
            self.persona = persona
    
    @property
    def is_authenticated(self):
        """Check if user is authenticated"""
        return self.is_active
    
    def to_dict(self, include_sensitive=False):
        """Convert user to dictionary with option to exclude sensitive data"""
        data = super().to_dict()
        if not include_sensitive:
            data.pop('password_hash', None)
        return data
