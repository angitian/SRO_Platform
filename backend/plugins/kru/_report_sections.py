# -*- coding: utf-8 -*-
"""Section generator methods for KRU report generation."""

from typing import Dict, List, Any
from datetime import datetime, timezone
from collections import defaultdict

from ._report_models import ReportSection


class _ReportSectionMixin:
    """Mixin providing async section generation methods for KRUReportGenerator."""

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
