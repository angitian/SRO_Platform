"""
Plugin Registry for SRO App V2

Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
from typing import Dict, List, Optional, Any, Set, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import hashlib
import re
from pathlib import Path
from packaging import version
import semver

from .plugin_interface import (
    BasePlugin, PluginType, PluginCapability, PluginMetadata, PluginValidationError
)

logger = logging.getLogger(__name__)


@dataclass
class RegistryEntry:
    """Plugin registry entry"""
    plugin_id: str
    name: str
    version: str
    description: str
    author: str
    license: str
    plugin_type: PluginType
    capabilities: Set[PluginCapability]
    dependencies: Dict[str, str]
    file_path: str
    checksum: str
    registered_at: datetime
    updated_at: datetime
    download_count: int = 0
    rating: float = 0.0
    reviews_count: int = 0
    is_verified: bool = False
    is_active: bool = True
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class CompatibilityInfo:
    """Plugin compatibility information"""
    plugin_id: str
    sro_app_version: str
    python_version: str
    dependencies_compatible: bool
    conflicts: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


@dataclass
class VersionInfo:
    """Plugin version information"""
    plugin_id: str
    version: str
    release_date: datetime
    changelog: str
    is_prerelease: bool
    is_latest: bool
    download_url: Optional[str] = None
    size_bytes: int = 0
    checksum: str = ""


@dataclass
class MarketplaceEntry:
    """Plugin marketplace entry"""
    plugin_id: str
    name: str
    description: str
    author: str
    version: str
    plugin_type: PluginType
    tags: List[str]
    download_count: int
    rating: float
    price: float = 0.0
    is_free: bool = True
    license: str = ""
    homepage: Optional[str] = None
    repository: Optional[str] = None
    documentation: Optional[str] = None
    screenshots: List[str] = field(default_factory=list)
    last_updated: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class PluginRegistry:
    """Central plugin registry system"""
    
    def __init__(
        self,
        registry_file: str = "plugins/registry.json",
        backup_registry: bool = True,
        auto_save: bool = True,
        validation_strict: bool = True
    ):
        self.registry_file = Path(registry_file)
        self.backup_registry = backup_registry
        self.auto_save = auto_save
        self.validation_strict = validation_strict
        
        # Registry storage
        self.registry: Dict[str, RegistryEntry] = {}
        self.versions: Dict[str, List[VersionInfo]] = {}
        self.compatibility_cache: Dict[str, CompatibilityInfo] = {}
        self.marketplace_plugins: Dict[str, MarketplaceEntry] = {}
        
        # Configuration
        self.current_sro_app_version = "2.0.0"
        self.current_python_version = "3.8+"
        self.supported_licenses = {
            "MIT", "Apache-2.0", "BSD-3-Clause", "GPL-3.0", "LGPL-3.0"
        }
        
        # Load existing registry
        self._load_registry()
        
        logger.info("Initialized PluginRegistry")
    
    async def register_plugin(
        self,
        plugin: BasePlugin,
        file_path: str,
        force_update: bool = False
    ) -> bool:
        """Register a plugin in the registry"""
        try:
            metadata = plugin.get_metadata()
            plugin_id = self._generate_plugin_id(metadata.name, metadata.version)
            
            # Validate plugin
            if self.validation_strict:
                await self._validate_plugin_for_registry(plugin, metadata)
            
            # Check if plugin already exists
            if plugin_id in self.registry and not force_update:
                logger.warning(f"Plugin {plugin_id} already registered")
                return False
            
            # Calculate checksum
            checksum = await self._calculate_file_checksum(file_path)
            
            # Create registry entry
            entry = RegistryEntry(
                plugin_id=plugin_id,
                name=metadata.name,
                version=metadata.version,
                description=metadata.description,
                author=metadata.author,
                license=metadata.license,
                plugin_type=metadata.plugin_type,
                capabilities=metadata.capabilities,
                dependencies=metadata.dependencies,
                file_path=file_path,
                checksum=checksum,
                registered_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
                tags=metadata.tags,
                metadata={
                    "email": metadata.email,
                    "homepage": metadata.homepage,
                    "repository": metadata.repository,
                    "documentation": metadata.documentation,
                    "python_requires": metadata.python_requires,
                    "sro_app_version": metadata.sro_app_version
                }
            )
            
            # Add to registry
            self.registry[plugin_id] = entry
            
            # Add version info
            version_info = VersionInfo(
                plugin_id=plugin_id,
                version=metadata.version,
                release_date=datetime.now(timezone.utc),
                changelog="Initial release",
                is_prerelease=self._is_prerelease(metadata.version),
                is_latest=True,
                checksum=checksum
            )
            
            if plugin_id not in self.versions:
                self.versions[plugin_id] = []
            
            # Mark previous versions as not latest
            for version_entry in self.versions[plugin_id]:
                version_entry.is_latest = False
            
            self.versions[plugin_id].append(version_info)
            
            # Sort versions by semantic version
            self.versions[plugin_id].sort(
                key=lambda x: semver.VersionInfo.parse(x.version),
                reverse=True
            )
            
            # Save registry
            if self.auto_save:
                await self._save_registry()
            
            logger.info(f"Registered plugin: {plugin_id}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to register plugin: {e}")
            return False
    
    async def unregister_plugin(self, plugin_id: str) -> bool:
        """Unregister a plugin from the registry"""
        try:
            if plugin_id not in self.registry:
                logger.warning(f"Plugin {plugin_id} not found in registry")
                return False
            
            # Remove from registry
            del self.registry[plugin_id]
            
            # Remove version info
            if plugin_id in self.versions:
                del self.versions[plugin_id]
            
            # Remove from compatibility cache
            if plugin_id in self.compatibility_cache:
                del self.compatibility_cache[plugin_id]
            
            # Save registry
            if self.auto_save:
                await self._save_registry()
            
            logger.info(f"Unregistered plugin: {plugin_id}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to unregister plugin {plugin_id}: {e}")
            return False
    
    async def update_plugin(
        self,
        plugin_id: str,
        plugin: BasePlugin,
        file_path: str
    ) -> bool:
        """Update an existing plugin in the registry"""
        try:
            if plugin_id not in self.registry:
                logger.warning(f"Plugin {plugin_id} not found in registry")
                return False
            
            metadata = plugin.get_metadata()
            
            # Validate plugin
            if self.validation_strict:
                await self._validate_plugin_for_registry(plugin, metadata)
            
            # Check version
            old_entry = self.registry[plugin_id]
            if not self._is_newer_version(metadata.version, old_entry.version):
                logger.warning(f"New version {metadata.version} is not newer than current {old_entry.version}")
                return False
            
            # Calculate checksum
            checksum = await self._calculate_file_checksum(file_path)
            
            # Update registry entry
            old_entry.version = metadata.version
            old_entry.description = metadata.description
            old_entry.file_path = file_path
            old_entry.checksum = checksum
            old_entry.updated_at = datetime.now(timezone.utc)
            old_entry.dependencies = metadata.dependencies
            old_entry.capabilities = metadata.capabilities
            old_entry.tags = metadata.tags
            
            # Add new version info
            version_info = VersionInfo(
                plugin_id=plugin_id,
                version=metadata.version,
                release_date=datetime.now(timezone.utc),
                changelog="Updated version",
                is_prerelease=self._is_prerelease(metadata.version),
                is_latest=True,
                checksum=checksum
            )
            
            # Mark previous versions as not latest
            for version_entry in self.versions[plugin_id]:
                version_entry.is_latest = False
            
            self.versions[plugin_id].append(version_info)
            
            # Sort versions
            self.versions[plugin_id].sort(
                key=lambda x: semver.VersionInfo.parse(x.version),
                reverse=True
            )
            
            # Clear compatibility cache
            if plugin_id in self.compatibility_cache:
                del self.compatibility_cache[plugin_id]
            
            # Save registry
            if self.auto_save:
                await self._save_registry()
            
            logger.info(f"Updated plugin: {plugin_id}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to update plugin {plugin_id}: {e}")
            return False
    
    async def get_plugin(self, plugin_id: str) -> Optional[RegistryEntry]:
        """Get plugin information from registry"""
        return self.registry.get(plugin_id)
    
    async def get_plugins_by_type(self, plugin_type: PluginType) -> List[RegistryEntry]:
        """Get all plugins of a specific type"""
        return [
            entry for entry in self.registry.values()
            if entry.plugin_type == plugin_type and entry.is_active
        ]
    
    async def get_plugins_by_capability(self, capability: PluginCapability) -> List[RegistryEntry]:
        """Get all plugins with a specific capability"""
        return [
            entry for entry in self.registry.values()
            if capability in entry.capabilities and entry.is_active
        ]
    
    async def search_plugins(
        self,
        query: str = "",
        plugin_type: Optional[PluginType] = None,
        capability: Optional[PluginCapability] = None,
        tags: Optional[List[str]] = None,
        author: Optional[str] = None,
        min_rating: float = 0.0
    ) -> List[RegistryEntry]:
        """Search plugins with various filters"""
        results = []
        
        try:
            for entry in self.registry.values():
                if not entry.is_active:
                    continue
                
                # Text search
                if query:
                    search_text = f"{entry.name} {entry.description}".lower()
                    if query.lower() not in search_text:
                        continue
                
                # Type filter
                if plugin_type and entry.plugin_type != plugin_type:
                    continue
                
                # Capability filter
                if capability and capability not in entry.capabilities:
                    continue
                
                # Tags filter
                if tags and not any(tag in entry.tags for tag in tags):
                    continue
                
                # Author filter
                if author and author.lower() not in entry.author.lower():
                    continue
                
                # Rating filter
                if entry.rating < min_rating:
                    continue
                
                results.append(entry)
            
            # Sort by relevance (download count, rating)
            results.sort(key=lambda x: (x.download_count, x.rating), reverse=True)
            
            return results
        
        except Exception as e:
            logger.error(f"Error searching plugins: {e}")
            return []
    
    async def check_compatibility(self, plugin_id: str) -> CompatibilityInfo:
        """Check plugin compatibility with current system"""
        try:
            # Check cache first
            if plugin_id in self.compatibility_cache:
                return self.compatibility_cache[plugin_id]
            
            if plugin_id not in self.registry:
                raise ValueError(f"Plugin {plugin_id} not found in registry")
            
            entry = self.registry[plugin_id]
            
            # Check SRO app version compatibility
            self._check_version_compatibility(
                entry.metadata.get("sro_app_version", ">=2.0.0"),
                self.current_sro_app_version
            )
            
            # Check Python version compatibility
            self._check_version_compatibility(
                entry.metadata.get("python_requires", ">=3.8"),
                self.current_python_version
            )
            
            # Check dependencies
            dependencies_compatible = True
            conflicts = []
            warnings = []
            
            for dep_name, dep_version in entry.dependencies.items():
                if dep_name in self.registry:
                    dep_entry = self.registry[dep_name]
                    if not self._check_version_compatibility(dep_version, dep_entry.version):
                        dependencies_compatible = False
                        conflicts.append(f"Dependency {dep_name} version mismatch")
                else:
                    warnings.append(f"Dependency {dep_name} not found in registry")
            
            # Check license
            if entry.license not in self.supported_licenses:
                warnings.append(f"License {entry.license} may not be fully supported")
            
            compatibility_info = CompatibilityInfo(
                plugin_id=plugin_id,
                sro_app_version=entry.metadata.get("sro_app_version", ">=2.0.0"),
                python_version=entry.metadata.get("python_requires", ">=3.8"),
                dependencies_compatible=dependencies_compatible,
                conflicts=conflicts,
                warnings=warnings
            )
            
            # Cache result
            self.compatibility_cache[plugin_id] = compatibility_info
            
            return compatibility_info
        
        except Exception as e:
            logger.error(f"Error checking compatibility for {plugin_id}: {e}")
            raise
    
    async def get_plugin_versions(self, plugin_id: str) -> List[VersionInfo]:
        """Get all versions of a plugin"""
        return self.versions.get(plugin_id, [])
    
    async def get_latest_version(self, plugin_id: str) -> Optional[VersionInfo]:
        """Get the latest version of a plugin"""
        versions = self.versions.get(plugin_id, [])
        return next((v for v in versions if v.is_latest), None)
    
    async def validate_configuration(self, plugin_id: str, config: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Validate plugin configuration against schema"""
        try:
            if plugin_id not in self.registry:
                return False, ["Plugin not found in registry"]
            
            entry = self.registry[plugin_id]
            
            # This would integrate with the actual plugin's configuration validation
            # For now, return basic validation
            errors = []
            
            if not isinstance(config, dict):
                errors.append("Configuration must be a dictionary")
            
            return len(errors) == 0, errors
        
        except Exception as e:
            logger.error(f"Error validating configuration for {plugin_id}: {e}")
            return False, [f"Validation error: {str(e)}"]
    
    async def add_to_marketplace(self, plugin_id: str, marketplace_entry: MarketplaceEntry) -> bool:
        """Add plugin to marketplace"""
        try:
            if plugin_id not in self.registry:
                logger.error(f"Plugin {plugin_id} not found in registry")
                return False
            
            self.marketplace_plugins[plugin_id] = marketplace_entry
            
            # Save registry
            if self.auto_save:
                await self._save_registry()
            
            logger.info(f"Added plugin {plugin_id} to marketplace")
            return True
        
        except Exception as e:
            logger.error(f"Failed to add plugin {plugin_id} to marketplace: {e}")
            return False
    
    async def get_marketplace_plugins(
        self,
        category: Optional[PluginType] = None,
        featured_only: bool = False,
        free_only: bool = False
    ) -> List[MarketplaceEntry]:
        """Get marketplace plugins with filters"""
        results = []
        
        try:
            for entry in self.marketplace_plugins.values():
                # Category filter
                if category and entry.plugin_type != category:
                    continue
                
                # Featured filter
                if featured_only and not entry.metadata.get("featured", False):
                    continue
                
                # Free filter
                if free_only and not entry.is_free:
                    continue
                
                results.append(entry)
            
            # Sort by rating and download count
            results.sort(key=lambda x: (x.rating, x.download_count), reverse=True)
            
            return results
        
        except Exception as e:
            logger.error(f"Error getting marketplace plugins: {e}")
            return []
    
    async def get_registry_statistics(self) -> Dict[str, Any]:
        """Get registry statistics"""
        try:
            total_plugins = len(self.registry)
            active_plugins = sum(1 for entry in self.registry.values() if entry.is_active)
            
            # Count by type
            type_counts = {}
            for entry in self.registry.values():
                type_name = entry.plugin_type.value
                type_counts[type_name] = type_counts.get(type_name, 0) + 1
            
            # Count by capability
            capability_counts = {}
            for entry in self.registry.values():
                for capability in entry.capabilities:
                    cap_name = capability.value
                    capability_counts[cap_name] = capability_counts.get(cap_name, 0) + 1
            
            # Version statistics
            total_versions = sum(len(versions) for versions in self.versions.values())
            
            # Marketplace statistics
            marketplace_count = len(self.marketplace_plugins)
            free_plugins = sum(1 for entry in self.marketplace_plugins.values() if entry.is_free)
            
            return {
                "total_plugins": total_plugins,
                "active_plugins": active_plugins,
                "inactive_plugins": total_plugins - active_plugins,
                "total_versions": total_versions,
                "marketplace_plugins": marketplace_count,
                "free_marketplace_plugins": free_plugins,
                "paid_marketplace_plugins": marketplace_count - free_plugins,
                "plugins_by_type": type_counts,
                "plugins_by_capability": capability_counts,
                "registry_file": str(self.registry_file),
                "last_updated": max((entry.updated_at for entry in self.registry.values()), default=datetime.now(timezone.utc)).isoformat()
            }
        
        except Exception as e:
            logger.error(f"Error getting registry statistics: {e}")
            return {}
    
    async def export_registry(self, file_path: str) -> bool:
        """Export registry to file"""
        try:
            export_data = {
                "registry": {
                    plugin_id: {
                        "name": entry.name,
                        "version": entry.version,
                        "description": entry.description,
                        "author": entry.author,
                        "license": entry.license,
                        "plugin_type": entry.plugin_type.value,
                        "capabilities": [cap.value for cap in entry.capabilities],
                        "dependencies": entry.dependencies,
                        "tags": entry.tags,
                        "registered_at": entry.registered_at.isoformat(),
                        "updated_at": entry.updated_at.isoformat(),
                        "download_count": entry.download_count,
                        "rating": entry.rating,
                        "is_verified": entry.is_verified,
                        "is_active": entry.is_active,
                        "metadata": entry.metadata
                    }
                    for plugin_id, entry in self.registry.items()
                },
                "versions": {
                    plugin_id: [
                        {
                            "version": version.version,
                            "release_date": version.release_date.isoformat(),
                            "changelog": version.changelog,
                            "is_prerelease": version.is_prerelease,
                            "is_latest": version.is_latest,
                            "download_url": version.download_url,
                            "size_bytes": version.size_bytes,
                            "checksum": version.checksum
                        }
                        for version in versions
                    ]
                    for plugin_id, versions in self.versions.items()
                },
                "marketplace": {
                    plugin_id: {
                        "name": entry.name,
                        "description": entry.description,
                        "author": entry.author,
                        "version": entry.version,
                        "plugin_type": entry.plugin_type.value,
                        "tags": entry.tags,
                        "download_count": entry.download_count,
                        "rating": entry.rating,
                        "price": entry.price,
                        "is_free": entry.is_free,
                        "license": entry.license,
                        "homepage": entry.homepage,
                        "repository": entry.repository,
                        "documentation": entry.documentation,
                        "screenshots": entry.screenshots,
                        "last_updated": entry.last_updated.isoformat()
                    }
                    for plugin_id, entry in self.marketplace_plugins.items()
                },
                "exported_at": datetime.now(timezone.utc).isoformat(),
                "sro_app_version": self.current_sro_app_version
            }
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Registry exported to {file_path}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to export registry: {e}")
            return False
    
    def _generate_plugin_id(self, name: str, version: str) -> str:
        """Generate unique plugin ID"""
        base = f"{name}_{version}".lower()
        # Clean up the name
        base = re.sub(r'[^a-z0-9_]', '_', base)
        base = re.sub(r'_+', '_', base)
        base = base.strip('_')
        return base
    
    async def _validate_plugin_for_registry(self, plugin: BasePlugin, metadata: PluginMetadata):
        """Validate plugin for registry inclusion"""
        # Check required fields
        required_fields = ["name", "version", "description", "author", "license"]
        for field in required_fields:
            if not getattr(metadata, field):
                raise PluginValidationError(f"Required field missing: {field}")
        
        # Check version format
        if not self._is_valid_version(metadata.version):
            raise PluginValidationError(f"Invalid version format: {metadata.version}")
        
        # Check license
        if metadata.license not in self.supported_licenses:
            logger.warning(f"License {metadata.license} may not be fully supported")
        
        # Check dependencies
        for dep_name, dep_version in metadata.dependencies.items():
            if not self._is_valid_version_spec(dep_version):
                raise PluginValidationError(f"Invalid dependency version spec: {dep_version}")
    
    async def _calculate_file_checksum(self, file_path: str) -> str:
        """Calculate SHA-256 checksum of file"""
        try:
            sha256_hash = hashlib.sha256()
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(chunk)
            return sha256_hash.hexdigest()
        except Exception as e:
            logger.error(f"Failed to calculate checksum for {file_path}: {e}")
            return ""
    
    def _is_valid_version(self, version: str) -> bool:
        """Check if version string is valid"""
        try:
            semver.VersionInfo.parse(version)
            return True
        except ValueError:
            return False
    
    def _is_valid_version_spec(self, version_spec: str) -> bool:
        """Check if version specification is valid"""
        # Simple validation - can be extended
        return bool(version_spec and isinstance(version_spec, str))
    
    def _is_prerelease(self, version: str) -> bool:
        """Check if version is a prerelease"""
        try:
            version_info = semver.VersionInfo.parse(version)
            return bool(version_info.prerelease)
        except ValueError:
            return False
    
    def _is_newer_version(self, new_version: str, old_version: str) -> bool:
        """Check if new version is newer than old version"""
        try:
            new_ver = semver.VersionInfo.parse(new_version)
            old_ver = semver.VersionInfo.parse(old_version)
            return new_ver > old_ver
        except ValueError:
            return False
    
    def _check_version_compatibility(self, required: str, available: str) -> bool:
        """Check version compatibility"""
        try:
            # Simple compatibility check - can be extended with proper version parsing
            if required.startswith(">="):
                min_version = required[2:].strip()
                return version.parse(available) >= version.parse(min_version)
            elif required.startswith("=="):
                exact_version = required[2:].strip()
                return available == exact_version
            else:
                return True  # Assume compatible if format is not recognized
        except Exception:
            return True  # Assume compatible on error
    
    def _load_registry(self):
        """Load registry from file"""
        try:
            if self.registry_file.exists():
                with open(self.registry_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # Load registry entries
                for plugin_id, entry_data in data.get("registry", {}).items():
                    entry = RegistryEntry(
                        plugin_id=plugin_id,
                        name=entry_data["name"],
                        version=entry_data["version"],
                        description=entry_data["description"],
                        author=entry_data["author"],
                        license=entry_data["license"],
                        plugin_type=PluginType(entry_data["plugin_type"]),
                        capabilities={PluginCapability(cap) for cap in entry_data["capabilities"]},
                        dependencies=entry_data["dependencies"],
                        file_path=entry_data["file_path"],
                        checksum=entry_data["checksum"],
                        registered_at=datetime.fromisoformat(entry_data["registered_at"]),
                        updated_at=datetime.fromisoformat(entry_data["updated_at"]),
                        download_count=entry_data.get("download_count", 0),
                        rating=entry_data.get("rating", 0.0),
                        reviews_count=entry_data.get("reviews_count", 0),
                        is_verified=entry_data.get("is_verified", False),
                        is_active=entry_data.get("is_active", True),
                        tags=entry_data.get("tags", []),
                        metadata=entry_data.get("metadata", {})
                    )
                    self.registry[plugin_id] = entry
                
                # Load version information
                for plugin_id, versions_data in data.get("versions", {}).items():
                    self.versions[plugin_id] = []
                    for version_data in versions_data:
                        version_info = VersionInfo(
                            plugin_id=plugin_id,
                            version=version_data["version"],
                            release_date=datetime.fromisoformat(version_data["release_date"]),
                            changelog=version_data["changelog"],
                            is_prerelease=version_data["is_prerelease"],
                            is_latest=version_data["is_latest"],
                            download_url=version_data.get("download_url"),
                            size_bytes=version_data.get("size_bytes", 0),
                            checksum=version_data.get("checksum", "")
                        )
                        self.versions[plugin_id].append(version_info)
                
                # Load marketplace data
                for plugin_id, marketplace_data in data.get("marketplace", {}).items():
                    marketplace_entry = MarketplaceEntry(
                        plugin_id=plugin_id,
                        name=marketplace_data["name"],
                        description=marketplace_data["description"],
                        author=marketplace_data["author"],
                        version=marketplace_data["version"],
                        plugin_type=PluginType(marketplace_data["plugin_type"]),
                        tags=marketplace_data["tags"],
                        download_count=marketplace_data["download_count"],
                        rating=marketplace_data["rating"],
                        price=marketplace_data.get("price", 0.0),
                        is_free=marketplace_data.get("is_free", True),
                        license=marketplace_data.get("license", ""),
                        homepage=marketplace_data.get("homepage"),
                        repository=marketplace_data.get("repository"),
                        documentation=marketplace_data.get("documentation"),
                        screenshots=marketplace_data.get("screenshots", []),
                        last_updated=datetime.fromisoformat(marketplace_data["last_updated"])
                    )
                    self.marketplace_plugins[plugin_id] = marketplace_entry
                
                logger.info(f"Loaded registry with {len(self.registry)} plugins")
        
        except Exception as e:
            logger.error(f"Failed to load registry: {e}")
    
    async def _save_registry(self):
        """Save registry to file"""
        try:
            # Create backup if enabled
            if self.backup_registry and self.registry_file.exists():
                backup_file = self.registry_file.with_suffix('.json.bak')
                self.registry_file.rename(backup_file)
            
            # Prepare data for saving
            data = {
                "registry": {},
                "versions": {},
                "marketplace": {},
                "saved_at": datetime.now(timezone.utc).isoformat(),
                "sro_app_version": self.current_sro_app_version
            }
            
            # Convert registry entries to dict
            for plugin_id, entry in self.registry.items():
                data["registry"][plugin_id] = {
                    "name": entry.name,
                    "version": entry.version,
                    "description": entry.description,
                    "author": entry.author,
                    "license": entry.license,
                    "plugin_type": entry.plugin_type.value,
                    "capabilities": [cap.value for cap in entry.capabilities],
                    "dependencies": entry.dependencies,
                    "file_path": entry.file_path,
                    "checksum": entry.checksum,
                    "registered_at": entry.registered_at.isoformat(),
                    "updated_at": entry.updated_at.isoformat(),
                    "download_count": entry.download_count,
                    "rating": entry.rating,
                    "reviews_count": entry.reviews_count,
                    "is_verified": entry.is_verified,
                    "is_active": entry.is_active,
                    "tags": entry.tags,
                    "metadata": entry.metadata
                }
            
            # Convert version info to dict
            for plugin_id, versions in self.versions.items():
                data["versions"][plugin_id] = [
                    {
                        "version": version.version,
                        "release_date": version.release_date.isoformat(),
                        "changelog": version.changelog,
                        "is_prerelease": version.is_prerelease,
                        "is_latest": version.is_latest,
                        "download_url": version.download_url,
                        "size_bytes": version.size_bytes,
                        "checksum": version.checksum
                    }
                    for version in versions
                ]
            
            # Convert marketplace entries to dict
            for plugin_id, entry in self.marketplace_plugins.items():
                data["marketplace"][plugin_id] = {
                    "name": entry.name,
                    "description": entry.description,
                    "author": entry.author,
                    "version": entry.version,
                    "plugin_type": entry.plugin_type.value,
                    "tags": entry.tags,
                    "download_count": entry.download_count,
                    "rating": entry.rating,
                    "price": entry.price,
                    "is_free": entry.is_free,
                    "license": entry.license,
                    "homepage": entry.homepage,
                    "repository": entry.repository,
                    "documentation": entry.documentation,
                    "screenshots": entry.screenshots,
                    "last_updated": entry.last_updated.isoformat()
                }
            
            # Save to file
            self.registry_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.registry_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            logger.debug("Registry saved successfully")
        
        except Exception as e:
            logger.error(f"Failed to save registry: {e}")
            raise
