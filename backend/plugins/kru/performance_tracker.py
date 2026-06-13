"""
KRU Student Performance Tracker for SRO App V2
Student performance tracking and analytics system

Reference: KRU_Architecture_Summary.md - Database Schema, API Endpoints, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
import statistics
from typing import Dict, List, Optional, Any
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass
from enum import Enum
from collections import defaultdict

from .models import (
    PerformanceLevel
)

logger = logging.getLogger(__name__)


class PerformanceMetric(Enum):
    """Types of performance metrics"""
    AVERAGE_SCORE = "average_score"
    TREND = "trend"
    CONSISTENCY = "consistency"
    IMPROVEMENT_RATE = "improvement_rate"
    MASTERY_LEVEL = "mastery_level"
    ENGAGEMENT = "engagement"
    ATTENDANCE = "attendance"


class RiskLevel(Enum):
    """Student risk levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ProgressStatus(Enum):
    """Student progress status"""
    ON_TRACK = "on_track"
    AHEAD = "ahead"
    BEHIND = "behind"
    STAGNANT = "stagnant"
    DECLINING = "declining"


@dataclass
class StudentPerformance:
    """Individual student performance data"""
    student_id: str
    student_name: str
    grade_level: str
    subject: str
    current_score: float
    target_score: float
    trend_score: float
    consistency_score: float
    improvement_rate: float
    mastery_level: PerformanceLevel
    risk_level: RiskLevel
    progress_status: ProgressStatus
    last_updated: datetime
    metadata: Dict[str, Any]


@dataclass
class ClassPerformance:
    """Class-level performance summary"""
    class_id: str
    subject: str
    grade_level: str
    total_students: int
    average_score: float
    score_distribution: Dict[str, int]
    top_performers: List[str]
    at_risk_students: List[str]
    improvement_needed: List[str]
    class_trend: str
    engagement_rate: float
    last_updated: datetime


@dataclass
class LearningProgress:
    """Learning progress tracking"""
    student_id: str
    competency_area: str
    current_level: int
    target_level: int
    progress_percentage: float
    time_spent: int  # minutes
    activities_completed: int
    mastery_achievements: List[str]
    next_milestone: str
    estimated_completion: Optional[datetime]
    confidence_score: float


@dataclass
class PredictiveInsight:
    """Predictive analytics insights"""
    student_id: str
    prediction_type: str
    confidence: float
    prediction_value: Any
    time_horizon: int  # days
    factors: List[str]
    recommendations: List[str]
    generated_at: datetime


@dataclass
class TrackingResult:
    """Result of performance tracking"""
    success: bool
    tracking_type: str
    results: Dict[str, Any]
    metadata: Dict[str, Any]
    confidence_score: float
    processing_time: float
    generated_at: datetime


class StudentPerformanceTracker:
    """Student performance tracking and analytics system"""
    
    def __init__(self):
        # Performance thresholds
        self.performance_thresholds = {
            "excellent": 90.0,
            "good": 75.0,
            "satisfactory": 60.0,
            "needs_improvement": 45.0,
            "critical": 30.0
        }
        
        # Risk assessment criteria
        self.risk_criteria = {
            "critical": {"score_threshold": 30, "trend_threshold": -15, "consistency_threshold": 0.3},
            "high": {"score_threshold": 45, "trend_threshold": -10, "consistency_threshold": 0.5},
            "medium": {"score_threshold": 60, "trend_threshold": -5, "consistency_threshold": 0.7},
            "low": {"score_threshold": 75, "trend_threshold": 0, "consistency_threshold": 0.8}
        }
        
        # Progress tracking parameters
        self.min_data_points = 3
        self.trend_sensitivity = 0.1
        self.mastery_threshold = 85.0
        
        logger.info("StudentPerformanceTracker initialized")
    
    async def track_individual_performance(
        self,
        student_id: str,
        performance_data: List[Dict[str, Any]],
        tracking_config: Optional[Dict[str, Any]] = None
    ) -> TrackingResult:
        """Track individual student performance"""
        try:
            start_time = datetime.now(timezone.utc)
            
            results = {}
            
            # Calculate performance metrics
            performance_metrics = await self._calculate_performance_metrics(student_id, performance_data)
            results["performance_metrics"] = performance_metrics
            
            # Analyze learning progress
            learning_progress = await self._analyze_learning_progress(student_id, performance_data)
            results["learning_progress"] = learning_progress
            
            # Assess risk level
            risk_assessment = await self._assess_student_risk(student_id, performance_data)
            results["risk_assessment"] = risk_assessment
            
            # Generate predictive insights
            predictive_insights = await self._generate_student_predictions(student_id, performance_data)
            results["predictive_insights"] = predictive_insights
            
            # Calculate confidence score
            confidence_score = await self._calculate_tracking_confidence(results)
            
            processing_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            
            metadata = {
                "student_id": student_id,
                "data_points": len(performance_data),
                "tracking_config": tracking_config,
                "generated_at": datetime.now(timezone.utc).isoformat()
            }
            
            return TrackingResult(
                success=True,
                tracking_type="individual_performance",
                results=results,
                metadata=metadata,
                confidence_score=confidence_score,
                processing_time=processing_time,
                generated_at=datetime.now(timezone.utc)
            )
        
        except Exception as e:
            logger.error(f"Failed to track individual performance: {e}")
            return TrackingResult(
                success=False,
                tracking_type="individual_performance",
                results={},
                metadata={"error": str(e)},
                confidence_score=0.0,
                processing_time=0.0,
                generated_at=datetime.now(timezone.utc)
            )
    
    async def track_class_performance(
        self,
        class_id: str,
        class_data: List[Dict[str, Any]],
        tracking_config: Optional[Dict[str, Any]] = None
    ) -> TrackingResult:
        """Track class-level performance"""
        try:
            start_time = datetime.now(timezone.utc)
            
            results = {}
            
            # Calculate class performance summary
            class_summary = await self._calculate_class_summary(class_id, class_data)
            results["class_summary"] = class_summary
            
            # Analyze class distribution
            distribution_analysis = await self._analyze_class_distribution(class_data)
            results["distribution_analysis"] = distribution_analysis
            
            # Identify class trends
            class_trends = await self._analyze_class_trends(class_data)
            results["class_trends"] = class_trends
            
            # Generate class recommendations
            class_recommendations = await self._generate_class_recommendations(class_id, class_data)
            results["class_recommendations"] = class_recommendations
            
            # Calculate confidence score
            confidence_score = await self._calculate_tracking_confidence(results)
            
            processing_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            
            metadata = {
                "class_id": class_id,
                "total_students": len(set(d.get("student_id") for d in class_data)),
                "data_points": len(class_data),
                "tracking_config": tracking_config,
                "generated_at": datetime.now(timezone.utc).isoformat()
            }
            
            return TrackingResult(
                success=True,
                tracking_type="class_performance",
                results=results,
                metadata=metadata,
                confidence_score=confidence_score,
                processing_time=processing_time,
                generated_at=datetime.now(timezone.utc)
            )
        
        except Exception as e:
            logger.error(f"Failed to track class performance: {e}")
            return TrackingResult(
                success=False,
                tracking_type="class_performance",
                results={},
                metadata={"error": str(e)},
                confidence_score=0.0,
                processing_time=0.0,
                generated_at=datetime.now(timezone.utc)
            )
    
    async def track_learning_progress(
        self,
        student_id: str,
        progress_data: List[Dict[str, Any]],
        competency_framework: Optional[str] = None
    ) -> TrackingResult:
        """Track learning progress over time"""
        try:
            start_time = datetime.now(timezone.utc)
            
            results = {}
            
            # Calculate progress metrics
            progress_metrics = await self._calculate_progress_metrics(student_id, progress_data)
            results["progress_metrics"] = progress_metrics
            
            # Analyze competency development
            competency_development = await self._analyze_competency_development(student_id, progress_data)
            results["competency_development"] = competency_development
            
            # Track mastery achievements
            mastery_tracking = await self._track_mastery_achievements(student_id, progress_data)
            results["mastery_tracking"] = mastery_tracking
            
            # Predict completion timelines
            timeline_predictions = await self._predict_completion_timelines(student_id, progress_data)
            results["timeline_predictions"] = timeline_predictions
            
            # Calculate confidence score
            confidence_score = await self._calculate_tracking_confidence(results)
            
            processing_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            
            metadata = {
                "student_id": student_id,
                "competency_framework": competency_framework,
                "data_points": len(progress_data),
                "generated_at": datetime.now(timezone.utc).isoformat()
            }
            
            return TrackingResult(
                success=True,
                tracking_type="learning_progress",
                results=results,
                metadata=metadata,
                confidence_score=confidence_score,
                processing_time=processing_time,
                generated_at=datetime.now(timezone.utc)
            )
        
        except Exception as e:
            logger.error(f"Failed to track learning progress: {e}")
            return TrackingResult(
                success=False,
                tracking_type="learning_progress",
                results={},
                metadata={"error": str(e)},
                confidence_score=0.0,
                processing_time=0.0,
                generated_at=datetime.now(timezone.utc)
            )
    
    async def generate_predictive_analytics(
        self,
        student_data: List[Dict[str, Any]],
        prediction_horizon: int = 30  # days
    ) -> TrackingResult:
        """Generate predictive analytics for students"""
        try:
            start_time = datetime.now(timezone.utc)
            
            results = {}
            
            # Predict performance outcomes
            performance_predictions = await self._predict_performance_outcomes(student_data, prediction_horizon)
            results["performance_predictions"] = performance_predictions
            
            # Identify at-risk students
            risk_predictions = await self._predict_at_risk_students(student_data, prediction_horizon)
            results["risk_predictions"] = risk_predictions
            
            # Predict mastery timelines
            mastery_predictions = await self._predict_mastery_timelines(student_data, prediction_horizon)
            results["mastery_predictions"] = mastery_predictions
            
            # Generate intervention recommendations
            intervention_recommendations = await self._generate_intervention_recommendations(student_data)
            results["intervention_recommendations"] = intervention_recommendations
            
            # Calculate confidence score
            confidence_score = await self._calculate_tracking_confidence(results)
            
            processing_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            
            metadata = {
                "prediction_horizon_days": prediction_horizon,
                "students_analyzed": len(set(d.get("student_id") for d in student_data)),
                "data_points": len(student_data),
                "generated_at": datetime.now(timezone.utc).isoformat()
            }
            
            return TrackingResult(
                success=True,
                tracking_type="predictive_analytics",
                results=results,
                metadata=metadata,
                confidence_score=confidence_score,
                processing_time=processing_time,
                generated_at=datetime.now(timezone.utc)
            )
        
        except Exception as e:
            logger.error(f"Failed to generate predictive analytics: {e}")
            return TrackingResult(
                success=False,
                tracking_type="predictive_analytics",
                results={},
                metadata={"error": str(e)},
                confidence_score=0.0,
                processing_time=0.0,
                generated_at=datetime.now(timezone.utc)
            )
    
    async def _calculate_performance_metrics(
        self,
        student_id: str,
        performance_data: List[Dict[str, Any]]
    ) -> StudentPerformance:
        """Calculate comprehensive performance metrics for a student"""
        if not performance_data:
            raise ValueError("No performance data provided")
        
        # Sort by timestamp
        performance_data.sort(key=lambda x: x.get("timestamp", datetime.now(timezone.utc)))
        
        # Extract scores
        scores = [point.get("score", 0) for point in performance_data]
        
        # Calculate basic metrics
        current_score = scores[-1] if scores else 0
        average_score = sum(scores) / len(scores) if scores else 0
        
        # Calculate trend (linear regression)
        trend_score = self._calculate_trend_score(scores)
        
        # Calculate consistency (coefficient of variation)
        consistency_score = self._calculate_consistency_score(scores)
        
        # Calculate improvement rate
        improvement_rate = self._calculate_improvement_rate(scores)
        
        # Determine mastery level
        mastery_level = self._determine_mastery_level(current_score)
        
        # Assess risk level
        risk_level = self._assess_risk_level(current_score, trend_score, consistency_score)
        
        # Determine progress status
        progress_status = self._determine_progress_status(current_score, trend_score, improvement_rate)
        
        return StudentPerformance(
            student_id=student_id,
            student_name=performance_data[0].get("student_name", ""),
            grade_level=performance_data[0].get("grade_level", ""),
            subject=performance_data[0].get("subject", ""),
            current_score=current_score,
            target_score=85.0,  # Default mastery target
            trend_score=trend_score,
            consistency_score=consistency_score,
            improvement_rate=improvement_rate,
            mastery_level=mastery_level,
            risk_level=risk_level,
            progress_status=progress_status,
            last_updated=performance_data[-1].get("timestamp", datetime.now(timezone.utc)),
            metadata={
                "data_points": len(scores),
                "score_range": (min(scores), max(scores)) if scores else (0, 0)
            }
        )
    
    def _calculate_trend_score(self, scores: List[float]) -> float:
        """Calculate trend score using linear regression"""
        if len(scores) < 2:
            return 0.0
        
        x = list(range(len(scores)))
        y = scores
        n = len(scores)
        
        sum_x = sum(x)
        sum_y = sum(y)
        sum_xy = sum(x[i] * y[i] for i in range(n))
        sum_x2 = sum(x[i] ** 2 for i in range(n))
        
        # Calculate slope
        slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x ** 2)
        
        # Normalize to -1 to 1 scale
        return max(-1.0, min(1.0, slope / 10))
    
    def _calculate_consistency_score(self, scores: List[float]) -> float:
        """Calculate consistency score (higher = more consistent)"""
        if len(scores) < 2:
            return 1.0
        
        mean_score = sum(scores) / len(scores)
        if mean_score == 0:
            return 0.0
        
        # Coefficient of variation (normalized)
        std_dev = statistics.stdev(scores) if len(scores) > 1 else 0
        cv = std_dev / mean_score
        
        # Convert to consistency score (inverse of CV)
        consistency = max(0.0, 1.0 - cv)
        
        return consistency
    
    def _calculate_improvement_rate(self, scores: List[float]) -> float:
        """Calculate improvement rate over time"""
        if len(scores) < 2:
            return 0.0
        
        # Calculate improvement between first and last
        first_score = scores[0]
        last_score = scores[-1]
        
        if first_score == 0:
            return 0.0
        
        improvement = (last_score - first_score) / first_score
        return improvement
    
    def _determine_mastery_level(self, score: float) -> PerformanceLevel:
        """Determine mastery level based on score"""
        if score >= self.performance_thresholds["excellent"]:
            return PerformanceLevel.EXCELLENT
        elif score >= self.performance_thresholds["good"]:
            return PerformanceLevel.GOOD
        elif score >= self.performance_thresholds["satisfactory"]:
            return PerformanceLevel.SATISFACTORY
        elif score >= self.performance_thresholds["needs_improvement"]:
            return PerformanceLevel.NEEDS_IMPROVEMENT
        else:
            return PerformanceLevel.UNSATISFACTORY
    
    def _assess_risk_level(self, score: float, trend: float, consistency: float) -> RiskLevel:
        """Assess student risk level"""
        # Check against criteria
        for risk_level, criteria in self.risk_criteria.items():
            if (score <= criteria["score_threshold"] and
                trend <= criteria["trend_threshold"] and
                consistency <= criteria["consistency_threshold"]):
                return RiskLevel(risk_level)
        
        return RiskLevel.LOW
    
    def _determine_progress_status(
        self,
        current_score: float,
        trend: float,
        improvement_rate: float
    ) -> ProgressStatus:
        """Determine student progress status"""
        if current_score >= self.mastery_threshold:
            return ProgressStatus.ON_TRACK
        elif trend > self.trend_sensitivity and improvement_rate > 0.1:
            return ProgressStatus.AHEAD
        elif trend < -self.trend_sensitivity and improvement_rate < -0.1:
            return ProgressStatus.DECLINING
        elif abs(trend) < self.trend_sensitivity:
            return ProgressStatus.STAGNANT
        else:
            return ProgressStatus.BEHIND
    
    async def _analyze_learning_progress(
        self,
        student_id: str,
        performance_data: List[Dict[str, Any]]
    ) -> List[LearningProgress]:
        """Analyze learning progress across different areas"""
        progress_list = []
        
        # Group by competency area
        competency_data = defaultdict(list)
        for data_point in performance_data:
            competency = data_point.get("competency", "general")
            competency_data[competency].append(data_point)
        
        # Analyze each competency
        for competency, data_points in competency_data.items():
            progress = await self._analyze_competency_progress(student_id, competency, data_points)
            if progress:
                progress_list.append(progress)
        
        return progress_list
    
    async def _analyze_competency_progress(
        self,
        student_id: str,
        competency: str,
        data_points: List[Dict[str, Any]]
    ) -> Optional[LearningProgress]:
        """Analyze progress for a specific competency"""
        if not data_points:
            return None
        
        # Sort by timestamp
        data_points.sort(key=lambda x: x.get("timestamp", datetime.now(timezone.utc)))
        
        # Calculate current and target levels
        scores = [point.get("score", 0) for point in data_points]
        current_level = min(5, max(1, int(scores[-1] / 20) + 1))  # Convert to 1-5 scale
        target_level = 4  # Proficient level
        
        # Calculate progress percentage
        progress_percentage = ((current_level - 1) / (target_level - 1)) * 100
        
        # Calculate time spent (simplified)
        time_spent = sum(point.get("time_spent", 0) for point in data_points)
        
        # Count activities completed
        activities_completed = len(data_points)
        
        # Identify mastery achievements
        mastery_achievements = []
        for i, score in enumerate(scores):
            if score >= self.mastery_threshold:
                mastery_achievements.append(f"Milestone_{i+1}")
        
        # Determine next milestone
        next_milestone = f"Level_{min(current_level + 1, target_level)}"
        
        # Estimate completion time
        if len(scores) >= 3:
            recent_trend = (scores[-1] - scores[-3]) / 3
            if recent_trend > 0 and current_level < target_level:
                remaining_progress = target_level - current_level
                estimated_days = int(remaining_progress / (recent_trend / 20))  # Rough estimate
                estimated_completion = datetime.now(timezone.utc) + timedelta(days=estimated_days)
            else:
                estimated_completion = None
        else:
            estimated_completion = None
        
        # Calculate confidence score
        confidence_score = min(1.0, len(data_points) / 10)
        
        return LearningProgress(
            student_id=student_id,
            competency_area=competency,
            current_level=current_level,
            target_level=target_level,
            progress_percentage=progress_percentage,
            time_spent=time_spent,
            activities_completed=activities_completed,
            mastery_achievements=mastery_achievements,
            next_milestone=next_milestone,
            estimated_completion=estimated_completion,
            confidence_score=confidence_score
        )
    
    async def _assess_student_risk(
        self,
        student_id: str,
        performance_data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Comprehensive risk assessment for a student"""
        risk_assessment = {
            "overall_risk": RiskLevel.LOW,
            "risk_factors": [],
            "recommendations": [],
            "monitoring_priority": "low"
        }
        
        if not performance_data:
            return risk_assessment
        
        # Calculate current metrics
        scores = [point.get("score", 0) for point in performance_data]
        current_score = scores[-1] if scores else 0
        trend_score = self._calculate_trend_score(scores)
        consistency_score = self._calculate_consistency_score(scores)
        
        # Assess risk factors
        risk_factors = []
        
        # Score-based risk
        if current_score < self.performance_thresholds["critical"]:
            risk_factors.append("Critical performance level")
            risk_assessment["overall_risk"] = RiskLevel.CRITICAL
        elif current_score < self.performance_thresholds["needs_improvement"]:
            risk_factors.append("Below satisfactory performance")
            risk_assessment["overall_risk"] = RiskLevel.HIGH
        
        # Trend-based risk
        if trend_score < -0.2:
            risk_factors.append("Declining performance trend")
            if risk_assessment["overall_risk"] == RiskLevel.LOW:
                risk_assessment["overall_risk"] = RiskLevel.MEDIUM
        
        # Consistency-based risk
        if consistency_score < 0.5:
            risk_factors.append("Inconsistent performance")
            if risk_assessment["overall_risk"] == RiskLevel.LOW:
                risk_assessment["overall_risk"] = RiskLevel.MEDIUM
        
        # Engagement-based risk
        recent_activity = len([p for p in performance_data 
                             if (datetime.now(timezone.utc) - p.get("timestamp", datetime.now(timezone.utc))).days <= 7])
        if recent_activity < 3:
            risk_factors.append("Low recent activity")
        
        risk_assessment["risk_factors"] = risk_factors
        
        # Generate recommendations
        recommendations = []
        if risk_assessment["overall_risk"] in [RiskLevel.CRITICAL, RiskLevel.HIGH]:
            recommendations.extend([
                "Immediate intervention required",
                "One-on-one tutoring recommended",
                "Parent/guardian notification advised"
            ])
        elif risk_assessment["overall_risk"] == RiskLevel.MEDIUM:
            recommendations.extend([
                "Monitor progress closely",
                "Provide additional support resources",
                "Consider peer tutoring"
            ])
        
        risk_assessment["recommendations"] = recommendations
        
        # Set monitoring priority
        if risk_assessment["overall_risk"] in [RiskLevel.CRITICAL, RiskLevel.HIGH]:
            risk_assessment["monitoring_priority"] = "high"
        elif risk_assessment["overall_risk"] == RiskLevel.MEDIUM:
            risk_assessment["monitoring_priority"] = "medium"
        
        return risk_assessment
    
    async def _generate_student_predictions(
        self,
        student_id: str,
        performance_data: List[Dict[str, Any]]
    ) -> List[PredictiveInsight]:
        """Generate predictive insights for a student"""
        predictions = []
        
        if len(performance_data) < 3:
            return predictions
        
        # Sort by timestamp
        performance_data.sort(key=lambda x: x.get("timestamp", datetime.now(timezone.utc)))
        scores = [point.get("score", 0) for point in performance_data]
        
        # Predict performance trend
        trend_score = self._calculate_trend_score(scores)
        current_score = scores[-1]
        
        # Performance prediction
        predicted_score = current_score + (trend_score * 10 * 3)  # 3 periods ahead
        performance_prediction = PredictiveInsight(
            student_id=student_id,
            prediction_type="performance_score",
            confidence=min(1.0, len(scores) / 10),
            prediction_value=max(0, min(100, predicted_score)),
            time_horizon=21,  # 3 weeks
            factors=["recent_trend", "current_performance", "consistency"],
            recommendations=self._generate_performance_recommendations(predicted_score, trend_score),
            generated_at=datetime.now(timezone.utc)
        )
        predictions.append(performance_prediction)
        
        # Risk prediction
        risk_prediction = self._predict_risk_trajectory(student_id, scores, trend_score)
        if risk_prediction:
            predictions.append(risk_prediction)
        
        # Mastery prediction
        if current_score < self.mastery_threshold and trend_score > 0:
            mastery_prediction = self._predict_mastery_timeline(student_id, current_score, trend_score)
            if mastery_prediction:
                predictions.append(mastery_prediction)
        
        return predictions
    
    def _generate_performance_recommendations(self, predicted_score: float, trend: float) -> List[str]:
        """Generate recommendations based on performance prediction"""
        recommendations = []
        
        if predicted_score < self.performance_thresholds["critical"]:
            recommendations.extend([
                "Immediate intervention needed",
                "Intensive remedial support required",
                "Consider alternative learning approaches"
            ])
        elif predicted_score < self.performance_thresholds["needs_improvement"]:
            recommendations.extend([
                "Additional practice recommended",
                "Review fundamental concepts",
                "Provide extra support resources"
            ])
        elif trend < 0:
            recommendations.extend([
                "Address declining performance",
                "Identify underlying issues",
                "Adjust learning strategies"
            ])
        else:
            recommendations.extend([
                "Continue current learning path",
                "Provide enrichment opportunities",
                "Maintain monitoring"
            ])
        
        return recommendations
    
    def _predict_risk_trajectory(
        self,
        student_id: str,
        scores: List[float],
        trend: float
    ) -> Optional[PredictiveInsight]:
        """Predict risk trajectory for a student"""
        current_score = scores[-1]
        current_risk = self._assess_risk_level(current_score, trend, self._calculate_consistency_score(scores))
        
        # Predict future risk based on trend
        if trend < -0.1:
            if current_risk in [RiskLevel.LOW, RiskLevel.MEDIUM]:
                predicted_risk = RiskLevel.HIGH
            elif current_risk == RiskLevel.HIGH:
                predicted_risk = RiskLevel.CRITICAL
            else:
                predicted_risk = current_risk
        elif trend > 0.1:
            if current_risk == RiskLevel.CRITICAL:
                predicted_risk = RiskLevel.HIGH
            elif current_risk == RiskLevel.HIGH:
                predicted_risk = RiskLevel.MEDIUM
            else:
                predicted_risk = RiskLevel.LOW
        else:
            predicted_risk = current_risk
        
        return PredictiveInsight(
            student_id=student_id,
            prediction_type="risk_trajectory",
            confidence=0.7,
            prediction_value=predicted_risk.value,
            time_horizon=30,
            factors=["current_performance", "trend", "consistency"],
            recommendations=self._generate_risk_recommendations(predicted_risk),
            generated_at=datetime.now(timezone.utc)
        )
    
    def _predict_mastery_timeline(
        self,
        student_id: str,
        current_score: float,
        trend: float
    ) -> Optional[PredictiveInsight]:
        """Predict timeline to achieve mastery"""
        if trend <= 0:
            return None
        
        score_gap = self.mastery_threshold - current_score
        if score_gap <= 0:
            return None
        
        # Estimate days to mastery
        daily_improvement = trend * 10  # Rough conversion
        days_to_mastery = int(score_gap / daily_improvement)
        
        mastery_date = datetime.now(timezone.utc) + timedelta(days=days_to_mastery)
        
        return PredictiveInsight(
            student_id=student_id,
            prediction_type="mastery_timeline",
            confidence=min(1.0, abs(trend)),
            prediction_value=mastery_date.isoformat(),
            time_horizon=days_to_mastery,
            factors=["current_score", "improvement_rate", "mastery_threshold"],
            recommendations=[
                f"Maintain current improvement rate",
                f"Target mastery by {mastery_date.strftime('%Y-%m-%d')}",
                "Continue consistent practice"
            ],
            generated_at=datetime.now(timezone.utc)
        )
    
    def _generate_risk_recommendations(self, predicted_risk: RiskLevel) -> List[str]:
        """Generate recommendations based on predicted risk level"""
        recommendations = []
        
        if predicted_risk == RiskLevel.CRITICAL:
            recommendations.extend([
                "Immediate intervention required",
                "Comprehensive support plan needed",
                "Daily monitoring recommended"
            ])
        elif predicted_risk == RiskLevel.HIGH:
            recommendations.extend([
                "Intensive support recommended",
                "Weekly progress reviews",
                "Parent/guardian involvement"
            ])
        elif predicted_risk == RiskLevel.MEDIUM:
            recommendations.extend([
                "Monitor progress closely",
                "Provide additional resources",
                "Bi-weekly check-ins"
            ])
        else:
            recommendations.extend([
                "Continue current support",
                "Regular monitoring",
                "Maintain engagement"
            ])
        
        return recommendations
    
    async def _calculate_class_summary(
        self,
        class_id: str,
        class_data: List[Dict[str, Any]]
    ) -> ClassPerformance:
        """Calculate class-level performance summary"""
        if not class_data:
            raise ValueError("No class data provided")
        
        # Group by student
        student_scores = defaultdict(list)
        student_info = {}
        
        for data_point in class_data:
            student_id = data_point.get("student_id")
            score = data_point.get("score", 0)
            student_scores[student_id].append(score)
            
            if student_id not in student_info:
                student_info[student_id] = {
                    "name": data_point.get("student_name", ""),
                    "grade_level": data_point.get("grade_level", ""),
                    "subject": data_point.get("subject", "")
                }
        
        # Calculate class metrics
        all_scores = []
        student_averages = {}
        
        for student_id, scores in student_scores.items():
            avg_score = sum(scores) / len(scores)
            student_averages[student_id] = avg_score
            all_scores.extend(scores)
        
        # Class average
        class_average = sum(all_scores) / len(all_scores) if all_scores else 0
        
        # Score distribution
        distribution = self._calculate_score_distribution(all_scores)
        
        # Identify top performers and at-risk students
        sorted_students = sorted(student_averages.items(), key=lambda x: x[1], reverse=True)
        top_performers = [student_id for student_id, score in sorted_students[:5]]
        at_risk_students = [student_id for student_id, score in sorted_students if score < 60]
        improvement_needed = [student_id for student_id, score in sorted_students if 60 <= score < 75]
        
        # Class trend
        class_trend = self._calculate_class_trend(class_data)
        
        # Engagement rate (simplified)
        engagement_rate = len(student_scores) / len(set(d.get("student_id") for d in class_data)) if class_data else 0
        
        return ClassPerformance(
            class_id=class_id,
            subject=class_data[0].get("subject", ""),
            grade_level=class_data[0].get("grade_level", ""),
            total_students=len(student_scores),
            average_score=class_average,
            score_distribution=distribution,
            top_performers=top_performers,
            at_risk_students=at_risk_students,
            improvement_needed=improvement_needed,
            class_trend=class_trend,
            engagement_rate=engagement_rate,
            last_updated=max(d.get("timestamp", datetime.now(timezone.utc)) for d in class_data)
        )
    
    def _calculate_score_distribution(self, scores: List[float]) -> Dict[str, int]:
        """Calculate score distribution across performance levels"""
        distribution = {
            "excellent": 0,
            "good": 0,
            "satisfactory": 0,
            "needs_improvement": 0,
            "critical": 0
        }
        
        for score in scores:
            if score >= self.performance_thresholds["excellent"]:
                distribution["excellent"] += 1
            elif score >= self.performance_thresholds["good"]:
                distribution["good"] += 1
            elif score >= self.performance_thresholds["satisfactory"]:
                distribution["satisfactory"] += 1
            elif score >= self.performance_thresholds["needs_improvement"]:
                distribution["needs_improvement"] += 1
            else:
                distribution["critical"] += 1
        
        return distribution
    
    def _calculate_class_trend(self, class_data: List[Dict[str, Any]]) -> str:
        """Calculate overall class trend"""
        # Group by timestamp and calculate class average over time
        time_averages = defaultdict(list)
        
        for data_point in class_data:
            timestamp = data_point.get("timestamp", datetime.now(timezone.utc))
            date_key = timestamp.date()
            time_averages[date_key].append(data_point.get("score", 0))
        
        # Calculate daily averages
        daily_averages = []
        for date in sorted(time_averages.keys()):
            daily_avg = sum(time_averages[date]) / len(time_averages[date])
            daily_averages.append(daily_avg)
        
        if len(daily_averages) < 2:
            return "insufficient_data"
        
        # Calculate trend
        if len(daily_averages) >= 3:
            recent_avg = sum(daily_averages[-3:]) / 3
            earlier_avg = sum(daily_averages[:3]) / 3
            
            if recent_avg > earlier_avg + 5:
                return "improving"
            elif recent_avg < earlier_avg - 5:
                return "declining"
            else:
                return "stable"
        else:
            return "stable"
    
    async def _analyze_class_distribution(self, class_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze class performance distribution"""
        # Extract all scores
        scores = [point.get("score", 0) for point in class_data]
        
        if not scores:
            return {}
        
        # Calculate statistics
        distribution_analysis = {
            "mean": statistics.mean(scores),
            "median": statistics.median(scores),
            "mode": statistics.mode(scores) if len(set(scores)) < len(scores) else scores[0],
            "std_dev": statistics.stdev(scores) if len(scores) > 1 else 0,
            "min": min(scores),
            "max": max(scores),
            "range": max(scores) - min(scores),
            "quartiles": self._calculate_quartiles(scores)
        }
        
        return distribution_analysis
    
    def _calculate_quartiles(self, scores: List[float]) -> Dict[str, float]:
        """Calculate quartiles for score distribution"""
        sorted_scores = sorted(scores)
        n = len(sorted_scores)
        
        if n == 0:
            return {"q1": 0, "q2": 0, "q3": 0}
        
        q1_index = n // 4
        q2_index = n // 2
        q3_index = 3 * n // 4
        
        return {
            "q1": sorted_scores[q1_index],
            "q2": sorted_scores[q2_index],
            "q3": sorted_scores[q3_index]
        }
    
    async def _analyze_class_trends(self, class_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze class-level trends"""
        trends = {}
        
        # Group by subject if multiple subjects
        subject_data = defaultdict(list)
        for data_point in class_data:
            subject = data_point.get("subject", "general")
            subject_data[subject].append(data_point)
        
        # Analyze trends for each subject
        for subject, data_points in subject_data.items():
            if len(data_points) >= 3:
                subject_trend = self._calculate_class_trend(data_points)
                trends[subject] = subject_trend
        
        return trends
    
    async def _generate_class_recommendations(
        self,
        class_id: str,
        class_data: List[Dict[str, Any]]
    ) -> List[str]:
        """Generate recommendations for class improvement"""
        recommendations = []
        
        # Calculate class summary
        class_summary = await self._calculate_class_summary(class_id, class_data)
        
        # Based on average performance
        if class_summary.average_score < 60:
            recommendations.extend([
                "Review fundamental concepts with entire class",
                "Consider reteaching core material",
                "Implement additional practice sessions"
            ])
        elif class_summary.average_score < 75:
            recommendations.extend([
                "Provide differentiated instruction",
                "Offer additional support for struggling students",
                "Use peer tutoring strategies"
            ])
        
        # Based on distribution
        if class_summary.score_distribution["critical"] > len(class_summary.at_risk_students) * 0.3:
            recommendations.append("Significant portion needs intensive intervention")
        
        # Based on at-risk students
        if len(class_summary.at_risk_students) > len(class_summary.top_performers):
            recommendations.append("Focus on bringing lower-performing students up")
        
        # Based on class trend
        if class_summary.class_trend == "declining":
            recommendations.extend([
                "Address declining performance immediately",
                "Identify root causes of performance drop",
                "Implement recovery strategies"
            ])
        
        return recommendations
    
    async def _calculate_tracking_confidence(self, results: Dict[str, Any]) -> float:
        """Calculate overall confidence score for tracking results"""
        confidence_scores = []
        
        for result_type, result_data in results.items():
            if result_type == "performance_metrics" and hasattr(result_data, 'metadata'):
                data_points = result_data.metadata.get("data_points", 0)
                confidence_scores.append(min(1.0, data_points / 10))
            
            elif result_type == "class_summary" and hasattr(result_data, 'total_students'):
                confidence_scores.append(min(1.0, result_data.total_students / 20))
            
            elif result_type == "predictive_insights" and isinstance(result_data, list):
                if result_data:
                    avg_confidence = sum(insight.confidence for insight in result_data) / len(result_data)
                    confidence_scores.append(avg_confidence)
        
        return sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0.0
    
    async def _calculate_progress_metrics(
        self,
        student_id: str,
        progress_data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Calculate progress metrics"""
        if not progress_data:
            return {}
        
        # Sort by timestamp
        progress_data.sort(key=lambda x: x.get("timestamp", datetime.now(timezone.utc)))
        
        # Calculate overall progress
        scores = [point.get("score", 0) for point in progress_data]
        current_score = scores[-1] if scores else 0
        initial_score = scores[0] if scores else 0
        
        overall_progress = ((current_score - initial_score) / initial_score * 100) if initial_score > 0 else 0
        
        # Calculate time-based metrics
        time_span = (progress_data[-1].get("timestamp", datetime.now(timezone.utc)) - 
                    progress_data[0].get("timestamp", datetime.now(timezone.utc))).days
        
        # Calculate activity metrics
        total_activities = len(progress_data)
        activities_per_week = total_activities / (time_span / 7) if time_span > 0 else 0
        
        return {
            "overall_progress_percentage": overall_progress,
            "time_span_days": time_span,
            "total_activities": total_activities,
            "activities_per_week": activities_per_week,
            "current_score": current_score,
            "initial_score": initial_score
        }
    
    async def _analyze_competency_development(
        self,
        student_id: str,
        progress_data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Analyze competency development"""
        competency_development = {}
        
        # Group by competency
        competency_data = defaultdict(list)
        for data_point in progress_data:
            competency = data_point.get("competency", "general")
            competency_data[competency].append(data_point)
        
        # Analyze each competency
        for competency, data_points in competency_data.items():
            scores = [point.get("score", 0) for point in data_points]
            if scores:
                competency_development[competency] = {
                    "current_level": min(5, max(1, int(scores[-1] / 20) + 1)),
                    "progress_rate": self._calculate_improvement_rate(scores),
                    "mastery_status": "achieved" if scores[-1] >= self.mastery_threshold else "in_progress",
                    "activities_completed": len(data_points)
                }
        
        return competency_development
    
    async def _track_mastery_achievements(
        self,
        student_id: str,
        progress_data: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Track mastery achievements"""
        achievements = []
        
        for data_point in progress_data:
            score = data_point.get("score", 0)
            if score >= self.mastery_threshold:
                achievement = {
                    "achievement_type": "mastery",
                    "competency": data_point.get("competency", "general"),
                    "score": score,
                    "timestamp": data_point.get("timestamp", datetime.now(timezone.utc)),
                    "description": f"Achieved mastery in {data_point.get('competency', 'general')}"
                }
                achievements.append(achievement)
        
        return achievements
    
    async def _predict_completion_timelines(
        self,
        student_id: str,
        progress_data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Predict completion timelines for different competencies"""
        timelines = {}
        
        # Group by competency
        competency_data = defaultdict(list)
        for data_point in progress_data:
            competency = data_point.get("competency", "general")
            competency_data[competency].append(data_point)
        
        # Predict timeline for each competency
        for competency, data_points in competency_data.items():
            if len(data_points) >= 3:
                scores = [point.get("score", 0) for point in data_points]
                current_score = scores[-1]
                
                if current_score < self.mastery_threshold:
                    trend = self._calculate_trend_score(scores)
                    if trend > 0:
                        score_gap = self.mastery_threshold - current_score
                        daily_improvement = trend * 10
                        days_to_completion = int(score_gap / daily_improvement)
                        
                        timelines[competency] = {
                            "estimated_completion_days": days_to_completion,
                            "completion_date": (datetime.now(timezone.utc) + timedelta(days=days_to_completion)).isoformat(),
                            "confidence": min(1.0, abs(trend))
                        }
        
        return timelines
    
    async def _predict_performance_outcomes(
        self,
        student_data: List[Dict[str, Any]],
        prediction_horizon: int
    ) -> Dict[str, Any]:
        """Predict performance outcomes for students"""
        predictions = {}
        
        # Group by student
        student_data_grouped = defaultdict(list)
        for data_point in student_data:
            student_id = data_point.get("student_id")
            student_data_grouped[student_id].append(data_point)
        
        # Predict for each student
        for student_id, data_points in student_data_grouped.items():
            if len(data_points) >= 3:
                scores = [point.get("score", 0) for point in data_points]
                trend = self._calculate_trend_score(scores)
                current_score = scores[-1]
                
                # Predict score at horizon
                predicted_score = current_score + (trend * 10 * (prediction_horizon / 7))  # Weekly trend
                predicted_score = max(0, min(100, predicted_score))
                
                predictions[student_id] = {
                    "current_score": current_score,
                    "predicted_score": predicted_score,
                    "trend": trend,
                    "confidence": min(1.0, len(data_points) / 10)
                }
        
        return predictions
    
    async def _predict_at_risk_students(
        self,
        student_data: List[Dict[str, Any]],
        prediction_horizon: int
    ) -> List[Dict[str, Any]]:
        """Predict students at risk"""
        at_risk_predictions = []
        
        # Group by student
        student_data_grouped = defaultdict(list)
        for data_point in student_data:
            student_id = data_point.get("student_id")
            student_data_grouped[student_id].append(data_point)
        
        # Assess risk for each student
        for student_id, data_points in student_data_grouped.items():
            if len(data_points) >= 3:
                scores = [point.get("score", 0) for point in data_points]
                current_score = scores[-1]
                trend = self._calculate_trend_score(scores)
                consistency = self._calculate_consistency_score(scores)
                
                # Predict future risk
                future_score = current_score + (trend * 10 * (prediction_horizon / 7))
                future_risk = self._assess_risk_level(future_score, trend, consistency)
                
                if future_risk in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
                    at_risk_predictions.append({
                        "student_id": student_id,
                        "current_risk": self._assess_risk_level(current_score, trend, consistency).value,
                        "predicted_risk": future_risk.value,
                        "risk_factors": [
                            f"Current score: {current_score:.1f}",
                            f"Trend: {trend:.2f}",
                            f"Consistency: {consistency:.2f}"
                        ],
                        "recommended_actions": self._generate_risk_recommendations(future_risk)
                    })
        
        return at_risk_predictions
    
    async def _predict_mastery_timelines(
        self,
        student_data: List[Dict[str, Any]],
        prediction_horizon: int
    ) -> Dict[str, Any]:
        """Predict mastery timelines"""
        mastery_predictions = {}
        
        # Group by student
        student_data_grouped = defaultdict(list)
        for data_point in student_data:
            student_id = data_point.get("student_id")
            student_data_grouped[student_id].append(data_point)
        
        # Predict mastery for each student
        for student_id, data_points in student_data_grouped.items():
            if len(data_points) >= 3:
                scores = [point.get("score", 0) for point in data_points]
                current_score = scores[-1]
                trend = self._calculate_trend_score(scores)
                
                if current_score < self.mastery_threshold and trend > 0:
                    score_gap = self.mastery_threshold - current_score
                    daily_improvement = trend * 10
                    days_to_mastery = int(score_gap / daily_improvement)
                    
                    if days_to_mastery <= prediction_horizon:
                        mastery_predictions[student_id] = {
                            "days_to_mastery": days_to_mastery,
                            "mastery_date": (datetime.now(timezone.utc) + timedelta(days=days_to_mastery)).isoformat(),
                            "confidence": min(1.0, abs(trend))
                        }
        
        return mastery_predictions
    
    async def _generate_intervention_recommendations(
        self,
        student_data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate intervention recommendations"""
        recommendations = {
            "immediate_interventions": [],
            "short_term_interventions": [],
            "long_term_interventions": [],
            "preventive_measures": []
        }
        
        # Group by student
        student_data_grouped = defaultdict(list)
        for data_point in student_data:
            student_id = data_point.get("student_id")
            student_data_grouped[student_id].append(data_point)
        
        # Generate recommendations for each student
        for student_id, data_points in student_data_grouped.items():
            if len(data_points) >= 3:
                scores = [point.get("score", 0) for point in data_points]
                current_score = scores[-1]
                trend = self._calculate_trend_score(scores)
                
                if current_score < self.performance_thresholds["critical"]:
                    recommendations["immediate_interventions"].append({
                        "student_id": student_id,
                        "action": "Intensive remedial support",
                        "priority": "critical"
                    })
                elif current_score < self.performance_thresholds["needs_improvement"]:
                    recommendations["short_term_interventions"].append({
                        "student_id": student_id,
                        "action": "Additional support and tutoring",
                        "priority": "high"
                    })
                elif trend < -0.1:
                    recommendations["preventive_measures"].append({
                        "student_id": student_id,
                        "action": "Monitor and address declining performance",
                        "priority": "medium"
                    })
        
        return recommendations
