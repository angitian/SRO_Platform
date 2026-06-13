"""
Plugin Models for SRO App V2

Reference: docs/DATABASE_DOCUMENTATION.md#migration-guidelines
Reference: docs/DATABASE_DOCUMENTATION.md#schema-documentation
"""

from sqlalchemy import Column, String, Text, DateTime, Boolean, Integer, Float, JSON, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from app.config.database import Base


class Plugin(Base):
    """Plugin model for storing plugin metadata"""
    __tablename__ = "plugins"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plugin_id = Column(String(255), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False, index=True)
    version = Column(String(50), nullable=False)
    description = Column(Text)
    author = Column(String(255), nullable=False)
    plugin_type = Column(String(50), nullable=False, index=True)
    
    # Plugin metadata
    dependencies = Column(JSON, default=list)
    config_schema = Column(JSON, default=dict)
    supported_formats = Column(JSON, default=list)
    min_system_version = Column(String(50), default="2.0.0")
    
    # Status and tracking
    is_active = Column(Boolean, default=False, index=True)
    is_enabled = Column(Boolean, default=True)
    status = Column(String(20), default="inactive", index=True)
    
    # File information
    file_path = Column(String(500))
    file_hash = Column(String(64))
    file_size = Column(Integer)
    
    # Execution statistics
    execution_count = Column(Integer, default=0)
    total_execution_time = Column(Float, default=0.0)
    average_execution_time = Column(Float, default=0.0)
    last_execution_at = Column(DateTime(timezone=True))
    
    # Error tracking
    last_error = Column(Text)
    error_count = Column(Integer, default=0)
    
    # Timestamps
    installed_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    configurations = relationship("PluginConfiguration", back_populates="plugin", cascade="all, delete-orphan")
    dependencies_map = relationship("PluginDependency", foreign_keys="PluginDependency.dependent_id", back_populates="dependent")
    dependents = relationship("PluginDependency", foreign_keys="PluginDependency.dependency_id", back_populates="dependency")
    status_history = relationship("PluginStatusHistory", back_populates="plugin", cascade="all, delete-orphan")
    execution_logs = relationship("PluginExecutionLog", back_populates="plugin", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Plugin(id={self.plugin_id}, name={self.name}, version={self.version})>"


class PluginConfiguration(Base):
    """Plugin configuration model"""
    __tablename__ = "plugin_configs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plugin_id = Column(UUID(as_uuid=True), ForeignKey("plugins.id"), nullable=False)
    
    # Configuration data
    config_key = Column(String(255), nullable=False)
    config_value = Column(JSON)
    config_type = Column(String(50), default="string")  # string, int, float, bool, json
    
    # Validation
    is_required = Column(Boolean, default=False)
    default_value = Column(JSON)
    validation_rules = Column(JSON)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    plugin = relationship("Plugin", back_populates="configurations")
    
    def __repr__(self):
        return f"<PluginConfiguration(plugin_id={self.plugin_id}, key={self.config_key})>"


class PluginDependency(Base):
    """Plugin dependency mapping model"""
    __tablename__ = "plugin_dependencies"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    dependent_id = Column(UUID(as_uuid=True), ForeignKey("plugins.id"), nullable=False)
    dependency_id = Column(UUID(as_uuid=True), ForeignKey("plugins.id"), nullable=False)
    
    # Dependency requirements
    min_version = Column(String(50))
    max_version = Column(String(50))
    is_required = Column(Boolean, default=True)
    
    # Status
    is_satisfied = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    dependent = relationship("Plugin", foreign_keys=[dependent_id], back_populates="dependencies_map")
    dependency = relationship("Plugin", foreign_keys=[dependency_id], back_populates="dependents")
    
    def __repr__(self):
        return f"<PluginDependency(dependent={self.dependent_id}, dependency={self.dependency_id})>"


class PluginStatusHistory(Base):
    """Plugin status history model"""
    __tablename__ = "plugin_status_history"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plugin_id = Column(UUID(as_uuid=True), ForeignKey("plugins.id"), nullable=False)
    
    # Status information
    old_status = Column(String(20))
    new_status = Column(String(20), nullable=False)
    reason = Column(Text)
    
    # Additional data
    metadata = Column(JSON)
    
    # Timestamps
    changed_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    plugin = relationship("Plugin", back_populates="status_history")
    
    def __repr__(self):
        return f"<PluginStatusHistory(plugin_id={self.plugin_id}, status={self.new_status})>"


class PluginExecutionLog(Base):
    """Plugin execution log model"""
    __tablename__ = "plugin_execution_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plugin_id = Column(UUID(as_uuid=True), ForeignKey("plugins.id"), nullable=False)
    
    # Execution information
    execution_id = Column(String(255), unique=True, nullable=False, index=True)
    input_data_hash = Column(String(64))
    input_data_size = Column(Integer)
    
    # Results
    success = Column(Boolean, nullable=False, index=True)
    result_data = Column(JSON)
    error_message = Column(Text)
    
    # Performance metrics
    execution_time = Column(Float)
    memory_usage = Column(Float)
    cpu_usage = Column(Float)
    
    # Additional metadata
    metadata = Column(JSON)
    
    # Timestamps
    started_at = Column(DateTime(timezone=True), nullable=False)
    completed_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    plugin = relationship("Plugin", back_populates="execution_logs")
    
    def __repr__(self):
        return f"<PluginExecutionLog(plugin_id={self.plugin_id}, execution_id={self.execution_id}, success={self.success})>"


class PluginMetrics(Base):
    """Plugin performance metrics model"""
    __tablename__ = "plugin_metrics"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plugin_id = Column(UUID(as_uuid=True), ForeignKey("plugins.id"), nullable=False)
    
    # Time period
    period_start = Column(DateTime(timezone=True), nullable=False)
    period_end = Column(DateTime(timezone=True), nullable=False)
    period_type = Column(String(20), default="hour")  # hour, day, week, month
    
    # Execution metrics
    total_executions = Column(Integer, default=0)
    successful_executions = Column(Integer, default=0)
    failed_executions = Column(Integer, default=0)
    
    # Performance metrics
    avg_execution_time = Column(Float, default=0.0)
    min_execution_time = Column(Float)
    max_execution_time = Column(Float)
    
    # Resource metrics
    avg_memory_usage = Column(Float, default=0.0)
    avg_cpu_usage = Column(Float, default=0.0)
    
    # Error metrics
    error_rate = Column(Float, default=0.0)
    most_common_error = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<PluginMetrics(plugin_id={self.plugin_id}, period={self.period_type}, executions={self.total_executions})>"


class PluginPermission(Base):
    """Plugin permission model for security"""
    __tablename__ = "plugin_permissions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plugin_id = Column(UUID(as_uuid=True), ForeignKey("plugins.id"), nullable=False)
    
    # Permission details
    permission_type = Column(String(100), nullable=False)  # file_read, file_write, network, etc.
    resource_path = Column(String(500))  # Specific resource path if applicable
    is_granted = Column(Boolean, default=False)
    
    # Constraints
    max_file_size = Column(Integer)  # For file permissions
    allowed_extensions = Column(JSON)  # For file permissions
    allowed_hosts = Column(JSON)  # For network permissions
    
    # Audit
    granted_by = Column(String(255))  # User who granted permission
    granted_at = Column(DateTime(timezone=True))
    reason = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<PluginPermission(plugin_id={self.plugin_id}, type={self.permission_type}, granted={self.is_granted})>"
