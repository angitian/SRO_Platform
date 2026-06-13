"""
Risk Analyzer for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Risk Analyzer
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.5.2: สร้าง Risk Analysis System
"""

import time
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class RiskLevel(Enum):
    """Risk level enumeration"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class RiskAssessment:
    """Risk assessment result"""
    risk_id: str
    risk_level: RiskLevel
    risk_score: float
    factors: Dict[str, float]
    prediction_429: bool
    probability_429: float
    timestamp: float
    recommendations: List[str] = field(default_factory=list)


@dataclass
class RiskReport:
    """Risk report"""
    report_id: str
    timestamp: float
    assessments: List[RiskAssessment]
    overall_risk_level: RiskLevel
    summary: str
    mitigation_strategies: List[str]


class RiskAnalyzer:
    """
    Risk Analyzer for API rate limiting and usage analysis
    
    Implements:
    - 429 risk prediction
    - Multi-factor risk assessment
    - Risk mitigation strategies
    - Risk reporting
    """
    
    def __init__(self, analyzer_id: str):
        self._analyzer_id = analyzer_id
        
        # Risk thresholds
        self._risk_thresholds = {
            RiskLevel.LOW: 0.3,
            RiskLevel.MEDIUM: 0.6,
            RiskLevel.HIGH: 0.8,
            RiskLevel.CRITICAL: 0.9
        }
        
        # 429 prediction model (simplified)
        self._429_threshold = 0.7
        
        # Risk history
        self._risk_history: List[RiskAssessment] = []
        
        # Mitigation strategies registry
        self._mitigation_strategies: Dict[str, List[str]] = {
            RiskLevel.LOW.value: ['Monitor usage patterns'],
            RiskLevel.MEDIUM.value: ['Reduce request rate', 'Implement caching'],
            RiskLevel.HIGH.value: ['Throttle requests', 'Increase rate limits', 'Add retry logic'],
            RiskLevel.CRITICAL.value: ['Emergency throttling', 'Scale resources', 'Alert administrators']
        }
        
        logger.info(f"RiskAnalyzer '{analyzer_id}' initialized")
    
    def get_analyzer_id(self) -> str:
        """Get analyzer ID"""
        return self._analyzer_id
    
    def assess_risk(
        self,
        usage_data: Dict[str, Any],
        error_data: Dict[str, Any],
        trend_data: Dict[str, Any]
    ) -> RiskAssessment:
        """
        Perform multi-factor risk assessment
        
        Args:
            usage_data: Usage metrics
            error_data: Error metrics
            trend_data: Trend analysis data
        
        Returns:
            Risk assessment result
        """
        # Calculate individual factor scores
        usage_score = usage_data.get('risk_score', 0.0)
        peak_score = usage_data.get('peak_risk_score', 0.0)
        error_score = error_data.get('error_risk_score', 0.0)
        trend_score = trend_data.get('trend_risk_score', 0.0)
        
        # Weighted risk calculation
        risk_score = (
            usage_score * 0.4 +
            peak_score * 0.3 +
            error_score * 0.2 +
            trend_score * 0.1
        )
        
        # Determine risk level
        risk_level = self._determine_risk_level(risk_score)
        
        # Predict 429 (rate limit exceeded)
        prediction_429, probability_429 = self._predict_429(usage_data, error_data)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(risk_level, prediction_429)
        
        # Create assessment
        assessment = RiskAssessment(
            risk_id=f"risk_{int(time.time())}",
            risk_level=risk_level,
            risk_score=risk_score,
            factors={
                'usage': usage_score,
                'peak': peak_score,
                'error': error_score,
                'trend': trend_score
            },
            prediction_429=prediction_429,
            probability_429=probability_429,
            timestamp=time.time(),
            recommendations=recommendations
        )
        
        # Store in history
        self._risk_history.append(assessment)
        
        # Keep history manageable
        if len(self._risk_history) > 1000:
            self._risk_history.pop(0)
        
        logger.info(f"Risk assessment: {risk_level.value} (score: {risk_score:.2f}, 429 risk: {probability_429:.2f})")
        
        return assessment
    
    def _determine_risk_level(self, risk_score: float) -> RiskLevel:
        """
        Determine risk level from score
        
        Args:
            risk_score: Risk score (0-1)
        
        Returns:
            Risk level
        """
        if risk_score >= self._risk_thresholds[RiskLevel.CRITICAL]:
            return RiskLevel.CRITICAL
        elif risk_score >= self._risk_thresholds[RiskLevel.HIGH]:
            return RiskLevel.HIGH
        elif risk_score >= self._risk_thresholds[RiskLevel.MEDIUM]:
            return RiskLevel.MEDIUM
        else:
            return RiskLevel.LOW
    
    def _predict_429(self, usage_data: Dict[str, Any], error_data: Dict[str, Any]) -> tuple:
        """
        Predict if 429 error is likely
        
        Args:
            usage_data: Usage metrics
            error_data: Error metrics
        
        Returns:
            Tuple of (prediction, probability)
        """
        # Factors that contribute to 429 risk
        current_usage = usage_data.get('current_usage', 0)
        max_limit = usage_data.get('max_limit', 1000)
        usage_ratio = current_usage / max_limit if max_limit > 0 else 0
        
        recent_429s = error_data.get('recent_429_count', 0)
        error_rate = error_data.get('error_rate', 0)
        
        # Calculate 429 probability
        probability = (
            usage_ratio * 0.6 +
            min(recent_429s / 10, 1.0) * 0.3 +
            min(error_rate, 1.0) * 0.1
        )
        
        prediction = probability >= self._429_threshold
        
        return prediction, probability
    
    def _generate_recommendations(self, risk_level: RiskLevel, prediction_429: bool) -> List[str]:
        """
        Generate risk mitigation recommendations
        
        Args:
            risk_level: Current risk level
            prediction_429: Whether 429 is predicted
        
        Returns:
            List of recommendations
        """
        recommendations = self._mitigation_strategies.get(risk_level.value, []).copy()
        
        if prediction_429:
            recommendations.insert(0, "IMMEDIATE ACTION: Reduce request rate to avoid 429 errors")
        
        return recommendations
    
    def generate_risk_report(self, time_window: Optional[float] = None) -> RiskReport:
        """
        Generate comprehensive risk report
        
        Args:
            time_window: Time window for report (seconds)
        
        Returns:
            Risk report
        """
        # Filter assessments by time window
        if time_window:
            cutoff_time = time.time() - time_window
            assessments = [a for a in self._risk_history if a.timestamp >= cutoff_time]
        else:
            assessments = self._risk_history.copy()
        
        if not assessments:
            return RiskReport(
                report_id=f"report_{int(time.time())}",
                timestamp=time.time(),
                assessments=[],
                overall_risk_level=RiskLevel.LOW,
                summary="No risk data available",
                mitigation_strategies=[]
            )
        
        # Calculate overall risk level
        avg_risk_score = sum(a.risk_score for a in assessments) / len(assessments)
        overall_risk_level = self._determine_risk_level(avg_risk_score)
        
        # Count 429 predictions
        recent_429_count = sum(1 for a in assessments if a.prediction_429)
        
        # Generate summary
        summary = (
            f"Risk analysis over {len(assessments)} assessments. "
            f"Overall risk level: {overall_risk_level.value}. "
            f"Average risk score: {avg_risk_score:.2f}. "
            f"429 risk predictions: {recent_429_count}/{len(assessments)}."
        )
        
        # Compile mitigation strategies
        all_strategies = set()
        for assessment in assessments:
            all_strategies.update(assessment.recommendations)
        
        return RiskReport(
            report_id=f"report_{int(time.time())}",
            timestamp=time.time(),
            assessments=assessments,
            overall_risk_level=overall_risk_level,
            summary=summary,
            mitigation_strategies=list(all_strategies)
        )
    
    def get_risk_history(self, limit: int = 100) -> List[RiskAssessment]:
        """
        Get risk assessment history
        
        Args:
            limit: Maximum number of entries to return
        
        Returns:
            Risk assessment history
        """
        return self._risk_history[-limit:]
    
    def get_risk_statistics(self) -> Dict[str, Any]:
        """Get risk statistics"""
        if not self._risk_history:
            return {
                'total_assessments': 0,
                'average_risk_score': 0.0,
                'risk_level_distribution': {},
                '429_prediction_rate': 0.0
            }
        
        total = len(self._risk_history)
        avg_score = sum(a.risk_score for a in self._risk_history) / total
        _429_count = sum(1 for a in self._risk_history if a.prediction_429)
        
        # Risk level distribution
        distribution = {}
        for assessment in self._risk_history:
            level = assessment.risk_level.value
            distribution[level] = distribution.get(level, 0) + 1
        
        return {
            'total_assessments': total,
            'average_risk_score': avg_score,
            'risk_level_distribution': distribution,
            '429_prediction_rate': _429_count / total
        }
    
    def set_mitigation_strategy(self, risk_level: str, strategies: List[str]) -> None:
        """
        Set mitigation strategies for a risk level
        
        Args:
            risk_level: Risk level
            strategies: List of strategies
        """
        self._mitigation_strategies[risk_level] = strategies
        logger.debug(f"Set mitigation strategies for '{risk_level}': {strategies}")
    
    def set_429_threshold(self, threshold: float) -> None:
        """
        Set 429 prediction threshold
        
        Args:
            threshold: Threshold value (0-1)
        """
        self._429_threshold = max(0.0, min(1.0, threshold))
        logger.debug(f"Set 429 prediction threshold: {threshold}")
    
    def get_mitigation_strategies(self, risk_level: RiskLevel) -> List[str]:
        """
        Get mitigation strategies for a risk level
        
        Args:
            risk_level: Risk level
        
        Returns:
            List of strategies
        """
        return self._mitigation_strategies.get(risk_level.value, [])
