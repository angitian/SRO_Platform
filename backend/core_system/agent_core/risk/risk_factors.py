"""
Risk Factors for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Risk Factors
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.5.2: สร้าง Risk Analysis System
"""

from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)


class RiskFactors:
    """
    Risk Factors Manager
    
    Implements:
    - Usage risk analysis (40% weight)
    - Peak pattern analysis (30% weight)
    - Error rate analysis (20% weight)
    - Trend analysis (10% weight)
    """
    
    def __init__(self):
        # Factor weights
        self._weights = {
            'usage': 0.4,
            'peak': 0.3,
            'error': 0.2,
            'trend': 0.1
        }
        
        # Historical data storage
        self._usage_history: List[float] = []
        self._peak_history: List[float] = []
        self._error_history: List[float] = []
        
        # Thresholds
        self._thresholds = {
            'usage_high': 0.8,
            'usage_critical': 0.9,
            'peak_high': 0.7,
            'peak_critical': 0.85,
            'error_high': 0.1,
            'error_critical': 0.2
        }
        
        logger.info("RiskFactors initialized")
    
    def analyze_usage_risk(self, current_usage: float, max_limit: float) -> Dict[str, Any]:
        """
        Analyze usage risk (40% weight)
        
        Args:
            current_usage: Current usage value
            max_limit: Maximum allowed limit
        
        Returns:
            Usage risk analysis result
        """
        # Calculate usage ratio
        usage_ratio = current_usage / max_limit if max_limit > 0 else 0
        
        # Store in history
        self._usage_history.append(usage_ratio)
        if len(self._usage_history) > 100:
            self._usage_history.pop(0)
        
        # Calculate risk score based on usage
        if usage_ratio >= self._thresholds['usage_critical']:
            risk_score = 1.0
            risk_level = 'critical'
        elif usage_ratio >= self._thresholds['usage_high']:
            risk_score = 0.7 + (usage_ratio - self._thresholds['usage_high']) * 1.5
            risk_level = 'high'
        elif usage_ratio >= 0.5:
            risk_score = 0.4 + (usage_ratio - 0.5) * 1.0
            risk_level = 'medium'
        else:
            risk_score = usage_ratio * 0.8
            risk_level = 'low'
        
        return {
            'risk_score': min(1.0, risk_score),
            'risk_level': risk_level,
            'usage_ratio': usage_ratio,
            'current_usage': current_usage,
            'max_limit': max_limit,
            'weight': self._weights['usage']
        }
    
    def analyze_peak_pattern(self, current_usage: float, peak_history: List[float]) -> Dict[str, Any]:
        """
        Analyze peak pattern risk (30% weight)
        
        Args:
            current_usage: Current usage value
            peak_history: Historical peak values
        
        Returns:
            Peak pattern analysis result
        """
        # Store in history
        self._peak_history.append(current_usage)
        if len(self._peak_history) > 100:
            self._peak_history.pop(0)
        
        if not peak_history:
            return {
                'risk_score': 0.0,
                'risk_level': 'low',
                'current_usage': current_usage,
                'peak_usage': current_usage,
                'peak_ratio': 0.0,
                'weight': self._weights['peak']
            }
        
        # Calculate peak statistics
        avg_peak = sum(peak_history) / len(peak_history)
        max_peak = max(peak_history)
        
        # Calculate peak ratio
        peak_ratio = current_usage / max_peak if max_peak > 0 else 0
        
        # Calculate risk score
        if peak_ratio >= self._thresholds['peak_critical']:
            risk_score = 1.0
            risk_level = 'critical'
        elif peak_ratio >= self._thresholds['peak_high']:
            risk_score = 0.6 + (peak_ratio - self._thresholds['peak_high']) * 2.67
            risk_level = 'high'
        elif peak_ratio >= 0.8:
            risk_score = 0.3 + (peak_ratio - 0.8) * 1.5
            risk_level = 'medium'
        else:
            risk_score = peak_ratio * 0.375
            risk_level = 'low'
        
        return {
            'risk_score': min(1.0, risk_score),
            'risk_level': risk_level,
            'current_usage': current_usage,
            'peak_usage': max_peak,
            'avg_peak': avg_peak,
            'peak_ratio': peak_ratio,
            'weight': self._weights['peak']
        }
    
    def analyze_error_rate(
        self,
        total_requests: int,
        error_count: int,
        recent_429_count: int = 0
    ) -> Dict[str, Any]:
        """
        Analyze error rate risk (20% weight)
        
        Args:
            total_requests: Total number of requests
            error_count: Total error count
            recent_429_count: Recent 429 error count
        
        Returns:
            Error rate analysis result
        """
        # Calculate error rate
        error_rate = error_count / total_requests if total_requests > 0 else 0
        
        # Store in history
        self._error_history.append(error_rate)
        if len(self._error_history) > 100:
            self._error_history.pop(0)
        
        # Calculate risk score based on error rate
        if error_rate >= self._thresholds['error_critical']:
            risk_score = 1.0
            risk_level = 'critical'
        elif error_rate >= self._thresholds['error_high']:
            risk_score = 0.6 + (error_rate - self._thresholds['error_high']) * 2.0
            risk_level = 'high'
        elif error_rate >= 0.05:
            risk_score = 0.3 + (error_rate - 0.05) * 6.0
            risk_level = 'medium'
        else:
            risk_score = error_rate * 6.0
            risk_level = 'low'
        
        # Adjust for recent 429 errors
        if recent_429_count > 0:
            _429_adjustment = min(recent_429_count * 0.1, 0.3)
            risk_score = min(1.0, risk_score + _429_adjustment)
            if risk_score >= 0.8:
                risk_level = 'critical'
            elif risk_score >= 0.6:
                risk_level = 'high'
        
        return {
            'risk_score': risk_score,
            'risk_level': risk_level,
            'error_rate': error_rate,
            'error_count': error_count,
            'total_requests': total_requests,
            'recent_429_count': recent_429_count,
            'weight': self._weights['error']
        }
    
    def analyze_trend(self, history: List[float]) -> Dict[str, Any]:
        """
        Analyze trend risk (10% weight)
        
        Args:
            history: Historical values
        
        Returns:
            Trend analysis result
        """
        if len(history) < 2:
            return {
                'risk_score': 0.0,
                'risk_level': 'low',
                'trend': 'stable',
                'growth_rate': 0.0,
                'weight': self._weights['trend']
            }
        
        # Calculate growth rate
        recent_avg = sum(history[-10:]) / min(10, len(history))
        older_avg = sum(history[:-10]) / max(1, len(history) - 10)
        growth_rate = (recent_avg - older_avg) / older_avg if older_avg > 0 else 0
        
        # Determine trend
        if growth_rate > 0.2:
            trend = 'rapidly_increasing'
            risk_score = 1.0
            risk_level = 'critical'
        elif growth_rate > 0.1:
            trend = 'increasing'
            risk_score = 0.7 + (growth_rate - 0.1) * 3.0
            risk_level = 'high'
        elif growth_rate > 0.05:
            trend = 'gradually_increasing'
            risk_score = 0.4 + (growth_rate - 0.05) * 6.0
            risk_level = 'medium'
        elif growth_rate < -0.1:
            trend = 'decreasing'
            risk_score = 0.0
            risk_level = 'low'
        else:
            trend = 'stable'
            risk_score = 0.2
            risk_level = 'low'
        
        return {
            'risk_score': min(1.0, risk_score),
            'risk_level': risk_level,
            'trend': trend,
            'growth_rate': growth_rate,
            'recent_avg': recent_avg,
            'older_avg': older_avg,
            'weight': self._weights['trend']
        }
    
    def calculate_composite_risk(
        self,
        usage_data: Dict[str, Any],
        peak_data: Dict[str, Any],
        error_data: Dict[str, Any],
        trend_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Calculate composite risk score from all factors
        
        Args:
            usage_data: Usage risk data
            peak_data: Peak pattern data
            error_data: Error rate data
            trend_data: Trend data
        
        Returns:
            Composite risk result
        """
        # Weighted sum
        composite_score = (
            usage_data.get('risk_score', 0) * self._weights['usage'] +
            peak_data.get('risk_score', 0) * self._weights['peak'] +
            error_data.get('risk_score', 0) * self._weights['error'] +
            trend_data.get('risk_score', 0) * self._weights['trend']
        )
        
        # Determine overall risk level
        if composite_score >= 0.8:
            risk_level = 'critical'
        elif composite_score >= 0.6:
            risk_level = 'high'
        elif composite_score >= 0.4:
            risk_level = 'medium'
        else:
            risk_level = 'low'
        
        return {
            'composite_score': composite_score,
            'risk_level': risk_level,
            'factors': {
                'usage': usage_data,
                'peak': peak_data,
                'error': error_data,
                'trend': trend_data
            }
        }
    
    def set_factor_weight(self, factor: str, weight: float) -> None:
        """
        Set weight for a risk factor
        
        Args:
            factor: Factor name
            weight: Weight value (0-1)
        """
        self._weights[factor] = max(0.0, min(1.0, weight))
        logger.debug(f"Set weight for factor '{factor}': {weight}")
    
    def set_threshold(self, threshold_name: str, value: float) -> None:
        """
        Set threshold value
        
        Args:
            threshold_name: Threshold name
            value: Threshold value
        """
        self._thresholds[threshold_name] = value
        logger.debug(f"Set threshold '{threshold_name}': {value}")
    
    def get_factor_weights(self) -> Dict[str, float]:
        """Get all factor weights"""
        return self._weights.copy()
    
    def get_thresholds(self) -> Dict[str, float]:
        """Get all thresholds"""
        return self._thresholds.copy()
