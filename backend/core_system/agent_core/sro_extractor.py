"""
Enhanced SRO Extractor for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Enhanced SRO Extractor
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.4.1: สร้าง Enhanced SRO Extraction
"""

import time
from typing import Dict, Any, Optional, List
import logging

logger = logging.getLogger(__name__)


class EnhancedSROExtractor:
    """
    Enhanced SRO Extractor with multi-model support
    
    Implements:
    - Multi-model support
    - Ensemble extraction methods
    - Confidence calibration
    - Quality assurance
    """
    
    def __init__(self, extractor_id: str, default_model: str = "gpt-4"):
        self._extractor_id = extractor_id
        self._default_model = default_model
        
        # Model registry
        self._models: Dict[str, Dict[str, Any]] = {}
        
        # Ensemble configuration
        self._ensemble_config = {
            'enabled': True,
            'method': 'weighted_average',
            'min_confidence': 0.7
        }
        
        # Calibration data
        self._calibration_data: Dict[str, List[float]] = {}
        
        # Quality metrics
        self._quality_metrics = {
            'total_extractions': 0,
            'successful_extractions': 0,
            'average_confidence': 0.0,
            'quality_score': 0.0
        }
        
        logger.info(f"EnhancedSROExtractor '{extractor_id}' initialized with default model '{default_model}'")
    
    def get_extractor_id(self) -> str:
        """Get extractor ID"""
        return self._extractor_id
    
    def register_model(self, model_id: str, model_config: Dict[str, Any]) -> None:
        """
        Register an extraction model
        
        Args:
            model_id: Model identifier
            model_config: Model configuration
        """
        self._models[model_id] = {
            'config': model_config,
            'performance': {
                'total_calls': 0,
                'successful_calls': 0,
                'average_confidence': 0.0
            }
        }
        
        logger.debug(f"Registered model '{model_id}' with extractor '{self._extractor_id}'")
    
    def unregister_model(self, model_id: str) -> bool:
        """
        Unregister a model
        
        Args:
            model_id: Model identifier
        
        Returns:
            True if model was unregistered
        """
        if model_id in self._models:
            del self._models[model_id]
            logger.debug(f"Unregistered model '{model_id}'")
            return True
        return False
    
    async def extract_sro(
        self,
        text: str,
        domain: str = "general",
        models: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Extract SROs from text
        
        Args:
            text: Input text
            domain: Domain for extraction
            models: Optional list of models to use
        
        Returns:
            Extraction result
        """
        start_time = time.time()
        
        # Select models
        if models:
            selected_models = [m for m in models if m in self._models]
        else:
            selected_models = [self._default_model] if self._default_model in self._models else list(self._models.keys())[:1]
        
        if not selected_models:
            selected_models = [self._default_model]
        
        # Extract using each model
        extraction_results = []
        for model_id in selected_models:
            result = await self._extract_with_model(text, domain, model_id)
            extraction_results.append(result)
        
        # Apply ensemble if enabled
        if self._ensemble_config['enabled'] and len(extraction_results) > 1:
            final_result = await self._ensemble_extraction(extraction_results)
        else:
            final_result = extraction_results[0] if extraction_results else {'sros': [], 'confidence': 0.0}
        
        # Calibrate confidence
        calibrated_result = self._calibrate_confidence(final_result)
        
        # Quality assurance
        qa_result = self._quality_assurance(calibrated_result)
        
        # Update metrics
        extraction_time = time.time() - start_time
        self._update_metrics(calibrated_result, qa_result, extraction_time)
        
        return {
            'sros': calibrated_result.get('sros', []),
            'confidence': calibrated_result.get('confidence', 0.0),
            'quality_score': qa_result.get('score', 0.0),
            'extraction_time': extraction_time,
            'models_used': selected_models,
            'domain': domain
        }
    
    async def _extract_with_model(self, text: str, domain: str, model_id: str) -> Dict[str, Any]:
        """
        Extract SROs using a specific model
        
        Args:
            text: Input text
            domain: Domain for extraction
            model_id: Model to use
        
        Returns:
            Extraction result
        """
        model_info = self._models.get(model_id)
        
        # Simulate extraction (in real implementation, would call actual model)
        sros = self._simulate_extraction(text, domain)
        
        confidence = 0.8
        
        # Update model performance
        if model_info:
            model_info['performance']['total_calls'] += 1
            model_info['performance']['successful_calls'] += 1
            model_info['performance']['average_confidence'] = (
                (model_info['performance']['average_confidence'] * (model_info['performance']['total_calls'] - 1) + confidence)
                / model_info['performance']['total_calls']
            )
        
        return {
            'model_id': model_id,
            'sros': sros,
            'confidence': confidence
        }
    
    def _simulate_extraction(self, text: str, domain: str) -> List[Dict[str, Any]]:
        """
        Simulate SRO extraction (placeholder)
        
        Args:
            text: Input text
            domain: Domain for extraction
        
        Returns:
            List of extracted SROs
        """
        # Simple simulation - extract sentences that look like SROs
        sentences = text.split('.')
        sros = []
        
        for i, sentence in enumerate(sentences):
            if len(sentence.strip()) > 10:
                sros.append({
                    'id': f"sro_{i}",
                    'text': sentence.strip(),
                    'type': 'learning_objective',
                    'confidence': 0.8
                })
        
        return sros
    
    async def _ensemble_extraction(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Apply ensemble extraction method
        
        Args:
            results: List of extraction results from different models
        
        Returns:
            Ensemble result
        """
        method = self._ensemble_config['method']
        
        if method == 'weighted_average':
            return self._weighted_average_ensemble(results)
        elif method == 'majority_vote':
            return self._majority_vote_ensemble(results)
        elif method == 'best_confidence':
            return self._best_confidence_ensemble(results)
        else:
            return self._weighted_average_ensemble(results)
    
    def _weighted_average_ensemble(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Weighted average ensemble"""
        # Collect all SROs with weights based on model confidence
        weighted_sros = {}
        
        for result in results:
            confidence = result.get('confidence', 0.5)
            sros = result.get('sros', [])
            
            for sro in sros:
                sro_id = sro.get('id')
                if sro_id not in weighted_sros:
                    weighted_sros[sro_id] = {
                        'sro': sro,
                        'total_weight': 0.0,
                        'count': 0
                    }
                
                weighted_sros[sro_id]['total_weight'] += confidence
                weighted_sros[sro_id]['count'] += 1
        
        # Calculate average confidence for each SRO
        final_sros = []
        for sro_id, data in weighted_sros.items():
            avg_confidence = data['total_weight'] / data['count'] if data['count'] > 0 else 0.0
            final_sros.append({
                **data['sro'],
                'confidence': avg_confidence
            })
        
        # Overall confidence
        overall_confidence = sum(r['confidence'] for r in results) / len(results) if results else 0.0
        
        return {
            'sros': final_sros,
            'confidence': overall_confidence,
            'ensemble_method': 'weighted_average'
        }
    
    def _majority_vote_ensemble(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Majority vote ensemble"""
        # Count occurrences of each SRO text
        sro_counts = {}
        
        for result in results:
            sros = result.get('sros', [])
            for sro in sros:
                text = sro.get('text', '')
                if text not in sro_counts:
                    sro_counts[text] = {
                        'count': 0,
                        'sro': sro,
                        'confidences': []
                    }
                sro_counts[text]['count'] += 1
                sro_counts[text]['confidences'].append(sro.get('confidence', 0.5))
        
        # Keep SROs that appear in majority
        threshold = len(results) // 2 + 1
        final_sros = []
        
        for text, data in sro_counts.items():
            if data['count'] >= threshold:
                avg_confidence = sum(data['confidences']) / len(data['confidences'])
                final_sros.append({
                    **data['sro'],
                    'confidence': avg_confidence
                })
        
        overall_confidence = sum(r['confidence'] for r in results) / len(results) if results else 0.0
        
        return {
            'sros': final_sros,
            'confidence': overall_confidence,
            'ensemble_method': 'majority_vote'
        }
    
    def _best_confidence_ensemble(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Best confidence ensemble"""
        # Select result with highest confidence
        best_result = max(results, key=lambda x: x.get('confidence', 0.0))
        
        return {
            'sros': best_result.get('sros', []),
            'confidence': best_result.get('confidence', 0.0),
            'ensemble_method': 'best_confidence'
        }
    
    def _calibrate_confidence(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Calibrate confidence scores
        
        Args:
            result: Extraction result
        
        Returns:
            Calibrated result
        """
        calibrated = result.copy()
        
        # Apply calibration based on historical data
        confidence = result.get('confidence', 0.0)
        
        # Simple calibration: adjust based on model performance
        if self._calibration_data:
            avg_calibration = sum(self._calibration_data.values()) / len(self._calibration_data)
            calibrated_confidence = confidence * avg_calibration
        else:
            calibrated_confidence = confidence
        
        calibrated['confidence'] = min(max(calibrated_confidence, 0.0), 1.0)
        
        return calibrated
    
    def add_calibration_point(self, model_id: str, calibration_factor: float) -> None:
        """
        Add calibration point for a model
        
        Args:
            model_id: Model identifier
            calibration_factor: Calibration factor
        """
        self._calibration_data[model_id] = calibration_factor
        logger.debug(f"Added calibration point for model '{model_id}': {calibration_factor}")
    
    def _quality_assurance(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Perform quality assurance on extraction result
        
        Args:
            result: Extraction result
        
        Returns:
            Quality assurance result
        """
        sros = result.get('sros', [])
        issues = []
        
        # Check for low confidence SROs
        low_confidence = [sro for sro in sros if sro.get('confidence', 0.0) < self._ensemble_config['min_confidence']]
        if low_confidence:
            issues.append(f"{len(low_confidence)} low-confidence SROs")
        
        # Check for duplicates
        sro_texts = [sro.get('text', '') for sro in sros]
        if len(sro_texts) != len(set(sro_texts)):
            issues.append("Duplicate SROs detected")
        
        # Calculate quality score
        quality_score = 1.0
        if issues:
            quality_score -= 0.1 * len(issues)
        
        return {
            'score': max(quality_score, 0.0),
            'issues': issues,
            'sro_count': len(sros),
            'average_confidence': sum(sro.get('confidence', 0.0) for sro in sros) / len(sros) if sros else 0.0
        }
    
    def _update_metrics(self, result: Dict[str, Any], qa_result: Dict[str, Any], extraction_time: float) -> None:
        """
        Update extraction metrics
        
        Args:
            result: Extraction result
            qa_result: Quality assurance result
            extraction_time: Time taken for extraction
        """
        self._quality_metrics['total_extractions'] += 1
        
        if qa_result['score'] >= 0.7:
            self._quality_metrics['successful_extractions'] += 1
        
        # Update average confidence
        confidence = result.get('confidence', 0.0)
        total = self._quality_metrics['total_extractions']
        current_avg = self._quality_metrics['average_confidence']
        new_avg = ((current_avg * (total - 1)) + confidence) / total
        self._quality_metrics['average_confidence'] = new_avg
        
        # Update quality score
        quality_score = qa_result['score']
        current_quality = self._quality_metrics['quality_score']
        new_quality = ((current_quality * (total - 1)) + quality_score) / total
        self._quality_metrics['quality_score'] = new_quality
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get extraction metrics"""
        return self._quality_metrics.copy()
    
    def configure_ensemble(self, enabled: bool, method: str, min_confidence: float) -> None:
        """
        Configure ensemble extraction
        
        Args:
            enabled: Enable ensemble
            method: Ensemble method
            min_confidence: Minimum confidence threshold
        """
        self._ensemble_config = {
            'enabled': enabled,
            'method': method,
            'min_confidence': min_confidence
        }
        logger.info(f"Updated ensemble config for extractor '{self._extractor_id}'")
