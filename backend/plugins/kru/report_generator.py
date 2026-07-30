"""
KRU Report Generator for SRO App V2
Report generation system for educational analytics and insights

Reference: KRU_Architecture_Summary.md - Database Schema, API Endpoints, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timezone

from ._report_models import (
    ReportType, ReportFormat, ReportPeriod,
    ReportSection, GeneratedReport, ReportGenerationResult,
)
from ._report_sections import _ReportSectionMixin
from ._report_helpers import _ReportHelperMixin

logger = logging.getLogger(__name__)


class KRUReportGenerator(_ReportSectionMixin, _ReportHelperMixin):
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
    
    # Section generators and helper methods are provided by mixins:
    #   _ReportSectionMixin  -> async section generators
    #   _ReportHelperMixin   -> calculation/analysis helpers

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
