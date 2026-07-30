# -*- coding: utf-8 -*-
"""Data models, enums, and dataclasses for KRU report generation."""

from typing import Dict, List, Optional, Any
from datetime import datetime
from dataclasses import dataclass
from enum import Enum


class ReportType(Enum):
    """Types of reports that can be generated"""
    TEACHER_DASHBOARD = "teacher_dashboard"
    STUDENT_PROGRESS = "student_progress"
    CLASS_PERFORMANCE = "class_performance"
    CURRICULUM_ALIGNMENT = "curriculum_alignment"
    LEARNING_ANALYTICS = "learning_analytics"
    PERFORMANCE_SUMMARY = "performance_summary"
    IMPROVEMENT_RECOMMENDATIONS = "improvement_recommendations"
    PREDICTIVE_INSIGHTS = "predictive_insights"


class ReportFormat(Enum):
    """Report output formats"""
    JSON = "json"
    HTML = "html"
    PDF = "pdf"
    CSV = "csv"
    EXCEL = "excel"


class ReportPeriod(Enum):
    """Report time periods"""
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    SEMESTER = "semester"
    YEARLY = "yearly"
    CUSTOM = "custom"


@dataclass
class ReportSection:
    """Individual report section"""
    section_id: str
    title: str
    content: Dict[str, Any]
    visualizations: List[Dict[str, Any]]
    metadata: Dict[str, Any]


@dataclass
class GeneratedReport:
    """Generated report data"""
    report_id: str
    report_type: ReportType
    title: str
    description: str
    generated_for: str  # user_id or class_id
    generated_at: datetime
    period: ReportPeriod
    format: ReportFormat
    sections: List[ReportSection]
    summary: Dict[str, Any]
    recommendations: List[str]
    metadata: Dict[str, Any]


@dataclass
class ReportGenerationResult:
    """Result of report generation"""
    success: bool
    report: Optional[GeneratedReport]
    error_message: Optional[str]
    processing_time: float
    generated_at: datetime
