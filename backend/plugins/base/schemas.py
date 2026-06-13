"""
Plugin Configuration Schemas for SRO App V2

Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timezone
from enum import Enum
import json
from pydantic import BaseModel, Field, validator

logger = logging.getLogger(__name__)


class PluginTypeSchema(str, Enum):
    """Plugin type enumeration for schemas"""
    SRO_EXTRACTOR = "sro_extractor"
    DOCUMENT_PROCESSOR = "document_processor"
    KNOWLEDGE_REASONER = "knowledge_reasoner"
    DATA_SOURCE = "data_source"
    VISUALIZATION = "visualization"
    UTILITY = "utility"
    ANALYTICS = "analytics"
    INTEGRATION = "integration"


class PluginStatusSchema(str, Enum):
    """Plugin status enumeration for schemas"""
    UNLOADED = "unloaded"
    LOADING = "loading"
    LOADED = "loaded"
    INITIALIZING = "initializing"
    ACTIVE = "active"
    PAUSED = "paused"
    STOPPING = "stopping"
    STOPPED = "stopped"
    ERROR = "error"
    DISABLED = "disabled"


class LogLevelSchema(str, Enum):
    """Log level enumeration"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class ConfigFormatSchema(str, Enum):
    """Configuration format enumeration"""
    YAML = "yaml"
    JSON = "json"
    TOML = "toml"


# Base Schemas
class BasePluginSchema(BaseModel):
    """Base plugin schema"""
    plugin_id: str = Field(..., description="Unique plugin identifier")
    name: str = Field(..., min_length=1, max_length=100, description="Plugin name")
    version: str = Field(..., regex=r'^\d+\.\d+\.\d+(?:-[a-zA-Z0-9]+)?$', description="Plugin version")
    description: str = Field(..., min_length=1, max_length=500, description="Plugin description")
    author: str = Field(..., min_length=1, max_length=100, description="Plugin author")
    email: Optional[str] = Field(None, regex=r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', description="Author email")
    license: str = Field(..., description="Plugin license")
    plugin_type: PluginTypeSchema = Field(..., description="Plugin type")
    tags: List[str] = Field(default_factory=list, description="Plugin tags")
    
    class Config:
        use_enum_values = True


class PluginMetadataSchema(BasePluginSchema):
    """Extended plugin metadata schema"""
    homepage: Optional[str] = Field(None, description="Plugin homepage URL")
    repository: Optional[str] = Field(None, description="Plugin repository URL")
    documentation: Optional[str] = Field(None, description="Plugin documentation URL")
    dependencies: Dict[str, str] = Field(default_factory=dict, description="Plugin dependencies")
    python_requires: str = Field(">=3.8", description="Python version requirement")
    sro_app_version: str = Field(">=2.0.0", description="SRO App version requirement")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    capabilities: List[str] = Field(default_factory=list, description="Plugin capabilities")


# Configuration Schemas
class PluginConfigFieldSchema(BaseModel):
    """Individual plugin configuration field schema"""
    name: str = Field(..., description="Field name")
    type: str = Field(..., description="Field type (string, integer, float, boolean, array, object)")
    default_value: Any = Field(None, description="Default value")
    required: bool = Field(False, description="Whether field is required")
    description: str = Field("", description="Field description")
    validation: Dict[str, Any] = Field(default_factory=dict, description="Validation rules")
    environment_variable: Optional[str] = Field(None, description="Environment variable name")
    
    @validator('type')
    def validate_type(cls, v):
        allowed_types = ['string', 'integer', 'float', 'boolean', 'array', 'object']
        if v not in allowed_types:
            raise ValueError(f"Type must be one of: {allowed_types}")
        return v


class PluginConfigSchema(BaseModel):
    """Plugin configuration schema"""
    plugin_id: str = Field(..., description="Plugin identifier")
    config_schema: Dict[str, PluginConfigFieldSchema] = Field(..., description="Configuration schema")
    default_values: Dict[str, Any] = Field(default_factory=dict, description="Default configuration values")
    required_fields: List[str] = Field(default_factory=list, description="Required configuration fields")
    validation_rules: Dict[str, Any] = Field(default_factory=dict, description="Validation rules")
    environment_variables: Dict[str, str] = Field(default_factory=dict, description="Environment variable mappings")


class GlobalConfigSchema(BaseModel):
    """Global configuration schema"""
    max_plugins: int = Field(50, ge=1, le=1000, description="Maximum number of plugins")
    plugin_timeout: float = Field(30.0, ge=1.0, le=300.0, description="Plugin timeout in seconds")
    health_check_interval: float = Field(30.0, ge=5.0, le=300.0, description="Health check interval in seconds")
    log_level: LogLevelSchema = Field(LogLevelSchema.INFO, description="Global log level")
    enable_metrics: bool = Field(True, description="Enable metrics collection")
    auto_discovery: bool = Field(True, description="Enable automatic plugin discovery")
    config_auto_reload: bool = Field(True, description="Enable automatic configuration reload")


class PluginTypeConfigSchema(BaseModel):
    """Plugin type-specific configuration schema"""
    sro_extractor: Dict[str, Any] = Field(default_factory=dict, description="SRO extractor configuration")
    document_processor: Dict[str, Any] = Field(default_factory=dict, description="Document processor configuration")
    knowledge_reasoner: Dict[str, Any] = Field(default_factory=dict, description="Knowledge reasoner configuration")
    data_source: Dict[str, Any] = Field(default_factory=dict, description="Data source configuration")
    visualization: Dict[str, Any] = Field(default_factory=dict, description="Visualization configuration")
    utility: Dict[str, Any] = Field(default_factory=dict, description="Utility configuration")
    analytics: Dict[str, Any] = Field(default_factory=dict, description="Analytics configuration")
    integration: Dict[str, Any] = Field(default_factory=dict, description="Integration configuration")


class EnvironmentConfigSchema(BaseModel):
    """Environment-specific configuration schema"""
    debug: bool = Field(False, description="Debug mode")
    log_level: LogLevelSchema = Field(LogLevelSchema.INFO, description="Environment log level")
    auto_reload: bool = Field(False, description="Enable auto-reload in this environment")
    max_plugins: Optional[int] = Field(None, ge=1, le=1000, description="Override max plugins for this environment")
    database_url: Optional[str] = Field(None, description="Database URL for this environment")
    redis_url: Optional[str] = Field(None, description="Redis URL for this environment")
    api_host: str = Field("localhost", description="API host")
    api_port: int = Field(8000, ge=1, le=65535, description="API port")


# Response Schemas
class PluginInfoSchema(BaseModel):
    """Plugin information response schema"""
    plugin_id: str = Field(..., description="Plugin identifier")
    name: str = Field(..., description="Plugin name")
    version: str = Field(..., description="Plugin version")
    description: str = Field(..., description="Plugin description")
    author: str = Field(..., description="Plugin author")
    license: str = Field(..., description="Plugin license")
    plugin_type: PluginTypeSchema = Field(..., description="Plugin type")
    status: PluginStatusSchema = Field(..., description="Plugin status")
    is_enabled: bool = Field(True, description="Whether plugin is enabled")
    auto_start: bool = Field(False, description="Whether plugin auto-starts")
    load_time: datetime = Field(..., description="Plugin load time")
    access_count: int = Field(0, ge=0, description="Number of times plugin was accessed")
    last_accessed: datetime = Field(..., description="Last access time")
    capabilities: List[str] = Field(default_factory=list, description="Plugin capabilities")
    dependencies: List[str] = Field(default_factory=list, description="Plugin dependencies")
    
    class Config:
        use_enum_values = True


class PluginHealthSchema(BaseModel):
    """Plugin health response schema"""
    plugin_id: str = Field(..., description="Plugin identifier")
    status: str = Field(..., description="Health status (healthy, degraded, unhealthy)")
    last_check: datetime = Field(..., description="Last health check time")
    response_time: float = Field(..., ge=0.0, description="Response time in seconds")
    error_count: int = Field(0, ge=0, description="Number of errors")
    last_error: Optional[str] = Field(None, description="Last error message")
    metrics: Dict[str, Any] = Field(default_factory=dict, description="Health metrics")


class PluginMetricsSchema(BaseModel):
    """Plugin metrics response schema"""
    total_plugins: int = Field(..., ge=0, description="Total number of plugins")
    active_plugins: int = Field(..., ge=0, description="Number of active plugins")
    failed_plugins: int = Field(..., ge=0, description="Number of failed plugins")
    total_executions: int = Field(..., ge=0, description="Total plugin executions")
    successful_executions: int = Field(..., ge=0, description="Successful plugin executions")
    failed_executions: int = Field(..., ge=0, description="Failed plugin executions")
    average_response_time: float = Field(..., ge=0.0, description="Average response time")
    memory_usage: Dict[str, float] = Field(default_factory=dict, description="Memory usage by plugin")
    cpu_usage: Dict[str, float] = Field(default_factory=dict, description="CPU usage by plugin")


class PluginExecutionResultSchema(BaseModel):
    """Plugin execution result schema"""
    plugin_id: str = Field(..., description="Plugin identifier")
    execution_id: str = Field(..., description="Execution identifier")
    success: bool = Field(..., description="Whether execution was successful")
    result: Optional[Dict[str, Any]] = Field(None, description="Execution result")
    error: Optional[str] = Field(None, description="Error message if failed")
    execution_time: float = Field(..., ge=0.0, description="Execution time in seconds")
    timestamp: datetime = Field(..., description="Execution timestamp")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Execution metadata")


# Error Schemas
class ErrorDetailSchema(BaseModel):
    """Error detail schema"""
    field: Optional[str] = Field(None, description="Field that caused the error")
    message: str = Field(..., description="Error message")
    code: Optional[str] = Field(None, description="Error code")


class PluginErrorSchema(BaseModel):
    """Plugin error response schema"""
    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    plugin_id: Optional[str] = Field(None, description="Plugin identifier if applicable")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    details: List[ErrorDetailSchema] = Field(default_factory=list, description="Error details")
    stack_trace: Optional[str] = Field(None, description="Stack trace for debugging")


class ValidationErrorSchema(BaseModel):
    """Validation error response schema"""
    error: str = Field("validation_error", description="Error type")
    message: str = Field("Configuration validation failed", description="Error message")
    validation_errors: List[ErrorDetailSchema] = Field(..., description="Validation error details")
    field: Optional[str] = Field(None, description="Field that failed validation")
    value: Optional[Any] = Field(None, description="Value that failed validation")


class ConfigErrorSchema(BaseModel):
    """Configuration error response schema"""
    error: str = Field("config_error", description="Error type")
    message: str = Field(..., description="Error message")
    config_key: Optional[str] = Field(None, description="Configuration key that caused error")
    source: Optional[str] = Field(None, description="Configuration source")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# Status Schemas
class PluginStatusResponseSchema(BaseModel):
    """Plugin status response schema"""
    plugin_id: str = Field(..., description="Plugin identifier")
    status: PluginStatusSchema = Field(..., description="Current plugin status")
    previous_status: Optional[PluginStatusSchema] = Field(None, description="Previous plugin status")
    status_changed_at: Optional[datetime] = Field(None, description="When status last changed")
    uptime: Optional[float] = Field(None, ge=0.0, description="Plugin uptime in seconds")
    last_activity: Optional[datetime] = Field(None, description="Last activity time")
    error_count: int = Field(0, ge=0, description="Number of errors encountered")
    last_error: Optional[str] = Field(None, description="Last error message")
    
    class Config:
        use_enum_values = True


class SystemStatusSchema(BaseModel):
    """System status response schema"""
    status: str = Field(..., description="Overall system status")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    environment: str = Field(..., description="Current environment")
    version: str = Field(..., description="System version")
    uptime: float = Field(..., ge=0.0, description="System uptime in seconds")
    plugin_manager_status: str = Field(..., description="Plugin manager status")
    total_plugins: int = Field(..., ge=0, description="Total plugins")
    active_plugins: int = Field(..., ge=0, description="Active plugins")
    failed_plugins: int = Field(..., ge=0, description="Failed plugins")
    memory_usage: float = Field(..., ge=0.0, description="Memory usage in MB")
    cpu_usage: float = Field(..., ge=0.0, le=100.0, description="CPU usage percentage")


# Registry Schemas
class RegistryEntrySchema(BaseModel):
    """Registry entry response schema"""
    plugin_id: str = Field(..., description="Plugin identifier")
    name: str = Field(..., description="Plugin name")
    version: str = Field(..., description="Plugin version")
    description: str = Field(..., description="Plugin description")
    author: str = Field(..., description="Plugin author")
    license: str = Field(..., description="Plugin license")
    plugin_type: PluginTypeSchema = Field(..., description="Plugin type")
    capabilities: List[str] = Field(default_factory=list, description="Plugin capabilities")
    dependencies: Dict[str, str] = Field(default_factory=dict, description="Plugin dependencies")
    tags: List[str] = Field(default_factory=list, description="Plugin tags")
    download_count: int = Field(0, ge=0, description="Download count")
    rating: float = Field(0.0, ge=0.0, le=5.0, description="Plugin rating")
    reviews_count: int = Field(0, ge=0, description="Number of reviews")
    is_verified: bool = Field(False, description="Whether plugin is verified")
    is_active: bool = Field(True, description="Whether plugin is active")
    registered_at: datetime = Field(..., description="Registration time")
    updated_at: datetime = Field(..., description="Last update time")
    
    class Config:
        use_enum_values = True


class CompatibilityInfoSchema(BaseModel):
    """Plugin compatibility information schema"""
    plugin_id: str = Field(..., description="Plugin identifier")
    sro_app_version: str = Field(..., description="Required SRO App version")
    python_version: str = Field(..., description="Required Python version")
    dependencies_compatible: bool = Field(..., description="Whether dependencies are compatible")
    conflicts: List[str] = Field(default_factory=list, description="Conflicting dependencies")
    warnings: List[str] = Field(default_factory=list, description="Compatibility warnings")
    is_compatible: bool = Field(..., description="Overall compatibility status")


# Message Schemas
class PluginMessageSchema(BaseModel):
    """Plugin message schema"""
    message_id: str = Field(..., description="Message identifier")
    sender: str = Field(..., description="Sender plugin ID")
    receiver: str = Field(..., description="Receiver plugin ID")
    message_type: str = Field(..., description="Message type")
    payload: Dict[str, Any] = Field(default_factory=dict, description="Message payload")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    priority: int = Field(0, ge=0, le=10, description="Message priority")
    requires_response: bool = Field(False, description="Whether message requires response")
    correlation_id: Optional[str] = Field(None, description="Correlation ID for related messages")


class MessageResponseSchema(BaseModel):
    """Message response schema"""
    message_id: str = Field(..., description="Original message ID")
    response_id: str = Field(..., description="Response identifier")
    success: bool = Field(..., description="Whether message was processed successfully")
    response_data: Optional[Dict[str, Any]] = Field(None, description="Response data")
    error: Optional[str] = Field(None, description="Error message if failed")
    processing_time: float = Field(..., ge=0.0, description="Processing time in seconds")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# Event Schemas
class PluginEventSchema(BaseModel):
    """Plugin event schema"""
    event_id: str = Field(..., description="Event identifier")
    event_type: str = Field(..., description="Event type")
    plugin_id: str = Field(..., description="Plugin ID that generated the event")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    data: Dict[str, Any] = Field(default_factory=dict, description="Event data")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Event metadata")


class EventSubscriptionSchema(BaseModel):
    """Event subscription schema"""
    subscription_id: str = Field(..., description="Subscription identifier")
    plugin_id: str = Field(..., description="Plugin ID that subscribes")
    event_types: List[str] = Field(..., description="Event types to subscribe to")
    filters: Dict[str, Any] = Field(default_factory=dict, description="Event filters")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    is_active: bool = Field(True, description="Whether subscription is active")


# Configuration Management Schemas
class ConfigChangeSchema(BaseModel):
    """Configuration change schema"""
    config_key: str = Field(..., description="Configuration key")
    old_value: Optional[Any] = Field(None, description="Previous value")
    new_value: Any = Field(..., description="New value")
    source: str = Field(..., description="Change source")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Change metadata")


class ConfigValidationRuleSchema(BaseModel):
    """Configuration validation rule schema"""
    field_path: str = Field(..., description="Field path to validate")
    rule_type: str = Field(..., description="Rule type (required, type, range, pattern, custom)")
    parameters: Dict[str, Any] = Field(..., description="Rule parameters")
    error_message: str = Field(..., description="Error message for validation failure")
    is_enabled: bool = Field(True, description="Whether rule is enabled")


class ConfigExportSchema(BaseModel):
    """Configuration export schema"""
    format: ConfigFormatSchema = Field(ConfigFormatSchema.YAML, description="Export format")
    scope: Optional[str] = Field(None, description="Configuration scope to export")
    include_secrets: bool = Field(False, description="Whether to include sensitive values")
    filter_keys: List[str] = Field(default_factory=list, description="Keys to filter out")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Export metadata")
    
    class Config:
        use_enum_values = True


# Utility Functions
def validate_plugin_config(config_data: Dict[str, Any], schema: PluginConfigSchema) -> Tuple[bool, List[str]]:
    """Validate plugin configuration against schema"""
    errors = []
    
    try:
        # Check required fields
        for field_name in schema.required_fields:
            if field_name not in config_data:
                errors.append(f"Required field '{field_name}' is missing")
        
        # Validate each field
        for field_name, field_schema in schema.config_schema.items():
            if field_name in config_data:
                value = config_data[field_name]
                
                # Type validation
                if not _validate_type(value, field_schema.type):
                    errors.append(f"Field '{field_name}' must be of type {field_schema.type}")
                
                # Custom validation
                if field_schema.validation:
                    if not _apply_validation_rules(value, field_schema.validation):
                        errors.append(f"Field '{field_name}' failed validation")
        
        return len(errors) == 0, errors
    
    except Exception as e:
        return False, [f"Validation error: {str(e)}"]


def _validate_type(value: Any, expected_type: str) -> bool:
    """Validate value type"""
    type_mapping = {
        'string': str,
        'integer': int,
        'float': (int, float),
        'boolean': bool,
        'array': list,
        'object': dict
    }
    
    expected_python_type = type_mapping.get(expected_type)
    if expected_python_type:
        return isinstance(value, expected_python_type)
    
    return True


def _apply_validation_rules(value: Any, rules: Dict[str, Any]) -> bool:
    """Apply validation rules to a value"""
    try:
        # Range validation
        if 'min' in rules and value < rules['min']:
            return False
        if 'max' in rules and value > rules['max']:
            return False
        
        # Pattern validation
        if 'pattern' in rules:
            import re
            if not re.match(rules['pattern'], str(value)):
                return False
        
        # Length validation
        if 'min_length' in rules and len(str(value)) < rules['min_length']:
            return False
        if 'max_length' in rules and len(str(value)) > rules['max_length']:
            return False
        
        # Enum validation
        if 'enum' in rules and value not in rules['enum']:
            return False
        
        return True
    
    except Exception:
        return False


# Schema Registry
class SchemaRegistry:
    """Registry for all plugin schemas"""
    
    def __init__(self):
        self.schemas = {
            'plugin_metadata': PluginMetadataSchema,
            'plugin_config': PluginConfigSchema,
            'global_config': GlobalConfigSchema,
            'plugin_type_config': PluginTypeConfigSchema,
            'environment_config': EnvironmentConfigSchema,
            'plugin_info': PluginInfoSchema,
            'plugin_health': PluginHealthSchema,
            'plugin_metrics': PluginMetricsSchema,
            'plugin_execution_result': PluginExecutionResultSchema,
            'plugin_error': PluginErrorSchema,
            'validation_error': ValidationErrorSchema,
            'config_error': ConfigErrorSchema,
            'plugin_status': PluginStatusResponseSchema,
            'system_status': SystemStatusSchema,
            'registry_entry': RegistryEntrySchema,
            'compatibility_info': CompatibilityInfoSchema,
            'plugin_message': PluginMessageSchema,
            'message_response': MessageResponseSchema,
            'plugin_event': PluginEventSchema,
            'event_subscription': EventSubscriptionSchema,
            'config_change': ConfigChangeSchema,
            'config_validation_rule': ConfigValidationRuleSchema,
            'config_export': ConfigExportSchema
        }
    
    def get_schema(self, schema_name: str):
        """Get schema by name"""
        return self.schemas.get(schema_name)
    
    def validate_data(self, schema_name: str, data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Validate data against schema"""
        schema = self.get_schema(schema_name)
        if not schema:
            return False, [f"Schema '{schema_name}' not found"]
        
        try:
            schema(**data)
            return True, []
        except Exception as e:
            return False, [str(e)]


# Global schema registry instance
schema_registry = SchemaRegistry()
