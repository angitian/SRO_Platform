"""
Plugin Base Classes for SRO App V2

Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from enum import Enum
from datetime import datetime
import uuid
import logging

logger = logging.getLogger(__name__)


class PluginStatus(Enum):
    """Plugin status enumeration"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"
    LOADING = "loading"
    DISABLED = "disabled"


class PluginType(Enum):
    """Plugin type enumeration"""
    SRO_EXTRACTOR = "sro_extractor"
    DOCUMENT_PROCESSOR = "document_processor"
    KRU_PLUGIN = "kru_plugin"
    PAPER_PLUGIN = "paper_plugin"
    UTILITY = "utility"


class PluginMetadata:
    """Plugin metadata container"""
    
    def __init__(
        self,
        name: str,
        version: str,
        description: str,
        author: str,
        plugin_type: PluginType,
        dependencies: Optional[List[str]] = None,
        config_schema: Optional[Dict[str, Any]] = None,
        supported_formats: Optional[List[str]] = None,
        min_system_version: str = "2.0.0"
    ):
        self.name = name
        self.version = version
        self.description = description
        self.author = author
        self.plugin_type = plugin_type
        self.dependencies = dependencies or []
        self.config_schema = config_schema or {}
        self.supported_formats = supported_formats or []
        self.min_system_version = min_system_version
        self.installed_at = datetime.now()
        self.plugin_id = str(uuid.uuid4())
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert metadata to dictionary"""
        return {
            "plugin_id": self.plugin_id,
            "name": self.name,
            "version": self.version,
            "description": self.description,
            "author": self.author,
            "plugin_type": self.plugin_type.value,
            "dependencies": self.dependencies,
            "config_schema": self.config_schema,
            "supported_formats": self.supported_formats,
            "min_system_version": self.min_system_version,
            "installed_at": self.installed_at.isoformat()
        }


class PluginResult:
    """Plugin execution result container"""
    
    def __init__(
        self,
        success: bool,
        data: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        execution_time: Optional[float] = None
    ):
        self.success = success
        self.data = data or {}
        self.error = error
        self.metadata = metadata or {}
        self.execution_time = execution_time
        self.timestamp = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary"""
        return {
            "success": self.success,
            "data": self.data,
            "error": self.error,
            "metadata": self.metadata,
            "execution_time": self.execution_time,
            "timestamp": self.timestamp.isoformat()
        }


class AbstractPlugin(ABC):
    """Abstract base class for all plugins"""
    
    def __init__(self, metadata: PluginMetadata):
        self.metadata = metadata
        self.status = PluginStatus.INACTIVE
        self.config: Dict[str, Any] = {}
        self.error_log: List[str] = []
        self.last_error: Optional[str] = None
        self.execution_count = 0
        self.total_execution_time = 0.0
        
    @property
    def plugin_id(self) -> str:
        """Get plugin ID"""
        return self.metadata.plugin_id
    
    @property
    def name(self) -> str:
        """Get plugin name"""
        return self.metadata.name
    
    @property
    def version(self) -> str:
        """Get plugin version"""
        return self.metadata.version
    
    @property
    def plugin_type(self) -> PluginType:
        """Get plugin type"""
        return self.metadata.plugin_type
    
    @abstractmethod
    async def initialize(self, config: Dict[str, Any]) -> PluginResult:
        """Initialize plugin with configuration"""
        pass
    
    @abstractmethod
    async def execute(self, data: Dict[str, Any]) -> PluginResult:
        """Execute plugin main functionality"""
        pass
    
    @abstractmethod
    async def validate_input(self, data: Dict[str, Any]) -> PluginResult:
        """Validate input data"""
        pass
    
    @abstractmethod
    async def cleanup(self) -> PluginResult:
        """Cleanup plugin resources"""
        pass
    
    async def get_status(self) -> Dict[str, Any]:
        """Get plugin status information"""
        return {
            "plugin_id": self.plugin_id,
            "name": self.name,
            "version": self.version,
            "status": self.status.value,
            "execution_count": self.execution_count,
            "total_execution_time": self.total_execution_time,
            "average_execution_time": (
                self.total_execution_time / self.execution_count 
                if self.execution_count > 0 else 0
            ),
            "last_error": self.last_error,
            "error_count": len(self.error_log)
        }
    
    async def update_config(self, new_config: Dict[str, Any]) -> PluginResult:
        """Update plugin configuration"""
        try:
            # Validate new config against schema
            if self.metadata.config_schema:
                validation_result = await self._validate_config(new_config)
                if not validation_result.success:
                    return validation_result
            
            self.config.update(new_config)
            logger.info(f"Plugin {self.name} configuration updated")
            
            return PluginResult(
                success=True,
                data={"message": "Configuration updated successfully"}
            )
        except Exception as e:
            error_msg = f"Failed to update configuration: {str(e)}"
            logger.error(error_msg)
            return PluginResult(success=False, error=error_msg)
    
    async def _validate_config(self, config: Dict[str, Any]) -> PluginResult:
        """Validate configuration against schema"""
        # Basic validation - can be extended with jsonschema
        required_fields = self.metadata.config_schema.get("required", [])
        
        for field in required_fields:
            if field not in config:
                return PluginResult(
                    success=False,
                    error=f"Required configuration field missing: {field}"
                )
        
        return PluginResult(success=True)
    
    def _log_error(self, error: str):
        """Log error message"""
        self.last_error = error
        self.error_log.append(f"{datetime.now().isoformat()}: {error}")
        logger.error(f"Plugin {self.name} error: {error}")
    
    def _log_execution(self, execution_time: float):
        """Log execution statistics"""
        self.execution_count += 1
        self.total_execution_time += execution_time
        logger.debug(f"Plugin {self.name} executed in {execution_time:.3f}s")


class SROExtractorPlugin(AbstractPlugin):
    """Base class for SRO extraction plugins"""
    
    def __init__(self, metadata: PluginMetadata):
        super().__init__(metadata)
        if metadata.plugin_type != PluginType.SRO_EXTRACTOR:
            raise ValueError("SROExtractorPlugin requires SRO_EXTRACTOR type")
    
    @abstractmethod
    async def extract_sros(self, text: str, metadata: Dict[str, Any]) -> PluginResult:
        """Extract SROs from text"""
        pass
    
    async def execute(self, data: Dict[str, Any]) -> PluginResult:
        """Execute SRO extraction"""
        try:
            text = data.get("text", "")
            if not text:
                return PluginResult(
                    success=False,
                    error="No text provided for SRO extraction"
                )
            
            return await self.extract_sros(text, data.get("metadata", {}))
        except Exception as e:
            error_msg = f"SRO extraction failed: {str(e)}"
            self._log_error(error_msg)
            return PluginResult(success=False, error=error_msg)


class DocumentProcessorPlugin(AbstractPlugin):
    """Base class for document processing plugins"""
    
    def __init__(self, metadata: PluginMetadata):
        super().__init__(metadata)
        if metadata.plugin_type != PluginType.DOCUMENT_PROCESSOR:
            raise ValueError("DocumentProcessorPlugin requires DOCUMENT_PROCESSOR type")
    
    @abstractmethod
    async def process_document(self, file_path: str, metadata: Dict[str, Any]) -> PluginResult:
        """Process document file"""
        pass
    
    async def execute(self, data: Dict[str, Any]) -> PluginResult:
        """Execute document processing"""
        try:
            file_path = data.get("file_path", "")
            if not file_path:
                return PluginResult(
                    success=False,
                    error="No file path provided for document processing"
                )
            
            return await self.process_document(file_path, data.get("metadata", {}))
        except Exception as e:
            error_msg = f"Document processing failed: {str(e)}"
            self._log_error(error_msg)
            return PluginResult(success=False, error=error_msg)


class KRUPlugin(AbstractPlugin):
    """Base class for KRU (Knowledge Representation Unit) plugins"""
    
    def __init__(self, metadata: PluginMetadata):
        super().__init__(metadata)
        if metadata.plugin_type != PluginType.KRU_PLUGIN:
            raise ValueError("KRUPlugin requires KRU_PLUGIN type")
    
    @abstractmethod
    async def process_lesson_plan(self, content: str, metadata: Dict[str, Any]) -> PluginResult:
        """Process lesson plan content"""
        pass
    
    async def execute(self, data: Dict[str, Any]) -> PluginResult:
        """Execute KRU processing"""
        try:
            content = data.get("content", "")
            if not content:
                return PluginResult(
                    success=False,
                    error="No content provided for KRU processing"
                )
            
            return await self.process_lesson_plan(content, data.get("metadata", {}))
        except Exception as e:
            error_msg = f"KRU processing failed: {str(e)}"
            self._log_error(error_msg)
            return PluginResult(success=False, error=error_msg)


class UtilityPlugin(AbstractPlugin):
    """Base class for utility plugins"""
    
    def __init__(self, metadata: PluginMetadata):
        super().__init__(metadata)
        if metadata.plugin_type != PluginType.UTILITY:
            raise ValueError("UtilityPlugin requires UTILITY type")
    
    @abstractmethod
    async def perform_utility_task(self, data: Dict[str, Any]) -> PluginResult:
        """Perform utility task"""
        pass
    
    async def execute(self, data: Dict[str, Any]) -> PluginResult:
        """Execute utility task"""
        try:
            return await self.perform_utility_task(data)
        except Exception as e:
            error_msg = f"Utility task failed: {str(e)}"
            self._log_error(error_msg)
            return PluginResult(success=False, error=error_msg)
