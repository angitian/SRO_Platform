"""
Calibration Engine for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Calibration Engine
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.4.3: สร้าง Confidence Scoring System
"""

import time
from typing import Dict, Any, List, Optional
import logging

logger = logging.getLogger(__name__)


class CalibrationEngine:
    """
    Calibration Engine for confidence scores
    
    Implements:
    - Confidence calibration
    - Bias correction
    - Performance tracking
    - Adaptive tuning
    """
    
    def __init__(self, engine_id: str):
        self._engine_id = engine_id
        
        # Calibration data
        self._calibration_data: Dict[str, List[Dict[str, Any]]] = {}
        
        # Performance tracking
        self._performance_metrics = {
            'total_predictions': 0,
            'correct_predictions': 0,
            'accuracy': 0.0,
            'average_confidence': 0.0,
            'calibration_error': 0.0
        }
        
        # Bias tracking
        self._bias_history: List[float] = []
        
        # Adaptive tuning parameters
        self._tuning_params = {
            'learning_rate': 0.1,
            'smoothing_factor': 0.9,
            'min_samples': 10
        }
        
        logger.info(f"CalibrationEngine '{engine_id}' initialized")
    
    def get_engine_id(self) -> str:
        """Get engine ID"""
        return self._engine_id
    
    def add_prediction(
        self,
        model_id: str,
        predicted_confidence: float,
        actual_outcome: bool,
        context: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Add a prediction for calibration
        
        Args:
            model_id: Model identifier
            predicted_confidence: Predicted confidence score
            actual_outcome: Actual outcome (True/False)
            context: Optional context information
        """
        if model_id not in self._calibration_data:
            self._calibration_data[model_id] = []
        
        prediction_record = {
            'predicted_confidence': predicted_confidence,
            'actual_outcome': actual_outcome,
            'context': context or {},
            'timestamp': time.time()
        }
        
        self._calibration_data[model_id].append(prediction_record)
        
        # Update performance metrics
        self._update_performance(predicted_confidence, actual_outcome)
        
        # Update bias
        self._update_bias(predicted_confidence, actual_outcome)
        
        logger.debug(f"Added prediction for model '{model_id}': confidence={predicted_confidence}, outcome={actual_outcome}")
    
    def calibrate_confidence(self, model_id: str, raw_confidence: float) -> float:
        """
        Calibrate a raw confidence score
        
        Args:
            model_id: Model identifier
            raw_confidence: Raw confidence score to calibrate
        
        Returns:
            Calibrated confidence score
        """
        if model_id not in self._calibration_data:
            return raw_confidence
        
        predictions = self._calibration_data[model_id]
        
        if len(predictions) < self._tuning_params['min_samples']:
            return raw_confidence
        
        # Calculate calibration factor
        calibration_factor = self._calculate_calibration_factor(model_id)
        
        # Apply calibration
        calibrated = raw_confidence * calibration_factor
        
        # Ensure within valid range
        calibrated = max(0.0, min(1.0, calibrated))
        
        return calibrated
    
    def _calculate_calibration_factor(self, model_id: str) -> float:
        """
        Calculate calibration factor for a model
        
        Args:
            model_id: Model identifier
        
        Returns:
            Calibration factor
        """
        predictions = self._calibration_data[model_id]
        
        # Calculate average predicted vs actual
        avg_predicted = sum(p['predicted_confidence'] for p in predictions) / len(predictions)
        avg_actual = sum(1.0 if p['actual_outcome'] else 0.0 for p in predictions) / len(predictions)
        
        if avg_predicted == 0:
            return 1.0
        
        # Calibration factor adjusts predicted to match actual
        calibration_factor = avg_actual / avg_predicted
        
        # Apply smoothing
        if self._bias_history:
            last_factor = self._bias_history[-1]
            calibration_factor = (
                self._tuning_params['smoothing_factor'] * last_factor +
                (1 - self._tuning_params['smoothing_factor']) * calibration_factor
            )
        
        return calibration_factor
    
    def _update_performance(self, predicted_confidence: float, actual_outcome: bool) -> None:
        """
        Update performance metrics
        
        Args:
            predicted_confidence: Predicted confidence
            actual_outcome: Actual outcome
        """
        self._performance_metrics['total_predictions'] += 1
        
        if actual_outcome:
            self._performance_metrics['correct_predictions'] += 1
        
        total = self._performance_metrics['total_predictions']
        self._performance_metrics['accuracy'] = (
            self._performance_metrics['correct_predictions'] / total
        )
        
        # Update average confidence
        current_avg = self._performance_metrics['average_confidence']
        new_avg = ((current_avg * (total - 1)) + predicted_confidence) / total
        self._performance_metrics['average_confidence'] = new_avg
    
    def _update_bias(self, predicted_confidence: float, actual_outcome: bool) -> None:
        """
        Update bias tracking
        
        Args:
            predicted_confidence: Predicted confidence
            actual_outcome: Actual outcome
        """
        actual_value = 1.0 if actual_outcome else 0.0
        bias = predicted_confidence - actual_value
        
        self._bias_history.append(bias)
        
        # Keep history manageable
        if len(self._bias_history) > 1000:
            self._bias_history.pop(0)
    
    def correct_bias(self, model_id: str, confidence: float) -> float:
        """
        Correct bias in confidence score
        
        Args:
            model_id: Model identifier
            confidence: Confidence score to correct
        
        Returns:
            Bias-corrected confidence score
        """
        if model_id not in self._calibration_data:
            return confidence
        
        predictions = self._calibration_data[model_id]
        
        if len(predictions) < self._tuning_params['min_samples']:
            return confidence
        
        # Calculate average bias
        avg_bias = sum(self._bias_history) / len(self._bias_history)
        
        # Apply bias correction
        corrected = confidence - avg_bias
        
        # Ensure within valid range
        corrected = max(0.0, min(1.0, corrected))
        
        return corrected
    
    def get_model_performance(self, model_id: str) -> Dict[str, Any]:
        """
        Get performance metrics for a specific model
        
        Args:
            model_id: Model identifier
        
        Returns:
            Performance metrics
        """
        if model_id not in self._calibration_data:
            return {
                'model_id': model_id,
                'total_predictions': 0,
                'accuracy': 0.0,
                'average_confidence': 0.0
            }
        
        predictions = self._calibration_data[model_id]
        
        correct = sum(1 for p in predictions if p['actual_outcome'])
        total = len(predictions)
        accuracy = correct / total if total > 0 else 0.0
        avg_confidence = sum(p['predicted_confidence'] for p in predictions) / total if total > 0 else 0.0
        
        return {
            'model_id': model_id,
            'total_predictions': total,
            'correct_predictions': correct,
            'accuracy': accuracy,
            'average_confidence': avg_confidence
        }
    
    def get_calibration_error(self, model_id: str) -> float:
        """
        Calculate calibration error for a model
        
        Args:
            model_id: Model identifier
        
        Returns:
            Calibration error
        """
        if model_id not in self._calibration_data:
            return 0.0
        
        predictions = self._calibration_data[model_id]
        
        if len(predictions) < self._tuning_params['min_samples']:
            return 0.0
        
        # Calculate Expected Calibration Error (ECE)
        bins = [(0.0, 0.2), (0.2, 0.4), (0.4, 0.6), (0.6, 0.8), (0.8, 1.0)]
        ece = 0.0
        
        for bin_start, bin_end in bins:
            bin_predictions = [
                p for p in predictions
                if bin_start <= p['predicted_confidence'] < bin_end
            ]
            
            if not bin_predictions:
                continue
            
            bin_avg_confidence = sum(p['predicted_confidence'] for p in bin_predictions) / len(bin_predictions)
            bin_accuracy = sum(1 for p in bin_predictions if p['actual_outcome']) / len(bin_predictions)
            bin_weight = len(bin_predictions) / len(predictions)
            
            ece += bin_weight * abs(bin_avg_confidence - bin_accuracy)
        
        return ece
    
    def adaptive_tune(self, model_id: str) -> Dict[str, Any]:
        """
        Perform adaptive tuning for a model
        
        Args:
            model_id: Model identifier
        
        Returns:
            Tuning results
        """
        if model_id not in self._calibration_data:
            return {
                'success': False,
                'error': 'No calibration data for model'
            }
        
        predictions = self._calibration_data[model_id]
        
        if len(predictions) < self._tuning_params['min_samples']:
            return {
                'success': False,
                'error': 'Insufficient data for tuning'
            }
        
        # Calculate current calibration factor
        current_factor = self._calculate_calibration_factor(model_id)
        
        # Calculate calibration error
        cal_error = self.get_calibration_error(model_id)
        
        # Adjust learning rate based on error
        if cal_error > 0.2:
            new_learning_rate = min(self._tuning_params['learning_rate'] * 1.5, 0.5)
        elif cal_error < 0.1:
            new_learning_rate = max(self._tuning_params['learning_rate'] * 0.5, 0.01)
        else:
            new_learning_rate = self._tuning_params['learning_rate']
        
        self._tuning_params['learning_rate'] = new_learning_rate
        
        logger.info(f"Adaptive tuning for model '{model_id}': learning_rate={new_learning_rate:.3f}")
        
        return {
            'success': True,
            'calibration_factor': current_factor,
            'calibration_error': cal_error,
            'new_learning_rate': new_learning_rate
        }
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get overall performance metrics"""
        return self._performance_metrics.copy()
    
    def get_bias_history(self, limit: int = 100) -> List[float]:
        """
        Get bias history
        
        Args:
            limit: Maximum number of entries to return
        
        Returns:
            Bias history
        """
        return self._bias_history[-limit:]
    
    def set_tuning_parameter(self, param: str, value: float) -> None:
        """
        Set tuning parameter
        
        Args:
            param: Parameter name
            value: Parameter value
        """
        if param in self._tuning_params:
            self._tuning_params[param] = value
            logger.debug(f"Set tuning parameter '{param}': {value}")
    
    def get_tuning_parameters(self) -> Dict[str, float]:
        """Get current tuning parameters"""
        return self._tuning_params.copy()
    
    def reset_model_data(self, model_id: str) -> bool:
        """
        Reset calibration data for a specific model
        
        Args:
            model_id: Model identifier
        
        Returns:
            True if data was reset
        """
        if model_id in self._calibration_data:
            del self._calibration_data[model_id]
            logger.info(f"Reset calibration data for model '{model_id}'")
            return True
        return False
