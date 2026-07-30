"""
User Plugin Setting Schemas for SRO App V2
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
import enum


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


class UserPluginSettingBase(BaseModel):
    """Base user plugin setting schema"""
    plugin_type: PluginType = Field(..., description="Plugin type")
    is_enabled: bool = Field(default=True, description="Whether this plugin is enabled")
    is_default: bool = Field(default=False, description="Whether this is the default plugin")
    provider: ProviderType = Field(default=ProviderType.GEMINI, description="LLM provider")
    model: str = Field(default="gemini-2.5-flash-lite", description="Model name")
    base_url: Optional[str] = Field(None, description="Base URL for the provider API")
    extra_config: Optional[Dict[str, Any]] = Field(default=None, description="Additional configuration")


class UserPluginSettingCreate(UserPluginSettingBase):
    """Schema for creating user plugin settings"""
    api_key: Optional[str] = Field(None, description="API key (will be encrypted)")


class UserPluginSettingUpdate(BaseModel):
    """Schema for updating user plugin settings"""
    is_enabled: Optional[bool] = Field(None, description="Whether this plugin is enabled")
    is_default: Optional[bool] = Field(None, description="Whether this is the default plugin")
    provider: Optional[ProviderType] = Field(None, description="LLM provider")
    model: Optional[str] = Field(None, description="Model name")
    api_key: Optional[str] = Field(None, description="API key (will be encrypted)")
    base_url: Optional[str] = Field(None, description="Base URL for the provider API")
    extra_config: Optional[Dict[str, Any]] = Field(None, description="Additional configuration")


class UserPluginSettingResponse(UserPluginSettingBase):
    """Schema for user plugin setting response"""
    user_id: str
    model: str
    base_url: Optional[str]
    extra_config: Optional[Dict[str, Any]]
    created_at: str
    updated_at: Optional[str]
    
    class Config:
        from_attributes = True


class UserPluginSettingListResponse(BaseModel):
    """Schema for listing user plugin settings"""
    items: list[UserPluginSettingResponse]
    total: int


class OnboardingSubmit(BaseModel):
    """Schema for onboarding submission"""
    persona: str = Field(..., description="User's persona (teacher, researcher, both)")
    enabled_plugins: list[PluginType] = Field(..., description="Plugins to enable")
    default_provider: ProviderType = Field(default=ProviderType.GEMINI, description="Default LLM provider")
