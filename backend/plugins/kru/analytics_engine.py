"""
KRU Analytics Engine for SRO App V2
Learning analytics system for educational data analysis and insights

Reference: KRU_Architecture_Summary.md - Database Schema, API Endpoints, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
import statistics
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timezone
from dataclasses import dataclass
from enum import Enum
from collections import defaultdict

logger = logging.getLogger(__name__)


class AnalyticsType(Enum):
    """Types of analytics calculations"""
    LEARNING_PROGRESS = "learning_progress"
    PERFORMANCE_TREND = "performance_trend"
    COMPETENCY_TRACKING = "competency_tracking"
    LEARNING_GAP = "learning_gap"
    ENGAGEMENT_METRICS = "engagement_metrics"
    CURRICULUM_ALIGNMENT = "curriculum_alignment"
    PREDICTIVE_ANALYTICS = "predictive_analytics"


class TrendDirection(Enum):
    """Trend direction indicators"""
    IMPROVING = "improving"
    DECLINING = "declining"
    STABLE = "stable"
    FLUCTUATING = "fluctuating"


class GapSeverity(Enum):
    """Learning gap severity levels"""
    CRITICAL = "critical"
    SIGNIFICANT = "significant"
    MODERATE = "moderate"
    MINIMAL = "minimal"
    NO_GAP = "no_gap"


@dataclass
class LearningProgress:
    """Learning progress metrics"""
    student_id: str
    subject: str
    competency_area: str
    current_level: float
    target_level: float
    progress_rate: float
    time_to_mastery: Optional[int]  # days
    confidence_score: float
    metadata: Dict[str, Any]


@dataclass
class PerformanceTrend:
    """Performance trend analysis"""
    metric_name: str
    trend_direction: TrendDirection
    trend_strength: float  # 0-1
    change_rate: float
    confidence_interval: Tuple[float, float]
    data_points: List[float]
    analysis_period: Tuple[datetime, datetime]


@dataclass
class CompetencyLevel:
    """Competency level tracking"""
    competency_name: str
    current_level: int
    target_level: int
    progress_percentage: float
    evidence_count: int
    last_updated: datetime
    mastery_status: str


@dataclass
class LearningGap:
    """Learning gap identification"""
    gap_type: str
    severity: GapSeverity
    description: str
    affected_students: List[str]
    recommended_actions: List[str]
    priority_score: float
    estimated_closure_time: Optional[int]  # days


@dataclass
class AnalyticsResult:
    """Result of analytics calculation"""
    success: bool
    analytics_type: AnalyticsType
    results: Dict[str, Any]
    metadata: Dict[str, Any]
    confidence_score: float
    processing_time: float
    generated_at: datetime


class KRUAnalyticsEngine:
    """Analytics engine for educational data processing and insights"""
    
    def __init__(self):
        # Analytics configuration
        self.min_data_points = 3
        self.confidence_threshold = 0.7
        self.trend_sensitivity = 0.1
        
        # Performance thresholds
        self.performance_thresholds = {
            "excellent": 85.0,
            "good": 70.0,
            "satisfactory": 60.0,
            "needs_improvement": 50.0
        }
        
        # Competency frameworks
        self.competency_levels = {
            "beginner": 1,
            "developing": 2,
            "proficient": 3,
            "advanced": 4,
            "expert": 5
        }
        
        # Gap identification criteria
        self.gap_criteria = {
            "critical": {"score_diff": 30.0, "students_affected": 0.3},
            "significant": {"score_diff": 20.0, "students_affected": 0.2},
            "moderate": {"score_diff": 15.0, "students_affected": 0.15},
            "minimal": {"score_diff": 10.0, "students_affected": 0.1}
        }
        
        logger.info("KRUAnalyticsEngine initialized")
    
    async def calculate_learning_analytics(
        self,
        student_data: List[Dict[str, Any]],
        analytics_config: Optional[Dict[str, Any]] = None
    ) -> AnalyticsResult:
        """Calculate comprehensive learning analytics"""
        try:
            start_time = datetime.now(timezone.utc)
            
            results = {}
            
            # Calculate learning progress
            progress_metrics = await self._calculate_learning_progress(student_data)
            results["learning_progress"] = progress_metrics
            
            # Analyze performance trends
            trend_analysis = await self._analyze_performance_trends(student_data)
            results["performance_trends"] = trend_analysis
            
            # Track competencies
            competency_tracking = await self._track_competencies(student_data)
            results["competency_tracking"] = competency_tracking
            
            # Identify learning gaps
            gap_analysis = await self._identify_learning_gaps(student_data)
            results["learning_gaps"] = gap_analysis
            
            # Calculate engagement metrics
            engagement_metrics = await self._calculate_engagement_metrics(student_data)
            results["engagement_metrics"] = engagement_metrics
            
            # Generate predictive analytics
            predictive_insights = await self._generate_predictive_analytics(student_data)
            results["predictive_analytics"] = predictive_insights
            
            # Calculate overall confidence
            confidence_score = await self._calculate_analytics_confidence(results)
            
            processing_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            
            metadata = {
                "students_analyzed": len(student_data),
                "analytics_types": list(results.keys()),
                "processing_time": processing_time,
                "config": analytics_config,
                "generated_at": datetime.now(timezone.utc).isoformat()
            }
            
            return AnalyticsResult(
                success=True,
                analytics_type=AnalyticsType.LEARNING_PROGRESS,
                results=results,
                metadata=metadata,
                confidence_score=confidence_score,
                processing_time=processing_time,
                generated_at=datetime.now(timezone.utc)
            )
        
        except Exception as e:
            logger.error(f"Failed to calculate learning analytics: {e}")
            return AnalyticsResult(
                success=False,
                analytics_type=AnalyticsType.LEARNING_PROGRESS,
                results={},
                metadata={"error": str(e)},
                confidence_score=0.0,
                processing_time=0.0,
                generated_at=datetime.now(timezone.utc)
            )
    
    async def analyze_performance_trends(
        self,
        performance_data: List[Dict[str, Any]],
        time_period: Optional[int] = 30  # days
    ) -> AnalyticsResult:
        """Analyze performance trends over time"""
        try:
            start_time = datetime.now(timezone.utc)
            
            results = {}
            
            # Group data by metrics
            metrics_data = defaultdict(list)
            for data_point in performance_data:
                metric_name = data_point.get("metric_name", "performance")
                metrics_data[metric_name].append(data_point)
            
            # Analyze trends for each metric
            for metric_name, data_points in metrics_data.items():
                if len(data_points) >= self.min_data_points:
                    trend_analysis = await self._analyze_single_trend(data_points, time_period)
                    results[metric_name] = trend_analysis
            
            confidence_score = await self._calculate_trend_confidence(results)
            processing_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            
            metadata = {
                "metrics_analyzed": len(results),
                "time_period_days": time_period,
                "data_points": len(performance_data),
                "generated_at": datetime.now(timezone.utc).isoformat()
            }
            
            return AnalyticsResult(
                success=True,
                analytics_type=AnalyticsType.PERFORMANCE_TREND,
                results=results,
                metadata=metadata,
                confidence_score=confidence_score,
                processing_time=processing_time,
                generated_at=datetime.now(timezone.utc)
            )
        
        except Exception as e:
            logger.error(f"Failed to analyze performance trends: {e}")
            return AnalyticsResult(
                success=False,
                analytics_type=AnalyticsType.PERFORMANCE_TREND,
                results={},
                metadata={"error": str(e)},
                confidence_score=0.0,
                processing_time=0.0,
                generated_at=datetime.now(timezone.utc)
            )
    
    async def track_competencies(
        self,
        competency_data: List[Dict[str, Any]],
        framework: Optional[str] = "thai_core_curriculum"
    ) -> AnalyticsResult:
        """Track competency development over time"""
        try:
            start_time = datetime.now(timezone.utc)
            
            results = {}
            
            # Group data by competency
            competency_groups = defaultdict(list)
            for data_point in competency_data:
                competency_name = data_point.get("competency_name", "unknown")
                competency_groups[competency_name].append(data_point)
            
            # Track each competency
            for competency_name, data_points in competency_groups.items():
                competency_tracking = await self._track_single_competency(
                    competency_name, data_points, framework
                )
                results[competency_name] = competency_tracking
            
            confidence_score = await self._calculate_competency_confidence(results)
            processing_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            
            metadata = {
                "competencies_tracked": len(results),
                "framework": framework,
                "data_points": len(competency_data),
                "generated_at": datetime.now(timezone.utc).isoformat()
            }
            
            return AnalyticsResult(
                success=True,
                analytics_type=AnalyticsType.COMPETENCY_TRACKING,
                results=results,
                metadata=metadata,
                confidence_score=confidence_score,
                processing_time=processing_time,
                generated_at=datetime.now(timezone.utc)
            )
        
        except Exception as e:
            logger.error(f"Failed to track competencies: {e}")
            return AnalyticsResult(
                success=False,
                analytics_type=AnalyticsType.COMPETENCY_TRACKING,
                results={},
                metadata={"error": str(e)},
                confidence_score=0.0,
                processing_time=0.0,
                generated_at=datetime.now(timezone.utc)
            )
    
    async def identify_learning_gaps(
        self,
        assessment_data: List[Dict[str, Any]],
        curriculum_standards: Optional[Dict[str, Any]] = None
    ) -> AnalyticsResult:
        """Identify learning gaps and areas for improvement"""
        try:
            start_time = datetime.now(timezone.utc)
            
            results = {}
            
            # Analyze performance gaps
            performance_gaps = await self._identify_performance_gaps(assessment_data)
            results["performance_gaps"] = performance_gaps
            
            # Analyze competency gaps
            competency_gaps = await self._identify_competency_gaps(assessment_data)
            results["competency_gaps"] = competency_gaps
            
            # Analyze curriculum alignment gaps
            if curriculum_standards:
                curriculum_gaps = await self._identify_curriculum_gaps(
                    assessment_data, curriculum_standards
                )
                results["curriculum_gaps"] = curriculum_gaps
            
            # Prioritize gaps
            prioritized_gaps = await self._prioritize_learning_gaps(results)
            results["prioritized_gaps"] = prioritized_gaps
            
            confidence_score = await self._calculate_gap_confidence(results)
            processing_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            
            metadata = {
                "gaps_identified": len(prioritized_gaps),
                "assessment_data_points": len(assessment_data),
                "curriculum_standards_used": curriculum_standards is not None,
                "generated_at": datetime.now(timezone.utc).isoformat()
            }
            
            return AnalyticsResult(
                success=True,
                analytics_type=AnalyticsType.LEARNING_GAP,
                results=results,
                metadata=metadata,
                confidence_score=confidence_score,
                processing_time=processing_time,
                generated_at=datetime.now(timezone.utc)
            )
        
        except Exception as e:
            logger.error(f"Failed to identify learning gaps: {e}")
            return AnalyticsResult(
                success=False,
                analytics_type=AnalyticsType.LEARNING_GAP,
                results={},
                metadata={"error": str(e)},
                confidence_score=0.0,
                processing_time=0.0,
                generated_at=datetime.now(timezone.utc)
            )
    
    async def _calculate_learning_progress(self, student_data: List[Dict[str, Any]]) -> List[LearningProgress]:
        """Calculate learning progress metrics"""
        progress_metrics = []
        
        # Group data by student and subject
        student_progress = defaultdict(lambda: defaultdict(list))
        for data_point in student_data:
            student_id = data_point.get("student_id")
            subject = data_point.get("subject", "general")
            score = data_point.get("score", 0.0)
            timestamp = data_point.get("timestamp", datetime.now(timezone.utc))
            
            student_progress[student_id][subject].append({
                "score": score,
                "timestamp": timestamp
            })
        
        # Calculate progress for each student-subject combination
        for student_id, subjects in student_progress.items():
            for subject, scores in subjects.items():
                if len(scores) >= 2:
                    progress = self._calculate_individual_progress(student_id, subject, scores)
                    if progress:
                        progress_metrics.append(progress)
        
        return progress_metrics
    
    def _calculate_individual_progress(
        self,
        student_id: str,
        subject: str,
        score_data: List[Dict[str, Any]]
    ) -> Optional[LearningProgress]:
        """Calculate progress for individual student"""
        try:
            # Sort by timestamp
            score_data.sort(key=lambda x: x["timestamp"])
            
            # Calculate progress rate
            scores = [point["score"] for point in score_data]
            if len(scores) < 2:
                return None
            
            # Linear regression for trend
            x = list(range(len(scores)))
            y = scores
            n = len(scores)
            
            sum_x = sum(x)
            sum_y = sum(y)
            sum_xy = sum(x[i] * y[i] for i in range(n))
            sum_x2 = sum(x[i] ** 2 for i in range(n))
            
            # Calculate slope (progress rate)
            slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x ** 2)
            
            # Calculate confidence based on R²
            y_mean = sum_y / n
            ss_tot = sum((y[i] - y_mean) ** 2 for i in range(n))
            ss_res = sum((y[i] - (slope * x[i] + (sum_y - slope * sum_x) / n)) ** 2 for i in range(n))
            r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
            
            # Estimate time to mastery (assuming 85% as mastery)
            current_level = scores[-1]
            target_level = 85.0
            if slope > 0 and current_level < target_level:
                time_to_mastery = int((target_level - current_level) / slope)
            else:
                time_to_mastery = None
            
            return LearningProgress(
                student_id=student_id,
                subject=subject,
                competency_area=subject,  # Simplified
                current_level=current_level,
                target_level=target_level,
                progress_rate=slope,
                time_to_mastery=time_to_mastery,
                confidence_score=max(0, min(1, r_squared)),
                metadata={
                    "data_points": len(scores),
                    "time_span_days": (score_data[-1]["timestamp"] - score_data[0]["timestamp"]).days
                }
            )
        
        except Exception as e:
            logger.error(f"Failed to calculate individual progress: {e}")
            return None
    
    async def _analyze_performance_trends(self, student_data: List[Dict[str, Any]]) -> List[PerformanceTrend]:
        """Analyze performance trends across different metrics"""
        trends = []
        
        # Group data by different metrics
        metrics_data = defaultdict(list)
        for data_point in student_data:
            metric_name = data_point.get("metric_name", "performance")
            metrics_data[metric_name].append(data_point)
        
        # Analyze each metric
        for metric_name, data_points in metrics_data.items():
            if len(data_points) >= self.min_data_points:
                trend = await self._analyze_single_trend(data_points)
                trends.append(trend)
        
        return trends
    
    async def _analyze_single_trend(
        self,
        data_points: List[Dict[str, Any]],
        time_period: Optional[int] = None
    ) -> PerformanceTrend:
        """Analyze trend for a single metric"""
        # Sort by timestamp
        data_points.sort(key=lambda x: x.get("timestamp", datetime.now(timezone.utc)))
        
        # Extract values
        values = [point.get("value", point.get("score", 0)) for point in data_points]
        timestamps = [point.get("timestamp", datetime.now(timezone.utc)) for point in data_points]
        
        # Calculate trend using linear regression
        x = list(range(len(values)))
        y = values
        n = len(values)
        
        sum_x = sum(x)
        sum_y = sum(y)
        sum_xy = sum(x[i] * y[i] for i in range(n))
        sum_x2 = sum(x[i] ** 2 for i in range(n))
        
        slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x ** 2)
        
        # Determine trend direction
        if abs(slope) < self.trend_sensitivity:
            direction = TrendDirection.STABLE
        elif slope > 0:
            direction = TrendDirection.IMPROVING
        else:
            direction = TrendDirection.DECLINING
        
        # Calculate trend strength (normalized slope)
        trend_strength = min(1.0, abs(slope) / (max(y) - min(y)) if max(y) != min(y) else 0)
        
        # Calculate confidence interval (simplified)
        y_mean = sum_y / n
        std_dev = statistics.stdev(y) if len(y) > 1 else 0
        margin_error = 1.96 * (std_dev / (n ** 0.5)) if n > 1 else 0
        confidence_interval = (y_mean - margin_error, y_mean + margin_error)
        
        return PerformanceTrend(
            metric_name=data_points[0].get("metric_name", "performance"),
            trend_direction=direction,
            trend_strength=trend_strength,
            change_rate=slope,
            confidence_interval=confidence_interval,
            data_points=values,
            analysis_period=(timestamps[0], timestamps[-1])
        )
    
    async def _track_competencies(
        self,
        student_data: List[Dict[str, Any]]
    ) -> List[CompetencyLevel]:
        """Track competency levels across different areas"""
        competency_levels = []
        
        # Group data by competency
        competency_data = defaultdict(list)
        for data_point in student_data:
            competency = data_point.get("competency", "general")
            competency_data[competency].append(data_point)
        
        # Track each competency
        for competency_name, data_points in competency_data.items():
            competency_level = await self._track_single_competency(
                competency_name, data_points
            )
            competency_levels.append(competency_level)
        
        return competency_levels
    
    async def _track_single_competency(
        self,
        competency_name: str,
        data_points: List[Dict[str, Any]],
        framework: Optional[str] = None
    ) -> CompetencyLevel:
        """Track a single competency"""
        # Get latest assessment
        data_points.sort(key=lambda x: x.get("timestamp", datetime.now(timezone.utc)), reverse=True)
        latest_data = data_points[0]
        
        # Calculate current level (1-5 scale)
        score = latest_data.get("score", 0)
        current_level = min(5, max(1, int(score / 20) + 1))  # Convert score to 1-5 scale
        
        # Target level (usually 4 or 5 for mastery)
        target_level = 4
        
        # Calculate progress percentage
        progress_percentage = ((current_level - 1) / (target_level - 1)) * 100
        
        # Determine mastery status
        if current_level >= target_level:
            mastery_status = "mastered"
        elif current_level >= target_level - 1:
            mastery_status = "developing"
        else:
            mastery_status = "beginning"
        
        return CompetencyLevel(
            competency_name=competency_name,
            current_level=current_level,
            target_level=target_level,
            progress_percentage=progress_percentage,
            evidence_count=len(data_points),
            last_updated=latest_data.get("timestamp", datetime.now(timezone.utc)),
            mastery_status=mastery_status
        )
    
    async def _identify_learning_gaps(self, student_data: List[Dict[str, Any]]) -> List[LearningGap]:
        """Identify learning gaps across different areas"""
        gaps = []
        
        # Analyze performance gaps
        performance_gaps = await self._identify_performance_gaps(student_data)
        gaps.extend(performance_gaps)
        
        # Analyze competency gaps
        competency_gaps = await self._identify_competency_gaps(student_data)
        gaps.extend(competency_gaps)
        
        return gaps
    
    async def _identify_performance_gaps(self, student_data: List[Dict[str, Any]]) -> List[LearningGap]:
        """Identify performance-based learning gaps"""
        gaps = []
        
        # Group by subject/area
        subject_data = defaultdict(list)
        for data_point in student_data:
            subject = data_point.get("subject", "general")
            subject_data[subject].append(data_point)
        
        # Analyze each subject
        for subject, data_points in subject_data.items():
            scores = [point.get("score", 0) for point in data_points]
            if not scores:
                continue
            
            avg_score = sum(scores) / len(scores)
            target_score = self.performance_thresholds["good"]
            
            if avg_score < target_score:
                score_diff = target_score - avg_score
                affected_students = list(set(point.get("student_id") for point in data_points))
                
                # Determine severity
                severity = self._determine_gap_severity(score_diff, len(affected_students), len(data_points))
                
                gap = LearningGap(
                    gap_type="performance",
                    severity=severity,
                    description=f"Performance gap in {subject}: average score {avg_score:.1f} vs target {target_score}",
                    affected_students=affected_students,
                    recommended_actions=self._generate_gap_recommendations("performance", subject, score_diff),
                    priority_score=self._calculate_priority_score(severity, score_diff, len(affected_students)),
                    estimated_closure_time=self._estimate_closure_time(score_diff)
                )
                gaps.append(gap)
        
        return gaps
    
    async def _identify_competency_gaps(self, student_data: List[Dict[str, Any]]) -> List[LearningGap]:
        """Identify competency-based learning gaps"""
        gaps = []
        
        # Group by competency
        competency_data = defaultdict(list)
        for data_point in student_data:
            competency = data_point.get("competency", "general")
            competency_data[competency].append(data_point)
        
        # Analyze each competency
        for competency, data_points in competency_data.items():
            scores = [point.get("score", 0) for point in data_points]
            if not scores:
                continue
            
            avg_score = sum(scores) / len(scores)
            target_score = 70.0  # Competency mastery threshold
            
            if avg_score < target_score:
                score_diff = target_score - avg_score
                affected_students = list(set(point.get("student_id") for point in data_points))
                
                # Determine severity
                severity = self._determine_gap_severity(score_diff, len(affected_students), len(data_points))
                
                gap = LearningGap(
                    gap_type="competency",
                    severity=severity,
                    description=f"Competency gap in {competency}: average score {avg_score:.1f} vs target {target_score}",
                    affected_students=affected_students,
                    recommended_actions=self._generate_gap_recommendations("competency", competency, score_diff),
                    priority_score=self._calculate_priority_score(severity, score_diff, len(affected_students)),
                    estimated_closure_time=self._estimate_closure_time(score_diff)
                )
                gaps.append(gap)
        
        return gaps
    
    def _determine_gap_severity(self, score_diff: float, students_affected: int, total_students: int) -> GapSeverity:
        """Determine the severity of a learning gap"""
        affected_percentage = students_affected / total_students if total_students > 0 else 0
        
        # Check against criteria
        for severity, criteria in self.gap_criteria.items():
            if score_diff >= criteria["score_diff"] and affected_percentage >= criteria["students_affected"]:
                return GapSeverity(severity)
        
        return GapSeverity.MINIMAL
    
    def _generate_gap_recommendations(self, gap_type: str, area: str, score_diff: float) -> List[str]:
        """Generate recommendations for addressing learning gaps"""
        recommendations = []
        
        if gap_type == "performance":
            if score_diff > 25:
                recommendations.extend([
                    "Provide intensive remedial instruction",
                    "Use differentiated learning materials",
                    "Implement one-on-one tutoring"
                ])
            elif score_diff > 15:
                recommendations.extend([
                    "Provide additional practice exercises",
                    "Use peer tutoring",
                    "Implement formative assessments"
                ])
            else:
                recommendations.extend([
                    "Provide targeted review sessions",
                    "Use supplementary learning resources"
                ])
        
        elif gap_type == "competency":
            recommendations.extend([
                "Develop competency-based learning activities",
                "Provide hands-on practice opportunities",
                "Implement competency assessment rubrics"
            ])
        
        return recommendations
    
    def _calculate_priority_score(self, severity: GapSeverity, score_diff: float, students_affected: int) -> float:
        """Calculate priority score for learning gap"""
        severity_weights = {
            GapSeverity.CRITICAL: 1.0,
            GapSeverity.SIGNIFICANT: 0.8,
            GapSeverity.MODERATE: 0.6,
            GapSeverity.MINIMAL: 0.4,
            GapSeverity.NO_GAP: 0.0
        }
        
        base_score = severity_weights.get(severity, 0.0)
        impact_factor = min(1.0, students_affected / 10)  # Normalize by 10 students
        difficulty_factor = min(1.0, score_diff / 30)  # Normalize by 30 points
        
        return (base_score * 0.5) + (impact_factor * 0.3) + (difficulty_factor * 0.2)
    
    def _estimate_closure_time(self, score_diff: float) -> int:
        """Estimate time required to close learning gap (in days)"""
        # Simple estimation based on gap size
        if score_diff > 25:
            return 60  # 2 months
        elif score_diff > 15:
            return 30  # 1 month
        elif score_diff > 10:
            return 14  # 2 weeks
        else:
            return 7   # 1 week
    
    async def _calculate_engagement_metrics(self, student_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate student engagement metrics"""
        engagement_metrics = {}
        
        # Calculate participation rates
        total_activities = len(student_data)
        unique_students = len(set(point.get("student_id") for point in student_data))
        
        if total_activities > 0:
            participation_rate = unique_students / total_activities
        else:
            participation_rate = 0
        
        # Calculate activity frequency
        student_activities = defaultdict(int)
        for data_point in student_data:
            student_id = data_point.get("student_id")
            student_activities[student_id] += 1
        
        if student_activities:
            avg_activities = sum(student_activities.values()) / len(student_activities)
        else:
            avg_activities = 0
        
        engagement_metrics = {
            "participation_rate": participation_rate,
            "average_activities_per_student": avg_activities,
            "total_activities": total_activities,
            "unique_students": unique_students
        }
        
        return engagement_metrics
    
    async def _generate_predictive_analytics(self, student_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate predictive analytics insights"""
        predictions = {}
        
        # Predict performance trends
        performance_predictions = await self._predict_performance_trends(student_data)
        predictions["performance_trends"] = performance_predictions
        
        # Predict at-risk students
        at_risk_predictions = await self._predict_at_risk_students(student_data)
        predictions["at_risk_students"] = at_risk_predictions
        
        # Predict mastery timelines
        mastery_predictions = await self._predict_mastery_timelines(student_data)
        predictions["mastery_timelines"] = mastery_predictions
        
        return predictions
    
    async def _predict_performance_trends(self, student_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Predict future performance trends"""
        # Simplified prediction based on recent trends
        trends = await self._analyze_performance_trends(student_data)
        
        predictions = {}
        for trend in trends:
            if trend.trend_direction == TrendDirection.IMPROVING:
                predicted_change = "continue_improving"
            elif trend.trend_direction == TrendDirection.DECLINING:
                predicted_change = "continue_declining"
            else:
                predicted_change = "remain_stable"
            
            predictions[trend.metric_name] = {
                "predicted_trend": predicted_change,
                "confidence": trend.trend_strength,
                "next_period_score": trend.data_points[-1] + trend.change_rate if trend.data_points else 0
            }
        
        return predictions
    
    async def _predict_at_risk_students(self, student_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Predict students at risk of falling behind"""
        at_risk_students = []
        
        # Group by student
        student_scores = defaultdict(list)
        for data_point in student_data:
            student_id = data_point.get("student_id")
            score = data_point.get("score", 0)
            student_scores[student_id].append(score)
        
        # Identify at-risk students
        for student_id, scores in student_scores.items():
            if len(scores) >= 3:
                recent_avg = sum(scores[-3:]) / 3
                trend = scores[-1] - scores[-3] if len(scores) >= 3 else 0
                
                # Risk criteria
                if recent_avg < 60 or trend < -10:
                    risk_level = "high" if recent_avg < 50 else "medium"
                    at_risk_students.append({
                        "student_id": student_id,
                        "risk_level": risk_level,
                        "recent_average": recent_avg,
                        "trend": trend,
                        "recommended_intervention": "immediate" if risk_level == "high" else "monitor"
                    })
        
        return at_risk_students
    
    async def _predict_mastery_timelines(self, student_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Predict timelines for achieving mastery"""
        mastery_predictions = {}
        
        # Group by student and subject
        student_subjects = defaultdict(lambda: defaultdict(list))
        for data_point in student_data:
            student_id = data_point.get("student_id")
            subject = data_point.get("subject", "general")
            score = data_point.get("score", 0)
            student_subjects[student_id][subject].append(score)
        
        # Predict mastery for each student-subject
        for student_id, subjects in student_subjects.items():
            mastery_predictions[student_id] = {}
            for subject, scores in subjects.items():
                if len(scores) >= 3:
                    # Calculate trend
                    recent_trend = (scores[-1] - scores[-3]) / 3 if len(scores) >= 3 else 0
                    
                    if recent_trend > 0 and scores[-1] < 85:
                        days_to_mastery = int((85 - scores[-1]) / recent_trend) if recent_trend > 0 else None
                    else:
                        days_to_mastery = None
                    
                    mastery_predictions[student_id][subject] = {
                        "current_level": scores[-1],
                        "days_to_mastery": days_to_mastery,
                        "confidence": min(1.0, len(scores) / 10)
                    }
        
        return mastery_predictions
    
    async def _calculate_analytics_confidence(self, results: Dict[str, Any]) -> float:
        """Calculate overall confidence score for analytics results"""
        confidence_scores = []
        
        for result_type, result_data in results.items():
            if result_type == "learning_progress" and isinstance(result_data, list):
                if result_data:
                    avg_confidence = sum(r.confidence_score for r in result_data) / len(result_data)
                    confidence_scores.append(avg_confidence)
            
            elif result_type == "performance_trends" and isinstance(result_data, list):
                if result_data:
                    avg_confidence = sum(r.trend_strength for r in result_data) / len(result_data)
                    confidence_scores.append(avg_confidence)
            
            elif result_type == "learning_gaps" and isinstance(result_data, list):
                if result_data:
                    # Confidence based on number of gaps and severity
                    confidence_scores.append(0.8)  # Fixed confidence for gap analysis
        
        return sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0.0
    
    async def _calculate_trend_confidence(self, results: Dict[str, Any]) -> float:
        """Calculate confidence score for trend analysis"""
        if not results:
            return 0.0
        
        trend_strengths = []
        for trend in results.values():
            if hasattr(trend, 'trend_strength'):
                trend_strengths.append(trend.trend_strength)
        
        return sum(trend_strengths) / len(trend_strengths) if trend_strengths else 0.0
    
    async def _calculate_competency_confidence(self, results: Dict[str, Any]) -> float:
        """Calculate confidence score for competency tracking"""
        if not results:
            return 0.0
        
        # Base confidence on evidence count
        total_evidence = sum(comp.evidence_count for comp in results.values())
        avg_evidence = total_evidence / len(results) if results else 0
        
        # Normalize to 0-1 scale
        return min(1.0, avg_evidence / 10)
    
    async def _calculate_gap_confidence(self, results: Dict[str, Any]) -> float:
        """Calculate confidence score for gap analysis"""
        if not results:
            return 0.0
        
        # Confidence based on data volume and gap clarity
        total_gaps = 0
        for gap_type, gaps in results.items():
            if isinstance(gaps, list):
                total_gaps += len(gaps)
        
        # Higher confidence with more identified gaps (better data)
        return min(1.0, total_gaps / 20)
    
    async def _prioritize_learning_gaps(self, results: Dict[str, Any]) -> List[LearningGap]:
        """Prioritize learning gaps based on severity and impact"""
        all_gaps = []
        
        # Collect all gaps
        for gap_type, gaps in results.items():
            if isinstance(gaps, list):
                all_gaps.extend(gaps)
        
        # Sort by priority score (descending)
        all_gaps.sort(key=lambda x: x.priority_score, reverse=True)
        
        return all_gaps
    
    async def _identify_curriculum_gaps(
        self,
        assessment_data: List[Dict[str, Any]],
        curriculum_standards: Dict[str, Any]
    ) -> List[LearningGap]:
        """Identify gaps in curriculum alignment"""
        gaps = []
        
        # This is a simplified implementation
        # In practice, would compare assessment coverage with curriculum standards
        
        for standard_code, standard_info in curriculum_standards.items():
            # Check if standard is covered in assessments
            coverage = self._check_standard_coverage(standard_code, assessment_data)
            
            if coverage < 0.8:  # Less than 80% coverage
                gap = LearningGap(
                    gap_type="curriculum",
                    severity=GapSeverity.MODERATE if coverage > 0.5 else GapSeverity.SIGNIFICANT,
                    description=f"Curriculum gap in {standard_code}: {coverage:.1%} coverage",
                    affected_students=[],  # Would need more detailed analysis
                    recommended_actions=[
                        f"Develop assessments for {standard_code}",
                        f"Include {standard_info.get('description', 'standard')} in lesson plans"
                    ],
                    priority_score=0.7,
                    estimated_closure_time=30
                )
                gaps.append(gap)
        
        return gaps
    
    def _check_standard_coverage(self, standard_code: str, assessment_data: List[Dict[str, Any]]) -> float:
        """Check coverage of a specific curriculum standard"""
        # Simplified implementation - would need more sophisticated matching
        covered = 0
        total = len(assessment_data)
        
        for data_point in assessment_data:
            # Check if assessment relates to standard
            if standard_code.lower() in str(data_point).lower():
                covered += 1
        
        return covered / total if total > 0 else 0.0
