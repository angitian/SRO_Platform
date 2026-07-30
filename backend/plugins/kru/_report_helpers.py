# -*- coding: utf-8 -*-
"""Helper methods for KRU report generation."""

from typing import Dict, List, Any, Tuple
from datetime import datetime, timezone, timedelta
from collections import defaultdict


class _ReportHelperMixin:
    """Mixin providing calculation and analysis helper methods for KRUReportGenerator."""

    def _calculate_score_distribution(self, scores: List[float]) -> Dict[str, int]:
        """Calculate score distribution"""
        distribution = {
            "excellent": 0,
            "good": 0,
            "satisfactory": 0,
            "needs_improvement": 0,
            "unsatisfactory": 0
        }

        for score in scores:
            if score >= 85:
                distribution["excellent"] += 1
            elif score >= 75:
                distribution["good"] += 1
            elif score >= 60:
                distribution["satisfactory"] += 1
            elif score >= 45:
                distribution["needs_improvement"] += 1
            else:
                distribution["unsatisfactory"] += 1

        return distribution

    def _get_top_performers(self, class_data: List[Dict[str, Any]], limit: int) -> List[Dict[str, Any]]:
        """Get top performing students"""
        student_averages = defaultdict(list)
        for data_point in class_data:
            student_id = data_point.get("student_id")
            student_averages[student_id].append(data_point.get("score", 0))

        student_avg_scores = []
        for student_id, scores in student_averages.items():
            avg_score = sum(scores) / len(scores)
            student_avg_scores.append({
                "student_id": student_id,
                "average_score": round(avg_score, 1)
            })

        student_avg_scores.sort(key=lambda x: x["average_score"], reverse=True)
        return student_avg_scores[:limit]

    def _get_at_risk_students(self, class_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Get at-risk students"""
        student_averages = defaultdict(list)
        for data_point in class_data:
            student_id = data_point.get("student_id")
            student_averages[student_id].append(data_point.get("score", 0))

        at_risk_students = []
        for student_id, scores in student_averages.items():
            avg_score = sum(scores) / len(scores)
            if avg_score < 60:
                at_risk_students.append({
                    "student_id": student_id,
                    "average_score": round(avg_score, 1)
                })

        return at_risk_students

    def _calculate_performance_trends(self, class_data: List[Dict[str, Any]]) -> Dict[str, str]:
        """Calculate performance trends"""
        trends = {}

        student_scores = defaultdict(list)
        for data_point in class_data:
            student_id = data_point.get("student_id")
            timestamp = data_point.get("timestamp", datetime.now(timezone.utc))
            score = data_point.get("score", 0)
            student_scores[student_id].append((timestamp, score))

        for student_id, score_list in student_scores.items():
            score_list.sort(key=lambda x: x[0])
            scores = [s for _, s in score_list]

            if len(scores) < 2:
                trends[student_id] = "stable"
            elif scores[-1] > scores[0] + 5:
                trends[student_id] = "improving"
            elif scores[-1] < scores[0] - 5:
                trends[student_id] = "declining"
            else:
                trends[student_id] = "stable"

        return trends

    def _calculate_overall_statistics(self, class_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate overall class statistics"""
        scores = [d.get("score", 0) for d in class_data]

        if not scores:
            return {"average": 0, "highest": 0, "lowest": 0, "std_dev": 0}

        return {
            "average": round(sum(scores) / len(scores), 1),
            "highest": max(scores),
            "lowest": min(scores),
            "std_dev": round((sum((x - sum(scores) / len(scores)) ** 2 for x in scores) / len(scores)) ** 0.5, 1)
        }

    def _identify_improvement_areas(self, class_data: List[Dict[str, Any]]) -> List[str]:
        """Identify areas needing improvement"""
        improvement_areas = []

        subject_scores = defaultdict(list)
        for data_point in class_data:
            subject = data_point.get("subject", "general")
            subject_scores[subject].append(data_point.get("score", 0))

        for subject, scores in subject_scores.items():
            avg_score = sum(scores) / len(scores)
            if avg_score < 75:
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

    def _calculate_overall_coverage(self, alignment_data: List[Dict[str, Any]], curriculum_standards: Dict[str, Any]) -> float:
        """Calculate overall curriculum coverage percentage"""
        # Simplified implementation
        if not curriculum_standards:
            return 0.0

        covered_standards = len(set(d.get("standard_code") for d in alignment_data if d.get("standard_code")))
        total_standards = len(curriculum_standards)

        return (covered_standards / total_standards * 100) if total_standards > 0 else 0.0
