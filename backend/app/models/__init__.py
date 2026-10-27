"""
Database Models Package for SRO App V2
"""

from .base import Base
from .user import User
from .project import Project
from .document import Document
from .text_chunk import TextChunk
from .sro import SRO
from .entity import Entity
from .knowledge_graph import KnowledgeGraph
from .extraction_run import ExtractionRun
from .user_plugin_setting import UserPluginSetting
from .notification import Notification
from plugins.kru.models import Teacher
from plugins.govdoc.models import SchoolDocument  # noqa: F401 — registers govdoc table
from plugins.kru.staff.models import (  # noqa: F401 — registers staff assignment tables
    TeacherHomeroomAssignment,
    TeacherSubjectAssignment,
    TeacherTermAssignment,
    TermSnapshot,
)
from plugins.kru.subjects.models import (  # noqa: F401 — registers subject catalog tables
    SchoolSubject,
    SchoolSubjectTeacher,
)
from .feature_permission import (  # noqa: F401 — registers feature permission tables
    FeaturePermission,
    SchoolFeatureOverride,
)

__all__ = [
    "Base",
    "User",
    "Project",
    "Document",
    "TextChunk",
    "SRO",
    "Entity",
    "KnowledgeGraph",
    "ExtractionRun",
    "UserPluginSetting",
    "Notification",
    "Teacher",
]
