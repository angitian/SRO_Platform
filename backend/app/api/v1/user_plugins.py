"""
User Plugin Settings API for SRO App V2

Provides endpoints for managing per-user plugin configurations,
including provider selection, model choice, and API keys.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from typing import List

from app.api.deps import get_current_user, get_database_session
from app.models.user import User
from app.models.user_plugin_setting import UserPluginSetting, PluginType, ProviderType
from app.schemas.user_plugin_setting import (
    UserPluginSettingCreate,
    UserPluginSettingUpdate,
    UserPluginSettingResponse,
    UserPluginSettingListResponse,
    OnboardingSubmit,
)
from app.utils.encryption import encrypt_api_key, decrypt_api_key


router = APIRouter(prefix="/users/me/plugins", tags=["user-plugins"])


@router.get("", response_model=UserPluginSettingListResponse)
async def list_user_plugin_settings(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
):
    """
    List all plugin settings for the current user
    """
    result = await db.execute(
        select(UserPluginSetting).where(UserPluginSetting.user_id == current_user.id)
    )
    settings = result.scalars().all()
    
    # Decrypt API keys for response (if needed)
    settings_response = []
    for setting in settings:
        setting_dict = {
            "user_id": str(setting.user_id),
            "plugin_type": setting.plugin_type.value,
            "is_enabled": setting.is_enabled,
            "is_default": setting.is_default,
            "provider": setting.provider.value,
            "model": setting.model,
            "base_url": setting.base_url,
            "extra_config": setting.extra_config,
            "created_at": setting.created_at.isoformat() if setting.created_at else None,
            "updated_at": setting.updated_at.isoformat() if setting.updated_at else None,
        }
        settings_response.append(UserPluginSettingResponse(**setting_dict))
    
    return UserPluginSettingListResponse(
        items=settings_response,
        total=len(settings_response)
    )


@router.get("/{plugin_type}", response_model=UserPluginSettingResponse)
async def get_plugin_setting(
    plugin_type: PluginType,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
):
    """
    Get a specific plugin setting for the current user
    """
    result = await db.execute(
        select(UserPluginSetting).where(
            and_(
                UserPluginSetting.user_id == current_user.id,
                UserPluginSetting.plugin_type == plugin_type
            )
        )
    )
    setting = result.scalar_one_or_none()
    
    if not setting:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Plugin setting for {plugin_type} not found"
        )
    
    setting_dict = {
        "user_id": str(setting.user_id),
        "plugin_type": setting.plugin_type.value,
        "is_enabled": setting.is_enabled,
        "is_default": setting.is_default,
        "provider": setting.provider.value,
        "model": setting.model,
        "base_url": setting.base_url,
        "extra_config": setting.extra_config,
        "created_at": setting.created_at.isoformat() if setting.created_at else None,
        "updated_at": setting.updated_at.isoformat() if setting.updated_at else None,
    }
    
    return UserPluginSettingResponse(**setting_dict)


@router.put("/{plugin_type}", response_model=UserPluginSettingResponse)
async def update_plugin_setting(
    plugin_type: PluginType,
    setting_update: UserPluginSettingUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
):
    """
    Update a plugin setting for the current user
    """
    result = await db.execute(
        select(UserPluginSetting).where(
            and_(
                UserPluginSetting.user_id == current_user.id,
                UserPluginSetting.plugin_type == plugin_type
            )
        )
    )
    setting = result.scalar_one_or_none()
    
    if not setting:
        # Create new setting if it doesn't exist
        setting = UserPluginSetting(
            user_id=current_user.id,
            plugin_type=plugin_type.name,
            is_enabled=setting_update.is_enabled if setting_update.is_enabled is not None else True,
            is_default=setting_update.is_default if setting_update.is_default is not None else False,
            provider=setting_update.provider.name if setting_update.provider is not None else ProviderType.OLLAMA.name,
            model=setting_update.model if setting_update.model is not None else "llama3.2:3b",
            base_url=setting_update.base_url,
            extra_config=setting_update.extra_config,
        )
        
        if setting_update.api_key:
            setting.api_key_encrypted = encrypt_api_key(setting_update.api_key)
        
        db.add(setting)
    else:
        # Update existing setting
        if setting_update.is_enabled is not None:
            setting.is_enabled = setting_update.is_enabled
        if setting_update.is_default is not None:
            # If setting as default, unset default from other plugins
            if setting_update.is_default:
                await db.execute(
                    select(UserPluginSetting).where(
                        and_(
                            UserPluginSetting.user_id == current_user.id,
                            UserPluginSetting.is_default == True,
                            UserPluginSetting.plugin_type != plugin_type
                        )
                    )
                )
                other_defaults = result.scalars().all()
                for other in other_defaults:
                    other.is_default = False
        
        if setting_update.provider is not None:
            setting.provider = setting_update.provider.name
        if setting_update.model is not None:
            setting.model = setting_update.model
        if setting_update.api_key is not None:
            setting.api_key_encrypted = encrypt_api_key(setting_update.api_key)
        if setting_update.base_url is not None:
            setting.base_url = setting_update.base_url
        if setting_update.extra_config is not None:
            setting.extra_config = setting_update.extra_config
    
    await db.commit()
    await db.refresh(setting)
    
    setting_dict = {
        "user_id": str(setting.user_id),
        "plugin_type": setting.plugin_type.value,
        "is_enabled": setting.is_enabled,
        "is_default": setting.is_default,
        "provider": setting.provider.value,
        "model": setting.model,
        "base_url": setting.base_url,
        "extra_config": setting.extra_config,
        "created_at": setting.created_at.isoformat() if setting.created_at else None,
        "updated_at": setting.updated_at.isoformat() if setting.updated_at else None,
    }
    
    return UserPluginSettingResponse(**setting_dict)


@router.post("/onboarding", response_model=dict)
async def submit_onboarding(
    onboarding_data: OnboardingSubmit,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_database_session),
):
    """
    Submit onboarding data (persona and plugin selection)
    """
    # Update user persona and mark onboarding as complete
    current_user.persona = onboarding_data.persona
    current_user.onboarding_completed = True
    
    # Create/update plugin settings based on selection
    for plugin_type in onboarding_data.enabled_plugins:
        result = await db.execute(
            select(UserPluginSetting).where(
                and_(
                    UserPluginSetting.user_id == current_user.id,
                    UserPluginSetting.plugin_type == plugin_type
                )
            )
        )
        setting = result.scalar_one_or_none()
        
        if not setting:
            # Create new setting
            setting = UserPluginSetting(
                user_id=current_user.id,
                plugin_type=plugin_type.name,
                is_enabled=True,
                is_default=(plugin_type == onboarding_data.enabled_plugins[0]),  # First one is default
                provider=onboarding_data.default_provider.name,
                model="llama3.2:3b",
                base_url="http://host.docker.internal:11434" if onboarding_data.default_provider.name == "OLLAMA" else None,
            )
            db.add(setting)
        else:
            # Update existing setting
            setting.is_enabled = True
            setting.is_default = (plugin_type == onboarding_data.enabled_plugins[0])
            setting.provider = onboarding_data.default_provider.name
            if onboarding_data.default_provider.name == "OLLAMA":
                setting.base_url = "http://host.docker.internal:11434"
    
    await db.commit()
    
    return {
        "message": "Onboarding completed successfully",
        "persona": current_user.persona,
        "enabled_plugins": [p.value for p in onboarding_data.enabled_plugins]
    }
