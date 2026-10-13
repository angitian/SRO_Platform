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
