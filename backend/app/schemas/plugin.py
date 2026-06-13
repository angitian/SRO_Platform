"""
Plugin Schemas for SRO App V2

Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum


class PluginTypeSchema(str, Enum):
    """Plugin type schema"""
    SRO_EXTRACTOR = "sro_extractor"
    DOCUMENT_PROCESSOR = "document_processor"
    KRU_PLUGIN = "kru_plugin"
    PAPER_PLUGIN = "paper_plugin"
    UTILITY = "utility"


class PluginStatusSchema(str, Enum):
    """Plugin status schema"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"
    LOADING = "loading"
    DISABLED = "disabled"


# Base schemas
class PluginBase(BaseModel):
    """Base plugin schema"""
    name: str = Field(..., min_length=1, max_length=255)
    version: str = Field(..., min_length=1, max_length=50)
    description: Optional[str] = Field(None, max_length=1000)
    author: str = Field(..., min_length=1, max_length=255)
    plugin_type: PluginTypeSchema
    dependencies: List[str] = Field(default_factory=list)
    config_schema: Dict[str, Any] = Field(default_factory=dict)
    supported_formats: List[str] = Field(default_factory=list)
    min_system_version: str = Field(default="2.0.0", max_length=50)


class PluginCreate(PluginBase):
    """Plugin creation schema"""
    plugin_id: str = Field(..., min_length=1, max_length=255)
    file_path: Optional[str] = Field(None, max_length=500)
    file_hash: Optional[str] = Field(None, max_length=64)
    file_size: Optional[int] = Field(None, ge=0)


class PluginUpdate(BaseModel):
    """Plugin update schema"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    version: Optional[str] = Field(None, min_length=1, max_length=50)
    description: Optional[str] = Field(None, max_length=1000)
    author: Optional[str] = Field(None, min_length=1, max_length=255)
    plugin_type: Optional[PluginTypeSchema] = None
    dependencies: Optional[List[str]] = None
    config_schema: Optional[Dict[str, Any]] = None
    supported_formats: Optional[List[str]] = None
    min_system_version: Optional[str] = Field(None, max_length=50)
    file_path: Optional[str] = Field(None, max_length=500)
    file_hash: Optional[str] = Field(None, max_length=64)
    file_size: Optional[int] = Field(None, ge=0)
    is_enabled: Optional[bool] = None


class PluginResponse(BaseModel):
    """Plugin response schema"""
    success: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class PluginInfo(BaseModel):
    """Plugin information schema"""
    id: str
    plugin_id: str
    name: str
    version: str
    description: Optional[str]
    author: str
    plugin_type: str
    dependencies: List[str]
    config_schema: Dict[str, Any]
    supported_formats: List[str]
    min_system_version: str
    is_active: bool
    is_enabled: bool
    status: str
    file_path: Optional[str]
    execution_count: int
    total_execution_time: float
    average_execution_time: float
    last_execution_at: Optional[datetime]
    last_error: Optional[str]
    error_count: int
    installed_at: datetime
    updated_at: Optional[datetime]
    created_at: datetime


class PluginListResponse(BaseModel):
    """Plugin list response schema"""
    success: bool
    data: Dict[str, Any]
    error: Optional[str] = None


# Configuration schemas
class PluginConfigurationBase(BaseModel):
    """Base plugin configuration schema"""
    config_key: str = Field(..., min_length=1, max_length=255)
    config_value: Optional[Dict[str, Any]] = None
    config_type: str = Field(default="string", regex="^(string|int|float|bool|json)$")
    is_required: bool = Field(default=False)
    default_value: Optional[Dict[str, Any]] = None
    validation_rules: Optional[Dict[str, Any]] = None


class PluginConfigurationCreate(PluginConfigurationBase):
    """Plugin configuration creation schema"""
    plugin_id: str = Field(..., min_length=1, max_length=255)


class PluginConfigurationUpdate(BaseModel):
    """Plugin configuration update schema"""
    config_value: Optional[Dict[str, Any]] = None
    config_type: Optional[str] = Field(None, regex="^(string|int|float|bool|json)$")
    is_required: Optional[bool] = None
    default_value: Optional[Dict[str, Any]] = None
    validation_rules: Optional[Dict[str, Any]] = None


class PluginConfigurationInfo(BaseModel):
    """Plugin configuration info schema"""
    id: str
    plugin_id: str
    config_key: str
    config_value: Optional[Dict[str, Any]]
    config_type: str
    is_required: bool
    default_value: Optional[Dict[str, Any]]
    validation_rules: Optional[Dict[str, Any]]
    created_at: datetime
    updated_at: Optional[datetime]


# Execution schemas
class PluginExecutionRequest(BaseModel):
    """Plugin execution request schema"""
    plugin_id: str = Field(..., min_length=1, max_length=255)
    data: Dict[str, Any] = Field(..., description="Input data for plugin")
    execution_id: str = Field(..., min_length=1, max_length=255)
    input_data_hash: Optional[str] = Field(None, max_length=64)
    input_data_size: Optional[int] = Field(None, ge=0)
    timeout: Optional[float] = Field(None, gt=0, description="Execution timeout in seconds")


class PluginExecutionResponse(BaseModel):
    """Plugin execution response schema"""
    success: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    execution_time: Optional[float] = None
    execution_id: str


# Metrics schemas
class PluginMetricsInfo(BaseModel):
    """Plugin metrics info schema"""
    period_start: datetime
    period_end: datetime
    period_type: str
    total_executions: int
    successful_executions: int
    failed_executions: int
    avg_execution_time: float
    min_execution_time: Optional[float]
    max_execution_time: Optional[float]
    avg_memory_usage: float
    avg_cpu_usage: float
    error_rate: float
    most_common_error: Optional[str]


class PluginMetricsResponse(BaseModel):
    """Plugin metrics response schema"""
    success: bool
    data: Dict[str, Any]
    error: Optional[str] = None


# Status history schemas
class PluginStatusHistoryInfo(BaseModel):
    """Plugin status history info schema"""
    old_status: Optional[str]
    new_status: str
    reason: Optional[str]
    metadata: Optional[Dict[str, Any]]
    changed_at: datetime


class PluginStatusHistoryResponse(BaseModel):
    """Plugin status history response schema"""
    success: bool
    data: Dict[str, Any]
    error: Optional[str] = None


# Dependency schemas
class PluginDependencyCreate(BaseModel):
    """Plugin dependency creation schema"""
    dependent_id: str = Field(..., min_length=1, max_length=255)
    dependency_id: str = Field(..., min_length=1, max_length=255)
    min_version: Optional[str] = Field(None, max_length=50)
    max_version: Optional[str] = Field(None, max_length=50)
    is_required: bool = Field(default=True)


class PluginDependencyInfo(BaseModel):
    """Plugin dependency info schema"""
    id: str
    dependent_id: str
    dependency_id: str
    min_version: Optional[str]
    max_version: Optional[str]
    is_required: bool
    is_satisfied: bool
    created_at: datetime
    updated_at: Optional[datetime]


# Permission schemas
class PluginPermissionCreate(BaseModel):
    """Plugin permission creation schema"""
    plugin_id: str = Field(..., min_length=1, max_length=255)
    permission_type: str = Field(..., min_length=1, max_length=100)
    resource_path: Optional[str] = Field(None, max_length=500)
    is_granted: bool = Field(default=False)
    max_file_size: Optional[int] = Field(None, ge=0)
    allowed_extensions: Optional[List[str]] = None
    allowed_hosts: Optional[List[str]] = None
    reason: Optional[str] = Field(None, max_length=500)


class PluginPermissionInfo(BaseModel):
    """Plugin permission info schema"""
    id: str
    plugin_id: str
    permission_type: str
    resource_path: Optional[str]
    is_granted: bool
    max_file_size: Optional[int]
    allowed_extensions: Optional[List[str]]
    allowed_hosts: Optional[List[str]]
    granted_by: Optional[str]
    granted_at: Optional[datetime]
    reason: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]


# Registry schemas
class PluginRegistryInfo(BaseModel):
    """Plugin registry info schema"""
    plugin_id: str
    name: str
    version: str
    plugin_type: str
    author: str
    dependencies: List[str]
    config_schema: Dict[str, Any]
    supported_formats: List[str]
    min_system_version: str
    installed_at: datetime
    current_status: Optional[str]
    status_history: Optional[List[Dict[str, Any]]]


class PluginRegistryResponse(BaseModel):
    """Plugin registry response schema"""
    success: bool
    data: Dict[str, Any]
    error: Optional[str] = None


# Validation schemas
class PluginValidationRequest(BaseModel):
    """Plugin validation request schema"""
    plugin_path: str = Field(..., min_length=1, max_length=500)
    strict_mode: bool = Field(default=True)


class PluginValidationResponse(BaseModel):
    """Plugin validation response schema"""
    success: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


# Management schemas
class PluginManagementRequest(BaseModel):
    """Plugin management request schema"""
    action: str = Field(..., regex="^(enable|disable|reload|uninstall)$")
    plugin_id: str = Field(..., min_length=1, max_length=255)
    force: bool = Field(default=False)
    reason: Optional[str] = Field(None, max_length=500)


class PluginManagementResponse(BaseModel):
    """Plugin management response schema"""
    success: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


# Search schemas
class PluginSearchRequest(BaseModel):
    """Plugin search request schema"""
    query: Optional[str] = Field(None, min_length=1, max_length=255)
    plugin_type: Optional[PluginTypeSchema] = None
    status: Optional[PluginStatusSchema] = None
    author: Optional[str] = Field(None, min_length=1, max_length=255)
    tags: Optional[List[str]] = None
    skip: int = Field(default=0, ge=0)
    limit: int = Field(default=50, ge=1, le=100)
    sort_by: str = Field(default="name", regex="^(name|version|created_at|updated_at|execution_count)$")
    sort_order: str = Field(default="asc", regex="^(asc|desc)$")


class PluginSearchResponse(BaseModel):
    """Plugin search response schema"""
    success: bool
    data: Dict[str, Any]
    error: Optional[str] = None


# Batch operation schemas
class PluginBatchRequest(BaseModel):
    """Plugin batch operation request schema"""
    plugin_ids: List[str] = Field(..., min_items=1, max_items=50)
    action: str = Field(..., regex="^(enable|disable|delete|update)$")
    parameters: Optional[Dict[str, Any]] = None


class PluginBatchResponse(BaseModel):
    """Plugin batch operation response schema"""
    success: bool
    data: Dict[str, Any]
    error: Optional[str] = None


# Statistics schemas
class PluginStatisticsRequest(BaseModel):
    """Plugin statistics request schema"""
    period: str = Field(default="day", regex="^(hour|day|week|month)$")
    plugin_type: Optional[PluginTypeSchema] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None


class PluginStatisticsResponse(BaseModel):
    """Plugin statistics response schema"""
    success: bool
    data: Dict[str, Any]
    error: Optional[str] = None
