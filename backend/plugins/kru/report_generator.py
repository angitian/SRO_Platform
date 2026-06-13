"""
KRU Report Generator for SRO App V2
Report generation system for educational analytics and insights

Reference: KRU_Architecture_Summary.md - Database Schema, API Endpoints, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass
from enum import Enum
from collections import defaultdict

logger = logging.getLogger(__name__)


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


class KRUReportGenerator:
    """Report generation system for KRU educational analytics"""
    
    def __init__(self):
        # Report templates
        self.report_templates = self._initialize_report_templates()
        
        # Visualization configurations
        self.chart_configs = {
            "performance_trend": {
                "type": "line_chart",
                "x_axis": "time",
                "y_axis": "score",
                "title": "Performance Trend"
            },
            "score_distribution": {
                "type": "bar_chart",
                "x_axis": "performance_level",
                "y_axis": "count",
                "title": "Score Distribution"
            },
            "competency_progress": {
                "type": "radar_chart",
                "axes": ["competency_areas"],
                "title": "Competency Progress"
            },
            "risk_analysis": {
                "type": "pie_chart",
                "segments": ["risk_levels"],
                "title": "Risk Level Distribution"
            }
        }
        
        # Report formatting rules
        self.formatting_rules = {
            "score_precision": 1,
            "percentage_precision": 1,
            "date_format": "%Y-%m-%d",
            "currency_symbol": "฿"
        }
        
        logger.info("KRUReportGenerator initialized")
    
    def _initialize_report_templates(self) -> Dict[str, Dict[str, Any]]:
        """Initialize report templates"""
        return {
            "teacher_dashboard": {
                "sections": [
                    "class_overview",
                    "performance_summary",
                    "student_engagement",
                    "learning_gaps",
                    "recommendations"
                ],
                "visualizations": [
                    "performance_trend",
                    "score_distribution",
                    "engagement_metrics"
                ]
            },
            "student_progress": {
                "sections": [
                    "personal_overview",
                    "learning_progress",
                    "competency_development",
                    "strengths_weaknesses",
                    "next_steps"
                ],
                "visualizations": [
                    "performance_trend",
                    "competency_progress",
                    "achievement_timeline"
                ]
            },
            "class_performance": {
                "sections": [
                    "class_summary",
                    "performance_analysis",
                    "distribution_analysis",
                    "trend_analysis",
                    "comparative_analysis"
                ],
                "visualizations": [
                    "score_distribution",
                    "performance_trend",
                    "comparative_charts"
                ]
            },
            "curriculum_alignment": {
                "sections": [
                    "alignment_overview",
                    "coverage_analysis",
                    "gap_identification",
                    "standard_mapping",
                    "improvement_areas"
                ],
                "visualizations": [
                    "alignment_matrix",
                    "coverage_heatmap",
                    "gap_analysis"
                ]
            }
        }
    
    async def generate_teacher_dashboard(
        self,
        teacher_id: str,
        class_data: List[Dict[str, Any]],
        report_config: Optional[Dict[str, Any]] = None
    ) -> ReportGenerationResult:
        """Generate teacher dashboard report"""
        try:
            start_time = datetime.now(timezone.utc)
            
            # Generate report sections
            sections = []
            
            # Class overview section
            overview_section = await self._generate_class_overview_section(class_data)
            sections.append(overview_section)
            
            # Performance summary section
            performance_section = await self._generate_performance_summary_section(class_data)
            sections.append(performance_section)
            
            # Student engagement section
            engagement_section = await self._generate_student_engagement_section(class_data)
            sections.append(engagement_section)
            
            # Learning gaps section
            gaps_section = await self._generate_learning_gaps_section(class_data)
            sections.append(gaps_section)
            
            # Recommendations section
            recommendations_section = await self._generate_recommendations_section(class_data, "teacher")
            sections.append(recommendations_section)
            
            # Generate summary
            summary = await self._generate_teacher_dashboard_summary(class_data)
            
            # Generate recommendations
            recommendations = await self._generate_teacher_recommendations(class_data)
            
            # Create report
            report = GeneratedReport(
                report_id=f"teacher_dashboard_{teacher_id}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}",
                report_type=ReportType.TEACHER_DASHBOARD,
                title="Teacher Dashboard Report",
                description="Comprehensive overview of class performance and student engagement",
                generated_for=teacher_id,
                generated_at=datetime.now(timezone.utc),
                period=ReportPeriod.WEEKLY,
                format=ReportFormat.JSON,
                sections=sections,
                summary=summary,
                recommendations=recommendations,
                metadata={
                    "class_count": len(set(d.get("class_id") for d in class_data)),
                    "student_count": len(set(d.get("student_id") for d in class_data)),
                    "data_points": len(class_data)
                }
            )
            
            processing_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            
            return ReportGenerationResult(
                success=True,
                report=report,
                error_message=None,
                processing_time=processing_time,
                generated_at=datetime.now(timezone.utc)
            )
        
        except Exception as e:
            logger.error(f"Failed to generate teacher dashboard: {e}")
            return ReportGenerationResult(
                success=False,
                report=None,
                error_message=str(e),
                processing_time=0.0,
                generated_at=datetime.now(timezone.utc)
            )
    
    async def generate_student_progress_report(
        self,
        student_id: str,
        student_data: List[Dict[str, Any]],
        report_config: Optional[Dict[str, Any]] = None
    ) -> ReportGenerationResult:
        """Generate student progress report"""
        try:
            start_time = datetime.now(timezone.utc)
            
            # Generate report sections
            sections = []
            
            # Personal overview section
            overview_section = await self._generate_student_overview_section(student_id, student_data)
            sections.append(overview_section)
            
            # Learning progress section
            progress_section = await self._generate_student_learning_progress_section(student_data)
            sections.append(progress_section)
            
            # Competency development section
            competency_section = await self._generate_student_competency_section(student_data)
            sections.append(competency_section)
            
            # Strengths and weaknesses section
            strengths_section = await self._generate_student_strengths_section(student_data)
            sections.append(strengths_section)
            
            # Next steps section
            next_steps_section = await self._generate_student_next_steps_section(student_data)
            sections.append(next_steps_section)
            
            # Generate summary
            summary = await self._generate_student_progress_summary(student_id, student_data)
            
            # Generate recommendations
            recommendations = await self._generate_student_recommendations(student_data)
            
            # Create report
            report = GeneratedReport(
                report_id=f"student_progress_{student_id}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}",
                report_type=ReportType.STUDENT_PROGRESS,
                title="Student Progress Report",
                description="Detailed analysis of student learning progress and performance",
                generated_for=student_id,
                generated_at=datetime.now(timezone.utc),
                period=ReportPeriod.MONTHLY,
                format=ReportFormat.JSON,
                sections=sections,
                summary=summary,
                recommendations=recommendations,
                metadata={
                    "data_points": len(student_data),
                    "subjects": list(set(d.get("subject", "") for d in student_data)),
                    "time_span_days": self._calculate_time_span(student_data)
                }
            )
            
            processing_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            
            return ReportGenerationResult(
                success=True,
                report=report,
                error_message=None,
                processing_time=processing_time,
                generated_at=datetime.now(timezone.utc)
            )
        
        except Exception as e:
            logger.error(f"Failed to generate student progress report: {e}")
            return ReportGenerationResult(
                success=False,
                report=None,
                error_message=str(e),
                processing_time=0.0,
                generated_at=datetime.now(timezone.utc)
            )
    
    async def generate_class_performance_report(
        self,
        class_id: str,
        class_data: List[Dict[str, Any]],
        report_config: Optional[Dict[str, Any]] = None
    ) -> ReportGenerationResult:
        """Generate class performance report"""
        try:
            start_time = datetime.now(timezone.utc)
            
            # Generate report sections
            sections = []
            
            # Class summary section
            summary_section = await self._generate_class_summary_section(class_id, class_data)
            sections.append(summary_section)
            
            # Performance analysis section
            analysis_section = await self._generate_class_performance_analysis_section(class_data)
            sections.append(analysis_section)
            
            # Distribution analysis section
            distribution_section = await self._generate_class_distribution_section(class_data)
            sections.append(distribution_section)
            
            # Trend analysis section
            trend_section = await self._generate_class_trend_section(class_data)
            sections.append(trend_section)
            
            # Comparative analysis section
            comparative_section = await self._generate_class_comparative_section(class_data)
            sections.append(comparative_section)
            
            # Generate summary
            summary = await self._generate_class_performance_summary(class_id, class_data)
            
            # Generate recommendations
            recommendations = await self._generate_class_recommendations(class_data)
            
            # Create report
            report = GeneratedReport(
                report_id=f"class_performance_{class_id}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}",
                report_type=ReportType.CLASS_PERFORMANCE,
                title="Class Performance Report",
                description="Comprehensive analysis of class performance and trends",
                generated_for=class_id,
                generated_at=datetime.now(timezone.utc),
                period=ReportPeriod.MONTHLY,
                format=ReportFormat.JSON,
                sections=sections,
                summary=summary,
                recommendations=recommendations,
                metadata={
                    "student_count": len(set(d.get("student_id") for d in class_data)),
                    "data_points": len(class_data),
                    "subjects": list(set(d.get("subject", "") for d in class_data))
                }
            )
            
            processing_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            
            return ReportGenerationResult(
                success=True,
                report=report,
                error_message=None,
                processing_time=processing_time,
                generated_at=datetime.now(timezone.utc)
            )
        
        except Exception as e:
            logger.error(f"Failed to generate class performance report: {e}")
            return ReportGenerationResult(
                success=False,
                report=None,
                error_message=str(e),
                processing_time=0.0,
                generated_at=datetime.now(timezone.utc)
            )
    
    async def generate_curriculum_alignment_report(
        self,
        alignment_data: List[Dict[str, Any]],
        curriculum_standards: Dict[str, Any],
        report_config: Optional[Dict[str, Any]] = None
    ) -> ReportGenerationResult:
        """Generate curriculum alignment report"""
        try:
            start_time = datetime.now(timezone.utc)
            
            # Generate report sections
            sections = []
            
            # Alignment overview section
            overview_section = await self._generate_alignment_overview_section(alignment_data, curriculum_standards)
            sections.append(overview_section)
            
            # Coverage analysis section
            coverage_section = await self._generate_coverage_analysis_section(alignment_data, curriculum_standards)
            sections.append(coverage_section)
            
            # Gap identification section
            gap_section = await self._generate_gap_identification_section(alignment_data, curriculum_standards)
            sections.append(gap_section)
            
            # Standard mapping section
            mapping_section = await self._generate_standard_mapping_section(alignment_data, curriculum_standards)
            sections.append(mapping_section)
            
            # Improvement areas section
            improvement_section = await self._generate_improvement_areas_section(alignment_data, curriculum_standards)
            sections.append(improvement_section)
            
            # Generate summary
            summary = await self._generate_curriculum_alignment_summary(alignment_data, curriculum_standards)
            
            # Generate recommendations
            recommendations = await self._generate_curriculum_recommendations(alignment_data, curriculum_standards)
            
            # Create report
            report = GeneratedReport(
                report_id=f"curriculum_alignment_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}",
                report_type=ReportType.CURRICULUM_ALIGNMENT,
                title="Curriculum Alignment Report",
                description="Analysis of curriculum alignment and coverage",
                generated_for="system",
                generated_at=datetime.now(timezone.utc),
                period=ReportPeriod.SEMESTER,
                format=ReportFormat.JSON,
                sections=sections,
                summary=summary,
                recommendations=recommendations,
                metadata={
                    "standards_analyzed": len(curriculum_standards),
                    "alignment_data_points": len(alignment_data),
                    "coverage_percentage": self._calculate_overall_coverage(alignment_data, curriculum_standards)
                }
            )
            
            processing_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            
            return ReportGenerationResult(
                success=True,
                report=report,
                error_message=None,
                processing_time=processing_time,
                generated_at=datetime.now(timezone.utc)
            )
        
        except Exception as e:
            logger.error(f"Failed to generate curriculum alignment report: {e}")
            return ReportGenerationResult(
                success=False,
                report=None,
                error_message=str(e),
                processing_time=0.0,
                generated_at=datetime.now(timezone.utc)
            )
    
    async def _generate_class_overview_section(self, class_data: List[Dict[str, Any]]) -> ReportSection:
        """Generate class overview section"""
        # Calculate class metrics
        student_count = len(set(d.get("student_id") for d in class_data))
        scores = [d.get("score", 0) for d in class_data]
        average_score = sum(scores) / len(scores) if scores else 0
        
        # Calculate engagement metrics
        total_activities = len(class_data)
        activities_per_student = total_activities / student_count if student_count > 0 else 0
        
        # Calculate performance distribution
        distribution = self._calculate_score_distribution(scores)
        
        content = {
            "student_count": student_count,
            "average_score": round(average_score, 1),
            "total_activities": total_activities,
            "activities_per_student": round(activities_per_student, 1),
            "performance_distribution": distribution,
            "top_performers": self._get_top_performers(class_data, 5),
            "at_risk_students": self._get_at_risk_students(class_data)
        }
        
        visualizations = [
            {
                "type": "pie_chart",
                "data": distribution,
                "title": "Performance Distribution"
            },
            {
                "type": "metric_cards",
                "data": [
                    {"label": "Total Students", "value": student_count},
                    {"label": "Average Score", "value": f"{average_score:.1f}%"},
                    {"label": "Activities", "value": total_activities}
                ],
                "title": "Key Metrics"
            }
        ]
        
        return ReportSection(
            section_id="class_overview",
            title="Class Overview",
            content=content,
            visualizations=visualizations,
            metadata={"generated_at": datetime.now(timezone.utc).isoformat()}
        )
    
    async def _generate_performance_summary_section(self, class_data: List[Dict[str, Any]]) -> ReportSection:
        """Generate performance summary section"""
        # Group by subject
        subject_performance = defaultdict(list)
        for data_point in class_data:
            subject = data_point.get("subject", "general")
            subject_performance[subject].append(data_point.get("score", 0))
        
        # Calculate subject averages
        subject_averages = {}
        for subject, scores in subject_performance.items():
            subject_averages[subject] = {
                "average": round(sum(scores) / len(scores), 1),
                "count": len(scores),
                "highest": max(scores),
                "lowest": min(scores)
            }
        
        # Calculate performance trends
        trends = self._calculate_performance_trends(class_data)
        
        content = {
            "subject_performance": subject_averages,
            "performance_trends": trends,
            "overall_statistics": self._calculate_overall_statistics(class_data),
            "improvement_areas": self._identify_improvement_areas(class_data)
        }
        
        visualizations = [
            {
                "type": "bar_chart",
                "data": subject_averages,
                "title": "Performance by Subject"
            },
            {
                "type": "line_chart",
                "data": trends,
                "title": "Performance Trends"
            }
        ]
        
        return ReportSection(
            section_id="performance_summary",
            title="Performance Summary",
            content=content,
            visualizations=visualizations,
            metadata={"generated_at": datetime.now(timezone.utc).isoformat()}
        )
    
    async def _generate_student_engagement_section(self, class_data: List[Dict[str, Any]]) -> ReportSection:
        """Generate student engagement section"""
        # Calculate engagement metrics
        student_engagement = defaultdict(lambda: {"activities": 0, "total_score": 0, "last_activity": None})
        
        for data_point in class_data:
            student_id = data_point.get("student_id")
            student_engagement[student_id]["activities"] += 1
            student_engagement[student_id]["total_score"] += data_point.get("score", 0)
            
            last_activity = data_point.get("timestamp", datetime.now(timezone.utc))
            if (student_engagement[student_id]["last_activity"] is None or 
                last_activity > student_engagement[student_id]["last_activity"]):
                student_engagement[student_id]["last_activity"] = last_activity
        
        # Calculate engagement levels
        engagement_levels = {}
        for student_id, data in student_engagement.items():
            avg_score = data["total_score"] / data["activities"] if data["activities"] > 0 else 0
            days_since_last = (datetime.now(timezone.utc) - data["last_activity"]).days if data["last_activity"] else 999
            
            engagement_level = "high"
            if days_since_last > 7 or avg_score < 60:
                engagement_level = "low"
            elif days_since_last > 3 or avg_score < 75:
                engagement_level = "medium"
            
            engagement_levels[student_id] = engagement_level
        
        # Count engagement levels
        engagement_distribution = {
            "high": list(engagement_levels.values()).count("high"),
            "medium": list(engagement_levels.values()).count("medium"),
            "low": list(engagement_levels.values()).count("low")
        }
        
        content = {
            "engagement_distribution": engagement_distribution,
            "average_activities_per_student": sum(data["activities"] for data in student_engagement.values()) / len(student_engagement),
            "most_engaged_students": self._get_most_engaged_students(student_engagement, 5),
            "least_engaged_students": self._get_least_engaged_students(student_engagement, 5),
            "engagement_trends": self._calculate_engagement_trends(class_data)
        }
        
        visualizations = [
            {
                "type": "pie_chart",
                "data": engagement_distribution,
                "title": "Engagement Distribution"
            },
            {
                "type": "table",
                "data": self._format_engagement_table(student_engagement),
                "title": "Student Engagement Details"
            }
        ]
        
        return ReportSection(
            section_id="student_engagement",
            title="Student Engagement",
            content=content,
            visualizations=visualizations,
            metadata={"generated_at": datetime.now(timezone.utc).isoformat()}
        )
    
    async def _generate_learning_gaps_section(self, class_data: List[Dict[str, Any]]) -> ReportSection:
        """Generate learning gaps section"""
        # Identify learning gaps
        gaps = self._identify_learning_gaps(class_data)
        
        # Categorize gaps by severity
        gap_categories = {
            "critical": [gap for gap in gaps if gap.get("severity") == "critical"],
            "significant": [gap for gap in gaps if gap.get("severity") == "significant"],
            "moderate": [gap for gap in gaps if gap.get("severity") == "moderate"],
            "minimal": [gap for gap in gaps if gap.get("severity") == "minimal"]
        }
        
        # Calculate gap statistics
        gap_statistics = {
            "total_gaps": len(gaps),
            "critical_gaps": len(gap_categories["critical"]),
            "students_affected": len(set(gap.get("student_id") for gap in gaps if gap.get("student_id"))),
            "most_common_gaps": self._get_most_common_gaps(gaps, 5)
        }
        
        content = {
            "gap_statistics": gap_statistics,
            "gap_categories": gap_categories,
            "detailed_gaps": gaps[:10],  # Top 10 gaps
            "gap_trends": self._analyze_gap_trends(gaps),
            "recommended_interventions": self._generate_gap_interventions(gap_categories)
        }
        
        visualizations = [
            {
                "type": "bar_chart",
                "data": {category: len(gaps) for category, gaps in gap_categories.items()},
                "title": "Learning Gaps by Severity"
            },
            {
                "type": "heatmap",
                "data": self._create_gap_heatmap(gaps),
                "title": "Learning Gap Heatmap"
            }
        ]
        
        return ReportSection(
            section_id="learning_gaps",
            title="Learning Gaps Analysis",
            content=content,
            visualizations=visualizations,
            metadata={"generated_at": datetime.now(timezone.utc).isoformat()}
        )
    
    async def _generate_recommendations_section(self, class_data: List[Dict[str, Any]], target_audience: str) -> ReportSection:
        """Generate recommendations section"""
        # Generate recommendations based on data analysis
        recommendations = []
        
        if target_audience == "teacher":
            recommendations.extend(await self._generate_teacher_recommendations(class_data))
        elif target_audience == "student":
            recommendations.extend(await self._generate_student_recommendations(class_data))
        elif target_audience == "administrator":
            recommendations.extend(await self._generate_administrator_recommendations(class_data))
        
        # Categorize recommendations
        categorized_recommendations = {
            "immediate": [r for r in recommendations if r.get("priority") == "high"],
            "short_term": [r for r in recommendations if r.get("priority") == "medium"],
            "long_term": [r for r in recommendations if r.get("priority") == "low"]
        }
        
        content = {
            "total_recommendations": len(recommendations),
            "categorized_recommendations": categorized_recommendations,
            "implementation_timeline": self._create_implementation_timeline(categorized_recommendations),
            "resource_requirements": self._assess_resource_requirements(recommendations),
            "success_metrics": self._define_success_metrics(recommendations)
        }
        
        visualizations = [
            {
                "type": "timeline",
                "data": content["implementation_timeline"],
                "title": "Recommendations Implementation Timeline"
            },
            {
                "type": "priority_matrix",
                "data": self._create_priority_matrix(recommendations),
                "title": "Recommendations Priority Matrix"
            }
        ]
        
        return ReportSection(
            section_id="recommendations",
            title="Recommendations",
            content=content,
            visualizations=visualizations,
            metadata={"target_audience": target_audience, "generated_at": datetime.now(timezone.utc).isoformat()}
        )
    
    async def _generate_student_overview_section(self, student_id: str, student_data: List[Dict[str, Any]]) -> ReportSection:
        """Generate student overview section"""
        if not student_data:
            return ReportSection(
                section_id="student_overview",
                title="Student Overview",
                content={},
                visualizations=[],
                metadata={"error": "No student data available"}
            )
        
        # Calculate basic metrics
        scores = [d.get("score", 0) for d in student_data]
        current_score = scores[-1] if scores else 0
        average_score = sum(scores) / len(scores) if scores else 0
        
        # Calculate trend
        trend = self._calculate_student_trend(scores)
        
        # Calculate performance level
        performance_level = self._determine_performance_level(current_score)
        
        content = {
            "student_id": student_id,
            "student_name": student_data[0].get("student_name", ""),
            "current_score": round(current_score, 1),
            "average_score": round(average_score, 1),
            "performance_level": performance_level,
            "trend": trend,
            "total_assessments": len(student_data),
            "subjects": list(set(d.get("subject", "") for d in student_data)),
            "last_activity": student_data[-1].get("timestamp", datetime.now(timezone.utc)).isoformat()
        }
        
        visualizations = [
            {
                "type": "metric_card",
                "data": {
                    "Current Score": f"{current_score:.1f}%",
                    "Average Score": f"{average_score:.1f}%",
                    "Performance Level": performance_level,
                    "Trend": trend
                },
                "title": "Performance Overview"
            },
            {
                "type": "sparkline",
                "data": scores,
                "title": "Score Trend"
            }
        ]
        
        return ReportSection(
            section_id="student_overview",
            title="Student Overview",
            content=content,
            visualizations=visualizations,
            metadata={"generated_at": datetime.now(timezone.utc).isoformat()}
        )
    
    async def _generate_student_learning_progress_section(self, student_data: List[Dict[str, Any]]) -> ReportSection:
        """Generate student learning progress section"""
        # Group by competency/subject
        progress_data = defaultdict(list)
        for data_point in student_data:
            competency = data_point.get("competency", data_point.get("subject", "general"))
            progress_data[competency].append(data_point)
        
        # Calculate progress for each area
        progress_summary = {}
        for area, data_points in progress_data.items():
            scores = [d.get("score", 0) for d in data_points]
            if scores:
                progress_summary[area] = {
                    "current_level": scores[-1],
                    "initial_level": scores[0],
                    "improvement": scores[-1] - scores[0],
                    "activities_completed": len(data_points),
                    "mastery_status": "achieved" if scores[-1] >= 85 else "in_progress"
                }
        
        # Calculate overall progress
        overall_progress = self._calculate_overall_progress(student_data)
        
        content = {
            "overall_progress": overall_progress,
            "progress_by_area": progress_summary,
            "learning_milestones": self._identify_learning_milestones(student_data),
            "time_spent_learning": self._calculate_time_spent(student_data),
            "progress_velocity": self._calculate_progress_velocity(student_data)
        }
        
        visualizations = [
            {
                "type": "radar_chart",
                "data": progress_summary,
                "title": "Progress by Area"
            },
            {
                "type": "progress_bar",
                "data": progress_summary,
                "title": "Learning Progress"
            }
        ]
        
        return ReportSection(
            section_id="learning_progress",
            title="Learning Progress",
            content=content,
            visualizations=visualizations,
            metadata={"generated_at": datetime.now(timezone.utc).isoformat()}
        )
    
    async def _generate_student_competency_section(self, student_data: List[Dict[str, Any]]) -> ReportSection:
        """Generate student competency development section"""
        # Analyze competency development
        competency_data = defaultdict(list)
        for data_point in student_data:
            competency = data_point.get("competency", "general")
            competency_data[competency].append(data_point)
        
        # Calculate competency levels
        competency_levels = {}
        for competency, data_points in competency_data.items():
            scores = [d.get("score", 0) for d in data_points]
            if scores:
                current_level = self._calculate_competency_level(scores[-1])
                target_level = 4  # Proficient level
                progress_percentage = ((current_level - 1) / (target_level - 1)) * 100
                
                competency_levels[competency] = {
                    "current_level": current_level,
                    "target_level": target_level,
                    "progress_percentage": round(progress_percentage, 1),
                    "evidence_count": len(data_points),
                    "mastery_achievements": [d for d in data_points if d.get("score", 0) >= 85]
                }
        
        content = {
            "competency_levels": competency_levels,
            "overall_competency_score": self._calculate_overall_competency_score(competency_levels),
            "competency_strengths": self._identify_competency_strengths(competency_levels),
            "competency_development_areas": self._identify_competency_development_areas(competency_levels),
            "next_competency_milestones": self._identify_next_milestones(competency_levels)
        }
        
        visualizations = [
            {
                "type": "competency_wheel",
                "data": competency_levels,
                "title": "Competency Development"
            },
            {
                "type": "progress_chart",
                "data": competency_levels,
                "title": "Competency Progress"
            }
        ]
        
        return ReportSection(
            section_id="competency_development",
            title="Competency Development",
            content=content,
            visualizations=visualizations,
            metadata={"generated_at": datetime.now(timezone.utc).isoformat()}
        )
    
    async def _generate_student_strengths_section(self, student_data: List[Dict[str, Any]]) -> ReportSection:
        """Generate student strengths and weaknesses section"""
        # Analyze strengths and weaknesses
        subject_performance = defaultdict(list)
        for data_point in student_data:
            subject = data_point.get("subject", "general")
            subject_performance[subject].append(data_point.get("score", 0))
        
        # Calculate subject averages
        subject_averages = {}
        for subject, scores in subject_performance.items():
            subject_averages[subject] = sum(scores) / len(scores)
        
        # Identify strengths and weaknesses
        strengths = [subject for subject, avg in subject_averages.items() if avg >= 80]
        weaknesses = [subject for subject, avg in subject_averages.items() if avg < 60]
        development_areas = [subject for subject, avg in subject_averages.items() if 60 <= avg < 80]
        
        content = {
            "strengths": strengths,
            "weaknesses": weaknesses,
            "development_areas": development_areas,
            "subject_performance": subject_averages,
            "learning_style_indicators": self._analyze_learning_style(student_data),
            "improvement_potential": self._assess_improvement_potential(student_data)
        }
        
        visualizations = [
            {
                "type": "bar_chart",
                "data": subject_averages,
                "title": "Performance by Subject"
            },
            {
                "type": "strength_weakness_chart",
                "data": {
                    "strengths": strengths,
                    "weaknesses": weaknesses,
                    "development_areas": development_areas
                },
                "title": "Strengths and Weaknesses"
            }
        ]
        
        return ReportSection(
            section_id="strengths_weaknesses",
            title="Strengths and Weaknesses",
            content=content,
            visualizations=visualizations,
            metadata={"generated_at": datetime.now(timezone.utc).isoformat()}
        )
    
    async def _generate_student_next_steps_section(self, student_data: List[Dict[str, Any]]) -> ReportSection:
        """Generate next steps section for student"""
        # Generate personalized next steps
        next_steps = []
        
        # Based on current performance
        scores = [d.get("score", 0) for d in student_data]
        current_score = scores[-1] if scores else 0
        
        if current_score < 60:
            next_steps.append({
                "action": "Focus on foundational concepts",
                "priority": "high",
                "timeline": "1-2 weeks",
                "resources": ["Basic practice exercises", "Tutoring support"]
            })
        elif current_score < 80:
            next_steps.append({
                "action": "Work on advanced applications",
                "priority": "medium",
                "timeline": "2-4 weeks",
                "resources": ["Challenging problems", "Project-based learning"]
            })
        
        # Based on learning gaps
        gaps = self._identify_student_learning_gaps(student_data)
        for gap in gaps[:3]:  # Top 3 gaps
            next_steps.append({
                "action": f"Address gap in {gap.get('area', 'general')}",
                "priority": "medium",
                "timeline": "2-3 weeks",
                "resources": gap.get("recommended_resources", [])
            })
        
        content = {
            "next_steps": next_steps,
            "learning_goals": self._generate_learning_goals(student_data),
            "milestone_timeline": self._create_milestone_timeline(student_data),
            "success_criteria": self._define_success_criteria(student_data),
            "support_resources": self._identify_support_resources(student_data)
        }
        
        visualizations = [
            {
                "type": "timeline",
                "data": content["milestone_timeline"],
                "title": "Learning Milestone Timeline"
            },
            {
                "type": "action_plan",
                "data": next_steps,
                "title": "Action Plan"
            }
        ]
        
        return ReportSection(
            section_id="next_steps",
            title="Next Steps",
            content=content,
            visualizations=visualizations,
            metadata={"generated_at": datetime.now(timezone.utc).isoformat()}
        )
    
    # Helper methods for report generation
    def _calculate_score_distribution(self, scores: List[float]) -> Dict[str, int]:
        """Calculate score distribution"""
        distribution = {
            "excellent": 0,
            "good": 0,
            "satisfactory": 0,
            "needs_improvement": 0,
            "critical": 0
        }
        
        for score in scores:
            if score >= 90:
                distribution["excellent"] += 1
            elif score >= 75:
                distribution["good"] += 1
            elif score >= 60:
                distribution["satisfactory"] += 1
            elif score >= 45:
                distribution["needs_improvement"] += 1
            else:
                distribution["critical"] += 1
        
        return distribution
    
    def _get_top_performers(self, class_data: List[Dict[str, Any]], limit: int) -> List[Dict[str, Any]]:
        """Get top performing students"""
        student_averages = defaultdict(list)
        for data_point in class_data:
            student_id = data_point.get("student_id")
            student_averages[student_id].append(data_point.get("score", 0))
        
        # Calculate averages
        student_avg_scores = []
        for student_id, scores in student_averages.items():
            avg_score = sum(scores) / len(scores)
            student_name = next((d.get("student_name", "") for d in class_data if d.get("student_id") == student_id), "")
            student_avg_scores.append({
                "student_id": student_id,
                "student_name": student_name,
                "average_score": round(avg_score, 1)
            })
        
        # Sort and return top performers
        student_avg_scores.sort(key=lambda x: x["average_score"], reverse=True)
        return student_avg_scores[:limit]
    
    def _get_at_risk_students(self, class_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Get at-risk students"""
        student_averages = defaultdict(list)
        for data_point in class_data:
            student_id = data_point.get("student_id")
            student_averages[student_id].append(data_point.get("score", 0))
        
        # Identify at-risk students (average < 60)
        at_risk_students = []
        for student_id, scores in student_averages.items():
            avg_score = sum(scores) / len(scores)
            if avg_score < 60:
                student_name = next((d.get("student_name", "") for d in class_data if d.get("student_id") == student_id), "")
                at_risk_students.append({
                    "student_id": student_id,
                    "student_name": student_name,
                    "average_score": round(avg_score, 1),
                    "risk_level": "high" if avg_score < 45 else "medium"
                })
        
        return at_risk_students
    
    def _calculate_performance_trends(self, class_data: List[Dict[str, Any]]) -> Dict[str, str]:
        """Calculate performance trends"""
        trends = {}
        
        # Group by subject
        subject_data = defaultdict(list)
        for data_point in class_data:
            subject = data_point.get("subject", "general")
            subject_data[subject].append(data_point)
        
        # Calculate trend for each subject
        for subject, data_points in subject_data.items():
            if len(data_points) >= 3:
                scores = [d.get("score", 0) for d in data_points]
                recent_avg = sum(scores[-3:]) / 3
                earlier_avg = sum(scores[:3]) / 3
                
                if recent_avg > earlier_avg + 5:
                    trends[subject] = "improving"
                elif recent_avg < earlier_avg - 5:
                    trends[subject] = "declining"
                else:
                    trends[subject] = "stable"
        
        return trends
    
    def _calculate_overall_statistics(self, class_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate overall class statistics"""
        scores = [d.get("score", 0) for d in class_data]
        
        if not scores:
            return {}
        
        return {
            "mean": round(sum(scores) / len(scores), 1),
            "median": round(sorted(scores)[len(scores) // 2], 1),
            "min": min(scores),
            "max": max(scores),
            "std_dev": round((sum((x - sum(scores) / len(scores)) ** 2 for x in scores) / len(scores)) ** 0.5, 1)
        }
    
    def _identify_improvement_areas(self, class_data: List[Dict[str, Any]]) -> List[str]:
        """Identify areas needing improvement"""
        improvement_areas = []
        
        # Group by subject
        subject_data = defaultdict(list)
        for data_point in class_data:
            subject = data_point.get("subject", "general")
            subject_data[subject].append(data_point.get("score", 0))
        
        # Identify subjects with low performance
        for subject, scores in subject_data.items():
            avg_score = sum(scores) / len(scores)
            if avg_score < 70:
                improvement_areas.append(subject)
        
        return improvement_areas
    
    def _get_most_engaged_students(self, student_engagement: Dict, limit: int) -> List[Dict[str, Any]]:
        """Get most engaged students"""
        engaged_students = []
        for student_id, data in student_engagement.items():
            engaged_students.append({
                "student_id": student_id,
                "activities": data["activities"],
                "average_score": data["total_score"] / data["activities"] if data["activities"] > 0 else 0
            })
        
        engaged_students.sort(key=lambda x: (x["activities"], x["average_score"]), reverse=True)
        return engaged_students[:limit]
    
    def _get_least_engaged_students(self, student_engagement: Dict, limit: int) -> List[Dict[str, Any]]:
        """Get least engaged students"""
        engaged_students = []
        for student_id, data in student_engagement.items():
            engaged_students.append({
                "student_id": student_id,
                "activities": data["activities"],
                "average_score": data["total_score"] / data["activities"] if data["activities"] > 0 else 0
            })
        
        engaged_students.sort(key=lambda x: (x["activities"], x["average_score"]))
        return engaged_students[:limit]
    
    def _calculate_engagement_trends(self, class_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate engagement trends"""
        # Group by week
        weekly_engagement = defaultdict(int)
        for data_point in class_data:
            timestamp = data_point.get("timestamp", datetime.now(timezone.utc))
            week = timestamp.strftime("%Y-W%U")
            weekly_engagement[week] += 1
        
        return {
            "weekly_activity": dict(weekly_engagement),
            "trend": "increasing" if len(weekly_engagement) > 1 else "stable"
        }
    
    def _format_engagement_table(self, student_engagement: Dict) -> List[Dict[str, Any]]:
        """Format engagement data for table visualization"""
        table_data = []
        for student_id, data in student_engagement.items():
            table_data.append({
                "student_id": student_id,
                "activities": data["activities"],
                "average_score": round(data["total_score"] / data["activities"], 1) if data["activities"] > 0 else 0,
                "last_activity": data["last_activity"].strftime("%Y-%m-%d") if data["last_activity"] else "N/A"
            })
        
        return table_data
    
    def _identify_learning_gaps(self, class_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identify learning gaps"""
        gaps = []
        
        # Group by subject/competency
        subject_data = defaultdict(list)
        for data_point in class_data:
            subject = data_point.get("subject", "general")
            subject_data[subject].append(data_point.get("score", 0))
        
        # Identify gaps in each subject
        for subject, scores in subject_data.items():
            avg_score = sum(scores) / len(scores)
            if avg_score < 70:
                severity = "critical" if avg_score < 50 else "significant" if avg_score < 60 else "moderate"
                gaps.append({
                    "area": subject,
                    "severity": severity,
                    "average_score": round(avg_score, 1),
                    "affected_students": len(scores)
                })
        
        return gaps
    
    def _analyze_gap_trends(self, gaps: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze learning gap trends"""
        gap_areas = [gap.get("area", "general") for gap in gaps]
        gap_severities = [gap.get("severity", "moderate") for gap in gaps]
        
        return {
            "most_common_gaps": self._get_most_common_items(gap_areas),
            "severity_distribution": self._get_most_common_items(gap_severities),
            "total_gap_areas": len(set(gap_areas))
        }
    
    def _generate_gap_interventions(self, gap_categories: Dict[str, List]) -> List[str]:
        """Generate interventions for learning gaps"""
        interventions = []
        
        if gap_categories.get("critical"):
            interventions.append("Immediate intensive intervention required")
        
        if gap_categories.get("significant"):
            interventions.append("Targeted remedial support needed")
        
        if gap_categories.get("moderate"):
            interventions.append("Additional practice and review recommended")
        
        return interventions
    
    def _get_most_common_items(self, items: List[str]) -> List[Tuple[str, int]]:
        """Get most common items with counts"""
        from collections import Counter
        return Counter(items).most_common(5)
    
    def _get_most_common_gaps(self, gaps: List[Dict[str, Any]], limit: int) -> List[Dict[str, Any]]:
        """Get most common learning gaps"""
        gap_areas = [gap.get("area", "general") for gap in gaps]
        area_counts = {}
        for area in gap_areas:
            area_counts[area] = area_counts.get(area, 0) + 1
        
        # Sort by count and return top gaps
        sorted_areas = sorted(area_counts.items(), key=lambda x: x[1], reverse=True)
        return [{"area": area, "count": count} for area, count in sorted_areas[:limit]]
    
    def _create_gap_heatmap(self, gaps: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Create gap heatmap data"""
        # Simplified heatmap data
        heatmap_data = {}
        for gap in gaps:
            area = gap.get("area", "general")
            severity = gap.get("severity", "moderate")
            severity_value = {"critical": 4, "significant": 3, "moderate": 2, "minimal": 1}.get(severity, 1)
            heatmap_data[area] = severity_value
        
        return heatmap_data
    
    def _create_implementation_timeline(self, categorized_recommendations: Dict[str, List]) -> List[Dict[str, Any]]:
        """Create implementation timeline for recommendations"""
        timeline = []
        
        if categorized_recommendations.get("immediate"):
            timeline.append({
                "phase": "Immediate (0-1 week)",
                "recommendations": categorized_recommendations["immediate"],
                "priority": "high"
            })
        
        if categorized_recommendations.get("short_term"):
            timeline.append({
                "phase": "Short Term (1-4 weeks)",
                "recommendations": categorized_recommendations["short_term"],
                "priority": "medium"
            })
        
        if categorized_recommendations.get("long_term"):
            timeline.append({
                "phase": "Long Term (1-3 months)",
                "recommendations": categorized_recommendations["long_term"],
                "priority": "low"
            })
        
        return timeline
    
    def _assess_resource_requirements(self, recommendations: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Assess resource requirements for recommendations"""
        requirements = {
            "teacher_time": "medium",
            "student_time": "medium",
            "materials_needed": [],
            "additional_support": False
        }
        
        for rec in recommendations:
            if "tutoring" in rec.get("description", "").lower():
                requirements["additional_support"] = True
            if "materials" in rec.get("description", "").lower():
                requirements["materials_needed"].append(rec.get("description", ""))
        
        return requirements
    
    def _define_success_metrics(self, recommendations: List[Dict[str, Any]]) -> List[str]:
        """Define success metrics for recommendations"""
        metrics = [
            "Improvement in average scores",
            "Reduction in learning gaps",
            "Increased student engagement",
            "Higher mastery achievement rates"
        ]
        
        return metrics
    
    def _create_priority_matrix(self, recommendations: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Create priority matrix for recommendations"""
        matrix = {
            "high_impact_high_effort": [],
            "high_impact_low_effort": [],
            "low_impact_high_effort": [],
            "low_impact_low_effort": []
        }
        
        for rec in recommendations:
            # Simplified categorization
            priority = rec.get("priority", "medium")
            if priority == "high":
                matrix["high_impact_low_effort"].append(rec)
            elif priority == "medium":
                matrix["high_impact_high_effort"].append(rec)
            else:
                matrix["low_impact_low_effort"].append(rec)
        
        return matrix
    
    def _calculate_time_span(self, data: List[Dict[str, Any]]) -> int:
        """Calculate time span in days"""
        if not data:
            return 0
        
        timestamps = [d.get("timestamp", datetime.now(timezone.utc)) for d in data]
        min_date = min(timestamps)
        max_date = max(timestamps)
        
        return (max_date - min_date).days
    
    def _calculate_student_trend(self, scores: List[float]) -> str:
        """Calculate student performance trend"""
        if len(scores) < 3:
            return "insufficient_data"
        
        recent_avg = sum(scores[-3:]) / 3
        earlier_avg = sum(scores[:3]) / 3
        
        if recent_avg > earlier_avg + 5:
            return "improving"
        elif recent_avg < earlier_avg - 5:
            return "declining"
        else:
            return "stable"
    
    def _determine_performance_level(self, score: float) -> str:
        """Determine performance level"""
        if score >= 90:
            return "excellent"
        elif score >= 75:
            return "good"
        elif score >= 60:
            return "satisfactory"
        elif score >= 45:
            return "needs_improvement"
        else:
            return "critical"
    
    def _calculate_overall_progress(self, student_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate overall learning progress"""
        if not student_data:
            return {}
        
        scores = [d.get("score", 0) for d in student_data]
        initial_score = scores[0]
        current_score = scores[-1]
        
        progress_percentage = ((current_score - initial_score) / initial_score * 100) if initial_score > 0 else 0
        
        return {
            "initial_score": initial_score,
            "current_score": current_score,
            "progress_percentage": round(progress_percentage, 1),
            "total_improvement": current_score - initial_score
        }
    
    def _identify_learning_milestones(self, student_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identify learning milestones"""
        milestones = []
        
        for i, data_point in enumerate(student_data):
            score = data_point.get("score", 0)
            if score >= 85:  # Mastery threshold
                milestones.append({
                    "milestone": f"Mastery achieved in {data_point.get('subject', 'general')}",
                    "date": data_point.get("timestamp", datetime.now(timezone.utc)).isoformat(),
                    "score": score
                })
        
        return milestones
    
    def _calculate_time_spent(self, student_data: List[Dict[str, Any]]) -> int:
        """Calculate total time spent learning"""
        return sum(d.get("time_spent", 0) for d in student_data)
    
    def _calculate_progress_velocity(self, student_data: List[Dict[str, Any]]) -> float:
        """Calculate progress velocity (score improvement per day)"""
        if len(student_data) < 2:
            return 0.0
        
        scores = [d.get("score", 0) for d in student_data]
        timestamps = [d.get("timestamp", datetime.now(timezone.utc)) for d in student_data]
        
        score_improvement = scores[-1] - scores[0]
        time_span = (timestamps[-1] - timestamps[0]).days
        
        return score_improvement / time_span if time_span > 0 else 0.0
    
    def _calculate_competency_level(self, score: float) -> int:
        """Calculate competency level from score"""
        return min(5, max(1, int(score / 20) + 1))
    
    def _calculate_overall_competency_score(self, competency_levels: Dict[str, Dict]) -> float:
        """Calculate overall competency score"""
        if not competency_levels:
            return 0.0
        
        total_progress = sum(data.get("progress_percentage", 0) for data in competency_levels.values())
        return total_progress / len(competency_levels)
    
    def _identify_competency_strengths(self, competency_levels: Dict[str, Dict]) -> List[str]:
        """Identify competency strengths"""
        strengths = []
        for competency, data in competency_levels.items():
            if data.get("progress_percentage", 0) >= 80:
                strengths.append(competency)
        
        return strengths
    
    def _identify_competency_development_areas(self, competency_levels: Dict[str, Dict]) -> List[str]:
        """Identify competency development areas"""
        development_areas = []
        for competency, data in competency_levels.items():
            if data.get("progress_percentage", 0) < 60:
                development_areas.append(competency)
        
        return development_areas
    
    def _identify_next_milestones(self, competency_levels: Dict[str, Dict]) -> List[str]:
        """Identify next competency milestones"""
        milestones = []
        for competency, data in competency_levels.items():
            current_level = data.get("current_level", 1)
            if current_level < 4:
                milestones.append(f"Achieve Level {current_level + 1} in {competency}")
        
        return milestones
    
    def _analyze_learning_style(self, student_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze learning style indicators"""
        # Simplified learning style analysis
        activity_types = defaultdict(int)
        for data_point in student_data:
            activity_type = data_point.get("activity_type", "general")
            activity_types[activity_type] += 1
        
        return {
            "preferred_activities": max(activity_types.items(), key=lambda x: x[1])[0] if activity_types else "general",
            "activity_diversity": len(activity_types)
        }
    
    def _assess_improvement_potential(self, student_data: List[Dict[str, Any]]) -> str:
        """Assess improvement potential"""
        scores = [d.get("score", 0) for d in student_data]
        if not scores:
            return "unknown"
        
        current_score = scores[-1]
        trend = self._calculate_student_trend(scores)
        
        if current_score < 60 and trend == "improving":
            return "high"
        elif current_score < 80:
            return "medium"
        else:
            return "low"
    
    def _identify_student_learning_gaps(self, student_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identify individual student learning gaps"""
        gaps = []
        
        # Group by subject
        subject_data = defaultdict(list)
        for data_point in student_data:
            subject = data_point.get("subject", "general")
            subject_data[subject].append(data_point.get("score", 0))
        
        # Identify gaps
        for subject, scores in subject_data.items():
            if scores:
                avg_score = sum(scores) / len(scores)
                if avg_score < 70:
                    gaps.append({
                        "area": subject,
                        "current_level": round(avg_score, 1),
                        "target_level": 75.0,
                        "gap_size": round(75.0 - avg_score, 1)
                    })
        
        return gaps
    
    def _generate_learning_goals(self, student_data: List[Dict[str, Any]]) -> List[str]:
        """Generate learning goals"""
        goals = []
        
        scores = [d.get("score", 0) for d in student_data]
        current_score = scores[-1] if scores else 0
        
        if current_score < 85:
            goals.append("Achieve mastery level (85%+) in current subjects")
        
        if self._calculate_student_trend(scores) == "declining":
            goals.append("Reverse declining performance trend")
        
        goals.append("Maintain consistent engagement in learning activities")
        
        return goals
    
    def _create_milestone_timeline(self, student_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Create milestone timeline"""
        timeline = []
        
        # Current position
        scores = [d.get("score", 0) for d in student_data]
        current_score = scores[-1] if scores else 0
        
        if current_score < 60:
            timeline.append({
                "milestone": "Reach satisfactory level (60%)",
                "target_date": (datetime.now(timezone.utc) + timedelta(weeks=2)).isoformat(),
                "status": "in_progress"
            })
        
        if current_score < 75:
            timeline.append({
                "milestone": "Reach good level (75%)",
                "target_date": (datetime.now(timezone.utc) + timedelta(weeks=4)).isoformat(),
                "status": "planned"
            })
        
        if current_score < 85:
            timeline.append({
                "milestone": "Achieve mastery (85%)",
                "target_date": (datetime.now(timezone.utc) + timedelta(weeks=8)).isoformat(),
                "status": "planned"
            })
        
        return timeline
    
    def _define_success_criteria(self, student_data: List[Dict[str, Any]]) -> List[str]:
        """Define success criteria"""
        return [
            "Consistent scores above 75%",
            "Positive performance trend",
            "Completion of all assigned activities",
            "Mastery in at least one subject area"
        ]
    
    def _identify_support_resources(self, student_data: List[Dict[str, Any]]) -> List[str]:
        """Identify support resources"""
        resources = ["Online learning materials", "Practice exercises", "Teacher support"]
        
        scores = [d.get("score", 0) for d in student_data]
        if scores and scores[-1] < 60:
            resources.extend(["Peer tutoring", "Additional study time", "Remedial classes"])
        
        return resources
    
    # Summary and recommendation generation methods
    async def _generate_teacher_dashboard_summary(self, class_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate teacher dashboard summary"""
        student_count = len(set(d.get("student_id") for d in class_data))
        scores = [d.get("score", 0) for d in class_data]
        average_score = sum(scores) / len(scores) if scores else 0
        
        at_risk_count = len([s for s in scores if s < 60])
        top_performer_count = len([s for s in scores if s >= 85])
        
        return {
            "total_students": student_count,
            "average_score": round(average_score, 1),
            "at_risk_students": at_risk_count,
            "top_performers": top_performer_count,
            "overall_performance": "good" if average_score >= 75 else "needs_improvement",
            "key_insights": [
                f"{at_risk_count} students need additional support",
                f"{top_performer_count} students achieving excellence"
            ]
        }
    
    async def _generate_teacher_recommendations(self, class_data: List[Dict[str, Any]]) -> List[str]:
        """Generate teacher recommendations"""
        recommendations = []
        
        scores = [d.get("score", 0) for d in class_data]
        average_score = sum(scores) / len(scores) if scores else 0
        
        if average_score < 70:
            recommendations.append("Review and adjust teaching strategies to improve class performance")
        
        at_risk_percentage = len([s for s in scores if s < 60]) / len(scores) * 100 if scores else 0
        if at_risk_percentage > 20:
            recommendations.append("Implement targeted interventions for at-risk students")
        
        recommendations.append("Continue monitoring student progress and engagement")
        
        return recommendations
    
    async def _generate_student_progress_summary(self, student_id: str, student_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate student progress summary"""
        if not student_data:
            return {}
        
        scores = [d.get("score", 0) for d in student_data]
        current_score = scores[-1]
        average_score = sum(scores) / len(scores)
        trend = self._calculate_student_trend(scores)
        
        return {
            "student_id": student_id,
            "current_performance": round(current_score, 1),
            "average_performance": round(average_score, 1),
            "trend": trend,
            "strengths": self._identify_student_strengths(student_data),
            "areas_for_improvement": self._identify_student_improvement_areas(student_data),
            "next_milestone": self._get_next_milestone(student_data)
        }
    
    async def _generate_student_recommendations(self, student_data: List[Dict[str, Any]]) -> List[str]:
        """Generate student recommendations"""
        recommendations = []
        
        scores = [d.get("score", 0) for d in student_data]
        current_score = scores[-1] if scores else 0
        
        if current_score < 60:
            recommendations.append("Focus on foundational concepts and seek additional help")
        elif current_score < 75:
            recommendations.append("Work on challenging problems to improve understanding")
        
        trend = self._calculate_student_trend(scores)
        if trend == "declining":
            recommendations.append("Review recent material and identify areas of difficulty")
        
        recommendations.append("Maintain consistent study schedule and practice regularly")
        
        return recommendations
    
    def _identify_student_strengths(self, student_data: List[Dict[str, Any]]) -> List[str]:
        """Identify student strengths"""
        strengths = []
        
        subject_performance = defaultdict(list)
        for data_point in student_data:
            subject = data_point.get("subject", "general")
            subject_performance[subject].append(data_point.get("score", 0))
        
        for subject, scores in subject_performance.items():
            avg_score = sum(scores) / len(scores)
            if avg_score >= 80:
                strengths.append(subject)
        
        return strengths
    
    def _identify_student_improvement_areas(self, student_data: List[Dict[str, Any]]) -> List[str]:
        """Identify student improvement areas"""
        improvement_areas = []
        
        subject_performance = defaultdict(list)
        for data_point in student_data:
            subject = data_point.get("subject", "general")
            subject_performance[subject].append(data_point.get("score", 0))
        
        for subject, scores in subject_performance.items():
            avg_score = sum(scores) / len(scores)
            if avg_score < 70:
                improvement_areas.append(subject)
        
        return improvement_areas
    
    def _get_next_milestone(self, student_data: List[Dict[str, Any]]) -> str:
        """Get next learning milestone"""
        scores = [d.get("score", 0) for d in student_data]
        current_score = scores[-1] if scores else 0
        
        if current_score < 60:
            return "Reach satisfactory performance level (60%)"
        elif current_score < 75:
            return "Achieve good performance level (75%)"
        elif current_score < 85:
            return "Attain mastery level (85%)"
        else:
            return "Maintain excellence and explore advanced topics"
    
    # Additional methods for other report types would be implemented here
    async def _generate_class_summary_section(self, class_id: str, class_data: List[Dict[str, Any]]) -> ReportSection:
        """Generate class summary section"""
        # Implementation similar to class overview but with more detailed analysis
        pass
    
    async def _generate_class_performance_analysis_section(self, class_data: List[Dict[str, Any]]) -> ReportSection:
        """Generate class performance analysis section"""
        # Implementation for detailed performance analysis
        pass
    
    async def _generate_class_distribution_section(self, class_data: List[Dict[str, Any]]) -> ReportSection:
        """Generate class distribution section"""
        # Implementation for score distribution analysis
        pass
    
    async def _generate_class_trend_section(self, class_data: List[Dict[str, Any]]) -> ReportSection:
        """Generate class trend section"""
        # Implementation for trend analysis
        pass
    
    async def _generate_class_comparative_section(self, class_data: List[Dict[str, Any]]) -> ReportSection:
        """Generate class comparative section"""
        # Implementation for comparative analysis
        pass
    
    async def _generate_class_performance_summary(self, class_id: str, class_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate class performance summary"""
        # Implementation for class performance summary
        pass
    
    async def _generate_class_recommendations(self, class_data: List[Dict[str, Any]]) -> List[str]:
        """Generate class recommendations"""
        # Implementation for class recommendations
        pass
    
    async def _generate_alignment_overview_section(self, alignment_data: List[Dict[str, Any]], curriculum_standards: Dict[str, Any]) -> ReportSection:
        """Generate alignment overview section"""
        # Implementation for curriculum alignment overview
        pass
    
    async def _generate_coverage_analysis_section(self, alignment_data: List[Dict[str, Any]], curriculum_standards: Dict[str, Any]) -> ReportSection:
        """Generate coverage analysis section"""
        # Implementation for coverage analysis
        pass
    
    async def _generate_gap_identification_section(self, alignment_data: List[Dict[str, Any]], curriculum_standards: Dict[str, Any]) -> ReportSection:
        """Generate gap identification section"""
        # Implementation for gap identification
        pass
    
    async def _generate_standard_mapping_section(self, alignment_data: List[Dict[str, Any]], curriculum_standards: Dict[str, Any]) -> ReportSection:
        """Generate standard mapping section"""
        # Implementation for standard mapping
        pass
    
    async def _generate_improvement_areas_section(self, alignment_data: List[Dict[str, Any]], curriculum_standards: Dict[str, Any]) -> ReportSection:
        """Generate improvement areas section"""
        # Implementation for improvement areas
        pass
    
    async def _generate_curriculum_alignment_summary(self, alignment_data: List[Dict[str, Any]], curriculum_standards: Dict[str, Any]) -> Dict[str, Any]:
        """Generate curriculum alignment summary"""
        # Implementation for curriculum alignment summary
        pass
    
    async def _generate_curriculum_recommendations(self, alignment_data: List[Dict[str, Any]], curriculum_standards: Dict[str, Any]) -> List[str]:
        """Generate curriculum recommendations"""
        # Implementation for curriculum recommendations
        pass
    
    def _calculate_overall_coverage(self, alignment_data: List[Dict[str, Any]], curriculum_standards: Dict[str, Any]) -> float:
        """Calculate overall curriculum coverage percentage"""
        # Simplified implementation
        if not curriculum_standards:
            return 0.0
        
        covered_standards = len(set(d.get("standard_code") for d in alignment_data if d.get("standard_code")))
        total_standards = len(curriculum_standards)
        
        return (covered_standards / total_standards * 100) if total_standards > 0 else 0.0

    # ------------------------------------------------------------------
    # PDF Export — Playwright (B4 Fix)
    # ------------------------------------------------------------------

    async def generate_pdf_individual(
        self,
        composite_token: str,
        student_data: Dict[str, Any],
        output_dir=None,
    ):
        """Generate individual student diagnostic PDF via Playwright."""
        from plugins.kru.pdf_exporter import PlaywrightPDFExporter
        return await PlaywrightPDFExporter().export_individual_pdf(
            composite_token, student_data, output_dir
        )

    async def generate_pdf_class_summary(
        self,
        classroom_token: str,
        class_data: List[Dict[str, Any]],
        output_dir=None,
    ):
        """Generate class summary PDF via Playwright."""
        from plugins.kru.pdf_exporter import PlaywrightPDFExporter
        return await PlaywrightPDFExporter().export_class_summary_pdf(
            classroom_token, class_data, output_dir
        )
