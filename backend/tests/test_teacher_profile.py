import pytest
from app.schemas.teacher_profile import TeacherProfileRead
from plugins.kru.models import Teacher, School
import uuid
from datetime import datetime, timezone

def test_teacher_profile_read_completion_schema():
    profile = TeacherProfileRead(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        full_name="สมชาย ใจดี",
        teacher_code="T-12345",
        school_name="โรงเรียนบ้านหนองขอน",
        school_id="1012345678",
        department="วิทยาศาสตร์",
        academic_rank="ครูชำนาญการ",
        is_profile_completed=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    assert profile.is_profile_completed is True
    assert profile.school_id == "1012345678"

def test_teacher_profile_incomplete_schema():
    profile = TeacherProfileRead(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        full_name="สมชาย ใจดี",
        teacher_code="",
        school_name="",
        school_id="",
        department=None,
        academic_rank=None,
        is_profile_completed=False,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    assert profile.is_profile_completed is False
    assert profile.school_name == ""
    assert profile.school_id == ""
