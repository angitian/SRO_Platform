"""
User Plugin Setting Model for SRO App V2

Stores per-user plugin configurations including provider selection,
model choice, API keys, and enable/disable settings.
"""

from sqlalchemy import Column, String, Boolean, ForeignKey, Index, CheckConstraint, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy import JSON
import enum

from .base import BaseModel


class ProviderType(str, enum.Enum):
    """LLM provider type enumeration"""
    OPENAI = "openai"
    OLLAMA = "ollama"
    CUSTOM = "custom"
    GEMINI = "gemini"


class PluginType(str, enum.Enum):
    """Plugin type enumeration"""
    KRU = "kru"
    PAPER = "paper"
    RESEARCH = "research"
    CUSTOM = "custom"


class UserPluginSetting(BaseModel):
    """User plugin setting model for per-user plugin configurations"""
    
    __tablename__ = "user_plugin_settings"
    
    # Composite primary key: user_id + plugin_type
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        primary_key=True,
        comment="User ID"
    )
    
    plugin_type = Column(
        Enum(PluginType),
        nullable=False,
        primary_key=True,
        comment="Plugin type (kru, paper, research, custom)"
    )
    
    # Enable/disable and defaults
    is_enabled = Column(
        Boolean,
        default=True,
        nullable=False,
        comment="Whether this plugin is enabled for the user"
    )
    
    is_default = Column(
        Boolean,
        default=False,
        nullable=False,
        comment="Whether this is the default plugin for the user"
    )
    
    # Provider configuration
    provider = Column(
        Enum(ProviderType),
        nullable=False,
        default=ProviderType.GEMINI,
        comment="LLM provider (openai, ollama, custom, gemini)"
    )
    
    model = Column(
        String(100),
        nullable=False,
        default="gemini-2.5-flash-lite",
        comment="Model name to use for extraction"
    )
    
    # API configuration (encrypted)
    api_key_encrypted = Column(
        String(500),
        nullable=True,
        comment="Encrypted API key for the provider"
    )
    
    base_url = Column(
        String(500),
        nullable=True,
        comment="Base URL for the provider API (for custom endpoints)"
    )
    
    # Additional configuration
    extra_config = Column(
        JSON,
        nullable=True,
        default=dict,
        comment="Additional plugin-specific configuration"
    )
    
    # Relationships
    user = relationship(
        "User",
        back_populates="plugin_settings"
    )
    
    # Constraints and indexes
    __table_args__ = (
        CheckConstraint(
            'is_enabled IS NOT NULL',
            name='check_user_plugin_setting_enabled_not_null'
        ),
        CheckConstraint(
            'is_default IS NOT NULL',
            name='check_user_plugin_setting_default_not_null'
        ),
        Index('idx_user_plugin_setting_user_enabled', 'user_id', 'is_enabled'),
        Index('idx_user_plugin_setting_plugin_enabled', 'plugin_type', 'is_enabled'),
        Index('idx_user_plugin_setting_provider', 'provider'),
    )
    
    def __repr__(self):
        """String representation of the user plugin setting"""
        return f"<UserPluginSetting(user_id={self.user_id}, plugin={self.plugin_type}, provider={self.provider})>"
    
    def enable(self):
        """Enable the plugin for the user"""
        self.is_enabled = True
    
    def disable(self):
        """Disable the plugin for the user"""
        self.is_enabled = False
    
    def set_as_default(self):
        """Set this plugin as the user's default"""
        self.is_default = True
    
    def unset_default(self):
        """Remove default status"""
        self.is_default = False
    
    def update_provider(self, provider: ProviderType, model: str = None, api_key: str = None, base_url: str = None):
        """Update provider configuration"""
        self.provider = provider
        if model:
            self.model = model
        if api_key is not None:
            self.api_key_encrypted = api_key
        if base_url is not None:
            self.base_url = base_url
    
    def get_extra_config(self, key: str, default=None):
        """Get extra configuration value"""
        if not self.extra_config:
            return default
        return self.extra_config.get(key, default)
    
    def set_extra_config(self, key: str, value):
        """Set extra configuration value"""
        if not self.extra_config:
            self.extra_config = {}
        self.extra_config[key] = value
    
    def to_dict(self, include_sensitive=False):
        """Convert user plugin setting to dictionary"""
        data = super().to_dict()
        if not include_sensitive:
            # Remove sensitive data
            data.pop('api_key_encrypted', None)
        return data
