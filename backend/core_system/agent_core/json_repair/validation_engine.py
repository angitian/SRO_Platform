"""
Validation Engine for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Validation Engine
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.4.2: สร้าง JSON Repair System
"""

import json
from typing import Dict, Any, List, Optional
import logging

logger = logging.getLogger(__name__)


class ValidationEngine:
    """
    Validation Engine for JSON
    
    Implements:
    - Schema validation
    - Semantic validation
    - Consistency checking
    - Error reporting
    """
    
    def __init__(self, engine_id: str):
        self._engine_id = engine_id
        
        # Schema registry
        self._schemas: Dict[str, Dict[str, Any]] = {}
        
        # Validation rules
        self._validation_rules: Dict[str, List[callable]] = {}
        
        # Validation statistics
        self._validation_stats = {
            'total_validations': 0,
            'successful_validations': 0,
            'failed_validations': 0,
            'schema_errors': 0,
            'semantic_errors': 0,
            'consistency_errors': 0
        }
        
        logger.info(f"ValidationEngine '{engine_id}' initialized")
    
    def get_engine_id(self) -> str:
        """Get engine ID"""
        return self._engine_id
    
    def register_schema(self, schema_name: str, schema: Dict[str, Any]) -> None:
        """
        Register a validation schema
        
        Args:
            schema_name: Schema name
            schema: Schema definition
        """
        self._schemas[schema_name] = schema
        logger.debug(f"Registered schema '{schema_name}'")
    
    def unregister_schema(self, schema_name: str) -> bool:
        """
        Unregister a schema
        
        Args:
            schema_name: Schema name
        
        Returns:
            True if schema was unregistered
        """
        if schema_name in self._schemas:
            del self._schemas[schema_name]
            logger.debug(f"Unregistered schema '{schema_name}'")
            return True
        return False
    
    def validate_json(
        self,
        json_data: Any,
        schema_name: Optional[str] = None,
        semantic_validation: bool = True,
        consistency_check: bool = True
    ) -> Dict[str, Any]:
        """
        Validate JSON data
        
        Args:
            json_data: JSON data to validate
            schema_name: Optional schema to use
            semantic_validation: Enable semantic validation
            consistency_check: Enable consistency checking
        
        Returns:
            Validation result
        """
        self._validation_stats['total_validations'] += 1
        
        errors = []
        warnings = []
        
        # Basic JSON structure validation
        if not isinstance(json_data, (dict, list)):
            errors.append({
                'type': 'structure',
                'message': 'JSON data must be a dict or list'
            })
            return self._build_validation_result(False, errors, warnings)
        
        # Schema validation
        if schema_name:
            schema_errors = self._validate_schema(json_data, schema_name)
            errors.extend(schema_errors)
            self._validation_stats['schema_errors'] += len(schema_errors)
        
        # Semantic validation
        if semantic_validation:
            semantic_errors = self._validate_semantic(json_data)
            errors.extend(semantic_errors)
            warnings.extend(self._get_semantic_warnings(json_data))
            self._validation_stats['semantic_errors'] += len(semantic_errors)
        
        # Consistency checking
        if consistency_check:
            consistency_errors = self._check_consistency(json_data)
            errors.extend(consistency_errors)
            self._validation_stats['consistency_errors'] += len(consistency_errors)
        
        # Determine success
        is_valid = len(errors) == 0
        
        if is_valid:
            self._validation_stats['successful_validations'] += 1
        else:
            self._validation_stats['failed_validations'] += 1
        
        return self._build_validation_result(is_valid, errors, warnings)
    
    def _validate_schema(self, json_data: Any, schema_name: str) -> List[Dict[str, Any]]:
        """
        Validate against schema
        
        Args:
            json_data: JSON data to validate
            schema_name: Schema name
        
        Returns:
            List of schema errors
        """
        schema = self._schemas.get(schema_name)
        if not schema:
            return [{
                'type': 'schema',
                'message': f"Schema '{schema_name}' not found"
            }]
        
        errors = []
        
        # Simple schema validation (can be extended with jsonschema library)
        if isinstance(json_data, dict) and isinstance(schema, dict):
            # Check required fields
            required_fields = schema.get('required', [])
            for field in required_fields:
                if field not in json_data:
                    errors.append({
                        'type': 'schema',
                        'field': field,
                        'message': f"Required field '{field}' is missing"
                    })
            
            # Check field types
            properties = schema.get('properties', {})
            for field, field_schema in properties.items():
                if field in json_data:
                    expected_type = field_schema.get('type')
                    actual_value = json_data[field]
                    
                    if expected_type == 'string' and not isinstance(actual_value, str):
                        errors.append({
                            'type': 'schema',
                            'field': field,
                            'message': f"Field '{field}' should be string, got {type(actual_value).__name__}"
                        })
                    elif expected_type == 'number' and not isinstance(actual_value, (int, float)):
                        errors.append({
                            'type': 'schema',
                            'field': field,
                            'message': f"Field '{field}' should be number, got {type(actual_value).__name__}"
                        })
                    elif expected_type == 'boolean' and not isinstance(actual_value, bool):
                        errors.append({
                            'type': 'schema',
                            'field': field,
                            'message': f"Field '{field}' should be boolean, got {type(actual_value).__name__}"
                        })
                    elif expected_type == 'array' and not isinstance(actual_value, list):
                        errors.append({
                            'type': 'schema',
                            'field': field,
                            'message': f"Field '{field}' should be array, got {type(actual_value).__name__}"
                        })
        
        return errors
    
    def _validate_semantic(self, json_data: Any) -> List[Dict[str, Any]]:
        """
        Perform semantic validation
        
        Args:
            json_data: JSON data to validate
        
        Returns:
            List of semantic errors
        """
        errors = []
        
        if isinstance(json_data, dict):
            # Check for empty required fields
            for key, value in json_data.items():
                if value is None or value == '':
                    errors.append({
                        'type': 'semantic',
                        'field': key,
                        'message': f"Field '{key}' is empty or null"
                    })
            
            # Check for invalid data types in common fields
            if 'id' in json_data and not isinstance(json_data['id'], (str, int)):
                errors.append({
                    'type': 'semantic',
                    'field': 'id',
                    'message': "Field 'id' should be string or number"
                })
            
            if 'timestamp' in json_data and not isinstance(json_data['timestamp'], (str, int, float)):
                errors.append({
                    'type': 'semantic',
                    'field': 'timestamp',
                    'message': "Field 'timestamp' should be string or number"
                })
        
        elif isinstance(json_data, list):
            # Check array consistency
            if len(json_data) > 0:
                first_type = type(json_data[0])
                for i, item in enumerate(json_data):
                    if not isinstance(item, first_type):
                        errors.append({
                            'type': 'semantic',
                            'index': i,
                            'message': f"Array item {i} has inconsistent type"
                        })
        
        return errors
    
    def _get_semantic_warnings(self, json_data: Any) -> List[Dict[str, Any]]:
        """
        Get semantic warnings
        
        Args:
            json_data: JSON data to validate
        
        Returns:
            List of semantic warnings
        """
        warnings = []
        
        if isinstance(json_data, dict):
            # Check for potentially large strings
            for key, value in json_data.items():
                if isinstance(value, str) and len(value) > 1000:
                    warnings.append({
                        'type': 'semantic',
                        'field': key,
                        'message': f"Field '{key}' is unusually large ({len(value)} characters)",
                        'severity': 'warning'
                    })
        
        return warnings
    
    def _check_consistency(self, json_data: Any) -> List[Dict[str, Any]]:
        """
        Check consistency of JSON data
        
        Args:
            json_data: JSON data to check
        
        Returns:
            List of consistency errors
        """
        errors = []
        
        if isinstance(json_data, dict):
            # Check for duplicate keys (should not happen in proper JSON, but check anyway)
            # This is more for when parsing from other formats
            
            # Check for circular references (simplified check)
            def check_circular(data, visited=None, path=None):
                if visited is None:
                    visited = set()
                if path is None:
                    path = []
                
                data_id = id(data)
                if data_id in visited:
                    errors.append({
                        'type': 'consistency',
                        'path': ' -> '.join(path),
                        'message': 'Circular reference detected'
                    })
                    return
                
                visited.add(data_id)
                
                if isinstance(data, dict):
                    for key, value in data.items():
                        path.append(key)
                        check_circular(value, visited.copy(), path.copy())
                        path.pop()
                elif isinstance(data, list):
                    for i, item in enumerate(data):
                        path.append(f'[{i}]')
                        check_circular(item, visited.copy(), path.copy())
                        path.pop()
            
            check_circular(json_data)
        
        return errors
    
    def _build_validation_result(
        self,
        is_valid: bool,
        errors: List[Dict[str, Any]],
        warnings: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Build validation result
        
        Args:
            is_valid: Whether validation passed
            errors: List of errors
            warnings: List of warnings
        
        Returns:
            Validation result
        """
        return {
            'valid': is_valid,
            'errors': errors,
            'warnings': warnings,
            'error_count': len(errors),
            'warning_count': len(warnings)
        }
    
    def validate_json_string(self, json_string: str, schema_name: Optional[str] = None) -> Dict[str, Any]:
        """
        Validate JSON string
        
        Args:
            json_string: JSON string to validate
            schema_name: Optional schema to use
        
        Returns:
            Validation result
        """
        try:
            json_data = json.loads(json_string)
            return self.validate_json(json_data, schema_name)
        except json.JSONDecodeError as e:
            return {
                'valid': False,
                'errors': [{
                    'type': 'parse',
                    'message': f'Invalid JSON: {str(e)}'
                }],
                'warnings': [],
                'error_count': 1,
                'warning_count': 0
            }
    
    def get_validation_stats(self) -> Dict[str, Any]:
        """Get validation statistics"""
        total = self._validation_stats['total_validations']
        success_rate = (self._validation_stats['successful_validations'] / total * 100) if total > 0 else 0.0
        
        return {
            'total_validations': total,
            'successful_validations': self._validation_stats['successful_validations'],
            'failed_validations': self._validation_stats['failed_validations'],
            'success_rate': success_rate,
            'schema_errors': self._validation_stats['schema_errors'],
            'semantic_errors': self._validation_stats['semantic_errors'],
            'consistency_errors': self._validation_stats['consistency_errors']
        }
    
    def reset_stats(self) -> None:
        """Reset validation statistics"""
        self._validation_stats = {
            'total_validations': 0,
            'successful_validations': 0,
            'failed_validations': 0,
            'schema_errors': 0,
            'semantic_errors': 0,
            'consistency_errors': 0
        }
        logger.info(f"Reset validation stats for engine '{self._engine_id}'")
