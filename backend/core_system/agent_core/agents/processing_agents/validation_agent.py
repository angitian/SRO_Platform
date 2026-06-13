"""
Validation Processing Agent for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Validation Agent
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.2.3: สร้าง Processing Agents
"""

from typing import Dict, Any, Optional
import logging

from .base_processing_agent import BaseProcessingAgent

logger = logging.getLogger(__name__)


class ValidationAgent(BaseProcessingAgent):
    """
    Quality Validation Specialist Agent
    
    Implements:
    - Quality validation protocols
    - Consistency checking
    - Error detection
    - Compliance verification
    """
    
    def __init__(
        self,
        agent_id: str,
        validation_type: Optional[str] = None,
        domain_knowledge: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            agent_id=agent_id,
            processing_type="validation",
            domain_knowledge=domain_knowledge
        )
        
        self._validation_type = validation_type or "quality"
        
        # Add validation-specific domain knowledge
        self._domain_knowledge.update({
            'validation_types': ['quality', 'consistency', 'compliance', 'integrity'],
            'validation_rules': ['required_fields', 'data_types', 'value_ranges', 'formats'],
            'quality_metrics': ['completeness', 'accuracy', 'consistency', 'timeliness'],
            'severity_levels': ['critical', 'high', 'medium', 'low']
        })
        
        logger.info(f"ValidationAgent '{agent_id}' initialized with type '{validation_type}'")
    
    def _validate_input(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate validation input"""
        errors = []
        
        if 'data' not in data:
            errors.append("Missing 'data' field in input")
        
        if 'rules' not in data:
            errors.append("Missing 'rules' field in input")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors
        }
    
    async def _apply_algorithm(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Apply validation algorithm"""
        items = data.get('data', [])
        rules = data.get('rules', {})
        validation_type = data.get('validation_type', self._validation_type)
        
        # Validate items
        validation_results = self._validate_items(items, rules, validation_type)
        
        # Calculate overall quality score
        quality_score = self._calculate_quality_score(validation_results)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(validation_results)
        
        return {
            'validation_results': validation_results,
            'quality_score': quality_score,
            'recommendations': recommendations,
            'validation_type': validation_type,
            'total_items': len(items),
            'passed_items': len([r for r in validation_results if r['valid']]),
            'failed_items': len([r for r in validation_results if not r['valid']])
        }
    
    def _validate_items(self, items: list, rules: Dict[str, Any], validation_type: str) -> list:
        """
        Validate items against rules
        
        Args:
            items: Items to validate
            rules: Validation rules
            validation_type: Type of validation
        
        Returns:
            Validation results
        """
        results = []
        
        for i, item in enumerate(items):
            # Validate item
            item_errors = []
            
            # Check required fields
            required_fields = rules.get('required_fields', [])
            for field in required_fields:
                if isinstance(item, dict):
                    if field not in item or item[field] is None:
                        item_errors.append({
                            'field': field,
                            'error': f"Missing required field: {field}",
                            'severity': 'critical'
                        })
            
            # Check data types
            data_types = rules.get('data_types', {})
            for field, expected_type in data_types.items():
                if isinstance(item, dict) and field in item:
                    if not self._check_data_type(item[field], expected_type):
                        item_errors.append({
                            'field': field,
                            'error': f"Invalid data type for {field}: expected {expected_type}",
                            'severity': 'high'
                        })
            
            # Check value ranges
            value_ranges = rules.get('value_ranges', {})
            for field, range_config in value_ranges.items():
                if isinstance(item, dict) and field in item:
                    if not self._check_value_range(item[field], range_config):
                        item_errors.append({
                            'field': field,
                            'error': f"Value out of range for {field}",
                            'severity': 'medium'
                        })
            
            # Check formats
            formats = rules.get('formats', {})
            for field, format_pattern in formats.items():
                if isinstance(item, dict) and field in item:
                    if not self._check_format(item[field], format_pattern):
                        item_errors.append({
                            'field': field,
                            'error': f"Invalid format for {field}",
                            'severity': 'medium'
                        })
            
            result = {
                'item_index': i,
                'item': item,
                'valid': len(item_errors) == 0,
                'errors': item_errors,
                'error_count': len(item_errors)
            }
            
            results.append(result)
        
        return results
    
    def _check_data_type(self, value: Any, expected_type: str) -> bool:
        """
        Check if value matches expected data type
        
        Args:
            value: Value to check
            expected_type: Expected type
        
        Returns:
            True if type matches
        """
        type_mapping = {
            'str': str,
            'int': int,
            'float': float,
            'bool': bool,
            'list': list,
            'dict': dict
        }
        
        expected_python_type = type_mapping.get(expected_type)
        if expected_python_type:
            return isinstance(value, expected_python_type)
        
        return True  # Default to pass if type not recognized
    
    def _check_value_range(self, value: Any, range_config: Dict[str, Any]) -> bool:
        """
        Check if value is within allowed range
        
        Args:
            value: Value to check
            range_config: Range configuration
        
        Returns:
            True if value is in range
        """
        if not isinstance(value, (int, float)):
            return True  # Skip non-numeric values
        
        min_value = range_config.get('min')
        max_value = range_config.get('max')
        
        if min_value is not None and value < min_value:
            return False
        
        if max_value is not None and value > max_value:
            return False
        
        return True
    
    def _check_format(self, value: Any, format_pattern: str) -> bool:
        """
        Check if value matches format pattern
        
        Args:
            value: Value to check
            format_pattern: Format pattern
        
        Returns:
            True if format matches
        """
        if format_pattern == 'email':
            return '@' in str(value)
        elif format_pattern == 'url':
            return str(value).startswith(('http://', 'https://'))
        elif format_pattern == 'date':
            # Simple date check
            try:
                str(value)
                return True
            except Exception:
                return False
        
        return True  # Default to pass
    
    def _calculate_quality_score(self, validation_results: list) -> float:
        """
        Calculate overall quality score
        
        Args:
            validation_results: Validation results
        
        Returns:
            Quality score (0-1)
        """
        if not validation_results:
            return 1.0
        
        total_errors = sum(result['error_count'] for result in validation_results)
        total_items = len(validation_results)
        
        # Quality score based on error rate
        error_rate = total_errors / total_items if total_items > 0 else 0
        quality_score = 1.0 - error_rate
        
        return max(quality_score, 0.0)
    
    def _generate_recommendations(self, validation_results: list) -> list:
        """
        Generate recommendations based on validation results
        
        Args:
            validation_results: Validation results
        
        Returns:
            List of recommendations
        """
        recommendations = []
        
        # Count errors by severity
        severity_counts = {'critical': 0, 'high': 0, 'medium': 0, 'low': 0}
        
        for result in validation_results:
            for error in result['errors']:
                severity = error.get('severity', 'low')
                severity_counts[severity] += 1
        
        # Generate recommendations based on severity
        if severity_counts['critical'] > 0:
            recommendations.append({
                'priority': 'critical',
                'action': 'Fix critical errors immediately',
                'count': severity_counts['critical']
            })
        
        if severity_counts['high'] > 0:
            recommendations.append({
                'priority': 'high',
                'action': 'Address high-priority validation issues',
                'count': severity_counts['high']
            })
        
        if severity_counts['medium'] > 5:
            recommendations.append({
                'priority': 'medium',
                'action': 'Review and fix medium-severity issues',
                'count': severity_counts['medium']
            })
        
        return recommendations
    
    def _quality_assurance(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """Perform quality assurance on validation"""
        validation_results = result.get('validation_results', [])
        quality_score = result.get('quality_score', 0.0)
        
        issues = []
        
        # Check for low quality score
        if quality_score < 0.8:
            issues.append(f"Low quality score: {quality_score:.2f}")
        
        # Check for critical errors
        critical_errors = 0
        for result in validation_results:
            for error in result['errors']:
                if error.get('severity') == 'critical':
                    critical_errors += 1
        
        if critical_errors > 0:
            issues.append(f"{critical_errors} critical errors found")
        
        # Calculate QA score
        qa_score = 1.0
        if issues:
            qa_score -= 0.15 * len(issues)
        
        return {
            'score': max(qa_score, 0.0),
            'issues': issues,
            'quality_acceptable': quality_score >= 0.8,
            'critical_errors': critical_errors
        }
