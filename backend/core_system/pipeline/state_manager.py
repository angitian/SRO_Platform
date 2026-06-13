"""
State Manager for SRO App V2
Pipeline state tracking, persistence, and recovery system

Reference: KRU_Architecture_Summary.md - Database Schema, API Endpoints, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
import asyncio
import json
from typing import Dict, List, Optional, Any
from datetime import datetime, timezone
from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path
import hashlib
import aiofiles
from collections import defaultdict
import uuid

logger = logging.getLogger(__name__)


class StateType(Enum):
    """State types"""
    EXECUTION = "execution"
    TASK = "task"
    PLUGIN = "plugin"
    SYSTEM = "system"
    USER = "user"
    CACHE = "cache"


class StorageBackend(Enum):
    """Storage backends"""
    FILE = "file"
    MEMORY = "memory"
    DATABASE = "database"
    REDIS = "redis"


@dataclass
class StateEntry:
    """State entry"""
    key: str
    value: Any
    state_type: StateType
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: Optional[datetime] = None
    version: int = 1
    checksum: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        """Calculate checksum after initialization"""
        if not self.checksum:
            self.checksum = self._calculate_checksum()
    
    def _calculate_checksum(self) -> str:
        """Calculate checksum for state integrity"""
        try:
            # Serialize value for checksum calculation
            serialized = json.dumps(self.value, sort_keys=True, default=str)
            return hashlib.sha256(serialized.encode()).hexdigest()
        except Exception:
            # Fallback for non-serializable values
            return hashlib.sha256(str(self.value).encode()).hexdigest()


@dataclass
class StateSnapshot:
    """State snapshot"""
    snapshot_id: str
    name: str
    description: str
    state_data: Dict[str, StateEntry]
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StateBackup:
    """State backup"""
    backup_id: str
    snapshot_id: str
    backup_path: str
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    size_bytes: int = 0
    compressed: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)


class StateManager:
    """Pipeline state tracking, persistence, and recovery system"""
    
    def __init__(self, storage_backend: StorageBackend = StorageBackend.FILE, storage_path: Optional[str] = None):
        # Configuration
        self.storage_backend = storage_backend
        self.storage_path = storage_path or "data/state"
        self.auto_save_interval = 60  # seconds
        self.max_snapshots = 10
        self.max_backups = 5
        self.compression_enabled = True
        
        # State storage
        self.states: Dict[str, StateEntry] = {}
        self.snapshots: Dict[str, StateSnapshot] = {}
        self.backups: Dict[str, StateBackup] = {}
        
        # File storage paths
        self.state_file = Path(self.storage_path) / "states.json"
        self.snapshots_dir = Path(self.storage_path) / "snapshots"
        self.backups_dir = Path(self.storage_path) / "backups"
        
        # Performance metrics
        self.metrics = {
            "states_stored": 0,
            "states_retrieved": 0,
            "snapshots_created": 0,
            "backups_created": 0,
            "recoveries_performed": 0,
            "last_save_time": None,
            "storage_size_bytes": 0
        }
        
        # State
        self.running = False
        self._auto_save_task: Optional[asyncio.Task] = None
        self._cleanup_task: Optional[asyncio.Task] = None
        
        # Ensure directories exist
        self._ensure_directories()
        
        logger.info(f"StateManager initialized with {storage_backend.value} backend")
    
    async def start(self) -> None:
        """Start the state manager"""
        try:
            if self.running:
                return
            
            self.running = True
            
            # Load existing states
            await self._load_states()
            
            # Start background tasks
            self._auto_save_task = asyncio.create_task(self._auto_save_loop())
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
            
            logger.info("StateManager started successfully")
        
        except Exception as e:
            logger.error(f"Failed to start StateManager: {e}")
            raise
    
    async def stop(self) -> None:
        """Stop the state manager"""
        try:
            if not self.running:
                return
            
            self.running = False
            
            # Save current states
            await self._save_states()
            
            # Cancel background tasks
            if self._auto_save_task:
                self._auto_save_task.cancel()
                try:
                    await self._auto_save_task
                except asyncio.CancelledError:
                    pass
            
            if self._cleanup_task:
                self._cleanup_task.cancel()
                try:
                    await self._cleanup_task
                except asyncio.CancelledError:
                    pass
            
            logger.info("StateManager stopped successfully")
        
        except Exception as e:
            logger.error(f"Failed to stop StateManager: {e}")
            raise
    
    async def save_state(
        self,
        key: str,
        value: Any,
        state_type: StateType = StateType.SYSTEM,
        expires_at: Optional[datetime] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Save a state entry"""
        try:
            # Check if state already exists
            existing_state = self.states.get(key)
            version = (existing_state.version + 1) if existing_state else 1
            
            # Create state entry
            state_entry = StateEntry(
                key=key,
                value=value,
                state_type=state_type,
                updated_at=datetime.now(timezone.utc),
                expires_at=expires_at,
                version=version,
                metadata=metadata or {}
            )
            
            # Validate state integrity
            if not self._validate_state_integrity(state_entry):
                raise ValueError(f"State integrity validation failed for key: {key}")
            
            # Save state
            self.states[key] = state_entry
            
            # Update metrics
            self.metrics["states_stored"] += 1
            self.metrics["last_save_time"] = datetime.now(timezone.utc).isoformat()
            
            # Persist if using file backend
            if self.storage_backend == StorageBackend.FILE:
                await self._save_states()
            
            logger.debug(f"State saved: {key} (version {version})")
        
        except Exception as e:
            logger.error(f"Failed to save state {key}: {e}")
            raise
    
    async def get_state(self, key: str) -> Optional[Any]:
        """Get a state entry"""
        try:
            state_entry = self.states.get(key)
            if not state_entry:
                return None
            
            # Check if state expired
            if state_entry.expires_at and state_entry.expires_at < datetime.now(timezone.utc):
                await self.remove_state(key)
                return None
            
            # Validate state integrity
            if not self._validate_state_integrity(state_entry):
                logger.warning(f"State integrity check failed for key: {key}")
                return None
            
            # Update metrics
            self.metrics["states_retrieved"] += 1
            
            return state_entry.value
        
        except Exception as e:
            logger.error(f"Failed to get state {key}: {e}")
            return None
    
    async def update_state(
        self,
        key: str,
        value: Any,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Update an existing state entry"""
        try:
            existing_state = self.states.get(key)
            if not existing_state:
                return False
            
            # Create updated state
            updated_state = StateEntry(
                key=key,
                value=value,
                state_type=existing_state.state_type,
                created_at=existing_state.created_at,
                updated_at=datetime.now(timezone.utc),
                expires_at=existing_state.expires_at,
                version=existing_state.version + 1,
                metadata=metadata or existing_state.metadata
            )
            
            # Validate and save
            if self._validate_state_integrity(updated_state):
                self.states[key] = updated_state
                self.metrics["states_stored"] += 1
                
                if self.storage_backend == StorageBackend.FILE:
                    await self._save_states()
                
                return True
            
            return False
        
        except Exception as e:
            logger.error(f"Failed to update state {key}: {e}")
            return False
    
    async def remove_state(self, key: str) -> bool:
        """Remove a state entry"""
        try:
            if key in self.states:
                del self.states[key]
                
                if self.storage_backend == StorageBackend.FILE:
                    await self._save_states()
                
                logger.debug(f"State removed: {key}")
                return True
            
            return False
        
        except Exception as e:
            logger.error(f"Failed to remove state {key}: {e}")
            return False
    
    async def get_states_by_type(self, state_type: StateType) -> Dict[str, Any]:
        """Get all states of a specific type"""
        try:
            result = {}
            now = datetime.now(timezone.utc)
            
            for key, state_entry in self.states.items():
                if (state_entry.state_type == state_type and
                    (not state_entry.expires_at or state_entry.expires_at > now)):
                    
                    if self._validate_state_integrity(state_entry):
                        result[key] = state_entry.value
            
            return result
        
        except Exception as e:
            logger.error(f"Failed to get states by type {state_type}: {e}")
            return {}
    
    async def create_snapshot(
        self,
        name: str,
        description: str,
        state_types: Optional[List[StateType]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """Create a state snapshot"""
        try:
            snapshot_id = str(uuid.uuid4())
            
            # Filter states by type if specified
            if state_types:
                snapshot_states = {
                    key: state for key, state in self.states.items()
                    if state.state_type in state_types
                }
            else:
                snapshot_states = self.states.copy()
            
            # Create snapshot
            snapshot = StateSnapshot(
                snapshot_id=snapshot_id,
                name=name,
                description=description,
                state_data=snapshot_states,
                metadata=metadata or {}
            )
            
            # Save snapshot
            self.snapshots[snapshot_id] = snapshot
            
            # Persist snapshot
            await self._save_snapshot(snapshot)
            
            # Update metrics
            self.metrics["snapshots_created"] += 1
            
            # Clean up old snapshots
            await self._cleanup_old_snapshots()
            
            logger.info(f"Snapshot created: {name} ({snapshot_id})")
            return snapshot_id
        
        except Exception as e:
            logger.error(f"Failed to create snapshot {name}: {e}")
            raise
    
    async def restore_snapshot(self, snapshot_id: str) -> bool:
        """Restore state from snapshot"""
        try:
            snapshot = self.snapshots.get(snapshot_id)
            if not snapshot:
                return False
            
            # Restore states
            for key, state_entry in snapshot.state_data.items():
                # Create new state entry with current timestamp
                restored_state = StateEntry(
                    key=state_entry.key,
                    value=state_entry.value,
                    state_type=state_entry.state_type,
                    created_at=state_entry.created_at,
                    updated_at=datetime.now(timezone.utc),
                    expires_at=state_entry.expires_at,
                    version=state_entry.version + 1,
                    metadata=state_entry.metadata.copy()
                )
                
                self.states[key] = restored_state
            
            # Save restored states
            if self.storage_backend == StorageBackend.FILE:
                await self._save_states()
            
            # Update metrics
            self.metrics["recoveries_performed"] += 1
            
            logger.info(f"Snapshot restored: {snapshot.name} ({snapshot_id})")
            return True
        
        except Exception as e:
            logger.error(f"Failed to restore snapshot {snapshot_id}: {e}")
            return False
    
    async def create_backup(self, snapshot_id: Optional[str] = None) -> str:
        """Create a backup of current state or snapshot"""
        try:
            backup_id = str(uuid.uuid4())
            
            # Determine what to backup
            if snapshot_id:
                snapshot = self.snapshots.get(snapshot_id)
                if not snapshot:
                    raise ValueError(f"Snapshot not found: {snapshot_id}")
                backup_data = snapshot.state_data
            else:
                backup_data = self.states
            
            # Create backup file
            backup_filename = f"backup_{backup_id}.json"
            if self.compression_enabled:
                backup_filename += ".gz"
            
            backup_path = self.backups_dir / backup_filename
            
            # Serialize and save backup
            backup_dict = {
                "backup_id": backup_id,
                "snapshot_id": snapshot_id,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "states": {key: asdict(state) for key, state in backup_data.items()}
            }
            
            await self._save_backup_file(backup_path, backup_dict)
            
            # Create backup record
            backup = StateBackup(
                backup_id=backup_id,
                snapshot_id=snapshot_id or "",
                backup_path=str(backup_path),
                size_bytes=backup_path.stat().st_size if backup_path.exists() else 0,
                compressed=self.compression_enabled
            )
            
            self.backups[backup_id] = backup
            
            # Update metrics
            self.metrics["backups_created"] += 1
            self.metrics["storage_size_bytes"] += backup.size_bytes
            
            # Clean up old backups
            await self._cleanup_old_backups()
            
            logger.info(f"Backup created: {backup_id}")
            return backup_id
        
        except Exception as e:
            logger.error(f"Failed to create backup: {e}")
            raise
    
    async def restore_backup(self, backup_id: str) -> bool:
        """Restore state from backup"""
        try:
            backup = self.backups.get(backup_id)
            if not backup:
                return False
            
            # Load backup file
            backup_data = await self._load_backup_file(backup.backup_path)
            
            if not backup_data:
                return False
            
            # Restore states
            for key, state_dict in backup_data.get("states", {}).items():
                # Reconstruct state entry
                state_entry = StateEntry(
                    key=state_dict["key"],
                    value=state_dict["value"],
                    state_type=StateType(state_dict["state_type"]),
                    created_at=datetime.fromisoformat(state_dict["created_at"]),
                    updated_at=datetime.now(timezone.utc),
                    expires_at=datetime.fromisoformat(state_dict["expires_at"]) if state_dict.get("expires_at") else None,
                    version=state_dict["version"] + 1,
                    checksum=state_dict["checksum"],
                    metadata=state_dict.get("metadata", {})
                )
                
                self.states[key] = state_entry
            
            # Save restored states
            if self.storage_backend == StorageBackend.FILE:
                await self._save_states()
            
            # Update metrics
            self.metrics["recoveries_performed"] += 1
            
            logger.info(f"Backup restored: {backup_id}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to restore backup {backup_id}: {e}")
            return False
    
    async def save_execution_state(self, execution: Any) -> None:
        """Save pipeline execution state"""
        try:
            # Convert execution to serializable format
            execution_data = {
                "execution_id": execution.execution_id,
                "pipeline_id": execution.pipeline_id,
                "status": execution.status.value,
                "created_at": execution.created_at.isoformat(),
                "started_at": execution.started_at.isoformat() if execution.started_at else None,
                "completed_at": execution.completed_at.isoformat() if execution.completed_at else None,
                "metadata": execution.metadata,
                "error": execution.error,
                "tasks": [
                    {
                        "task_id": task.task_id,
                        "task_type": task.task_type,
                        "priority": task.priority.value,
                        "status": task.status,
                        "created_at": task.created_at.isoformat(),
                        "started_at": task.started_at.isoformat() if task.started_at else None,
                        "completed_at": task.completed_at.isoformat() if task.completed_at else None,
                        "result": task.result,
                        "error": task.error,
                        "retry_count": task.retry_count,
                        "dependencies": task.dependencies
                    }
                    for task in execution.tasks
                ]
            }
            
            await self.save_state(
                f"execution_{execution.execution_id}",
                execution_data,
                StateType.EXECUTION,
                metadata={"pipeline_id": execution.pipeline_id}
            )
        
        except Exception as e:
            logger.error(f"Failed to save execution state: {e}")
    
    async def save_task_state(self, task: Any) -> None:
        """Save task state"""
        try:
            task_data = {
                "task_id": task.task_id,
                "task_type": task.task_type,
                "priority": task.priority.value,
                "payload": task.payload,
                "plugin_id": task.plugin_id,
                "dependencies": task.dependencies,
                "retry_count": task.retry_count,
                "max_retries": task.max_retries,
                "timeout": task.timeout,
                "created_at": task.created_at.isoformat(),
                "scheduled_at": task.scheduled_at.isoformat() if task.scheduled_at else None,
                "started_at": task.started_at.isoformat() if task.started_at else None,
                "completed_at": task.completed_at.isoformat() if task.completed_at else None,
                "status": task.status,
                "result": task.result,
                "error": task.error
            }
            
            await self.save_state(
                f"task_{task.task_id}",
                task_data,
                StateType.TASK,
                metadata={"task_type": task.task_type, "plugin_id": task.plugin_id}
            )
        
        except Exception as e:
            logger.error(f"Failed to save task state: {e}")
    
    async def get_execution_state(self, execution_id: str) -> Optional[Dict[str, Any]]:
        """Get execution state"""
        return await self.get_state(f"execution_{execution_id}")
    
    async def get_task_state(self, task_id: str) -> Optional[Dict[str, Any]]:
        """Get task state"""
        return await self.get_state(f"task_{task_id}")
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get state manager metrics"""
        total_size = 0
        
        if self.storage_backend == StorageBackend.FILE:
            try:
                if self.state_file.exists():
                    total_size += self.state_file.stat().st_size
                
                for snapshot_file in self.snapshots_dir.glob("*.json"):
                    total_size += snapshot_file.stat().st_size
                
                for backup_file in self.backups_dir.glob("*"):
                    total_size += backup_file.stat().st_size
            except Exception:
                pass
        
        return {
            **self.metrics,
            "total_states": len(self.states),
            "total_snapshots": len(self.snapshots),
            "total_backups": len(self.backups),
            "storage_size_bytes": total_size,
            "storage_backend": self.storage_backend.value
        }
    
    def _ensure_directories(self) -> None:
        """Ensure storage directories exist"""
        try:
            Path(self.storage_path).mkdir(parents=True, exist_ok=True)
            self.snapshots_dir.mkdir(parents=True, exist_ok=True)
            self.backups_dir.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            logger.error(f"Failed to create directories: {e}")
    
    def _validate_state_integrity(self, state_entry: StateEntry) -> bool:
        """Validate state entry integrity"""
        try:
            # Recalculate checksum and compare
            calculated_checksum = state_entry._calculate_checksum()
            return calculated_checksum == state_entry.checksum
        except Exception:
            return False
    
    async def _save_states(self) -> None:
        """Save states to file"""
        if self.storage_backend != StorageBackend.FILE:
            return
        
        try:
            states_dict = {key: asdict(state) for key, state in self.states.items()}
            
            async with aiofiles.open(self.state_file, 'w') as f:
                await f.write(json.dumps(states_dict, indent=2, default=str))
        
        except Exception as e:
            logger.error(f"Failed to save states: {e}")
    
    async def _load_states(self) -> None:
        """Load states from file"""
        if self.storage_backend != StorageBackend.FILE:
            return
        
        try:
            if not self.state_file.exists():
                return
            
            async with aiofiles.open(self.state_file, 'r') as f:
                content = await f.read()
                states_dict = json.loads(content)
            
            for key, state_dict in states_dict.items():
                state_entry = StateEntry(
                    key=state_dict["key"],
                    value=state_dict["value"],
                    state_type=StateType(state_dict["state_type"]),
                    created_at=datetime.fromisoformat(state_dict["created_at"]),
                    updated_at=datetime.fromisoformat(state_dict["updated_at"]),
                    expires_at=datetime.fromisoformat(state_dict["expires_at"]) if state_dict.get("expires_at") else None,
                    version=state_dict["version"],
                    checksum=state_dict["checksum"],
                    metadata=state_dict.get("metadata", {})
                )
                
                self.states[key] = state_entry
            
            logger.info(f"Loaded {len(self.states)} states from file")
        
        except Exception as e:
            logger.error(f"Failed to load states: {e}")
    
    async def _save_snapshot(self, snapshot: StateSnapshot) -> None:
        """Save snapshot to file"""
        if self.storage_backend != StorageBackend.FILE:
            return
        
        try:
            snapshot_file = self.snapshots_dir / f"{snapshot.snapshot_id}.json"
            
            snapshot_dict = {
                "snapshot_id": snapshot.snapshot_id,
                "name": snapshot.name,
                "description": snapshot.description,
                "created_at": snapshot.created_at.isoformat(),
                "metadata": snapshot.metadata,
                "state_data": {key: asdict(state) for key, state in snapshot.state_data.items()}
            }
            
            async with aiofiles.open(snapshot_file, 'w') as f:
                await f.write(json.dumps(snapshot_dict, indent=2, default=str))
        
        except Exception as e:
            logger.error(f"Failed to save snapshot: {e}")
    
    async def _save_backup_file(self, backup_path: Path, backup_data: Dict[str, Any]) -> None:
        """Save backup to file"""
        try:
            if self.compression_enabled:
                import gzip
                async with aiofiles.open(backup_path, 'wb') as f:
                    compressed_data = gzip.compress(json.dumps(backup_data, default=str).encode())
                    await f.write(compressed_data)
            else:
                async with aiofiles.open(backup_path, 'w') as f:
                    await f.write(json.dumps(backup_data, indent=2, default=str))
        
        except Exception as e:
            logger.error(f"Failed to save backup file: {e}")
    
    async def _load_backup_file(self, backup_path: str) -> Optional[Dict[str, Any]]:
        """Load backup from file"""
        try:
            if self.compression_enabled and backup_path.endswith('.gz'):
                import gzip
                async with aiofiles.open(backup_path, 'rb') as f:
                    compressed_data = await f.read()
                    decompressed_data = gzip.decompress(compressed_data)
                    return json.loads(decompressed_data.decode())
            else:
                async with aiofiles.open(backup_path, 'r') as f:
                    content = await f.read()
                    return json.loads(content)
        
        except Exception as e:
            logger.error(f"Failed to load backup file: {e}")
            return None
    
    async def _cleanup_old_snapshots(self) -> None:
        """Clean up old snapshots"""
        try:
            if len(self.snapshots) <= self.max_snapshots:
                return
            
            # Sort by creation time and remove oldest
            sorted_snapshots = sorted(
                self.snapshots.items(),
                key=lambda x: x[1].created_at
            )
            
            snapshots_to_remove = len(self.snapshots) - self.max_snapshots
            for i in range(snapshots_to_remove):
                snapshot_id, snapshot = sorted_snapshots[i]
                del self.snapshots[snapshot_id]
                
                # Remove snapshot file
                snapshot_file = self.snapshots_dir / f"{snapshot_id}.json"
                if snapshot_file.exists():
                    snapshot_file.unlink()
            
            logger.info(f"Cleaned up {snapshots_to_remove} old snapshots")
        
        except Exception as e:
            logger.error(f"Failed to cleanup old snapshots: {e}")
    
    async def _cleanup_old_backups(self) -> None:
        """Clean up old backups"""
        try:
            if len(self.backups) <= self.max_backups:
                return
            
            # Sort by creation time and remove oldest
            sorted_backups = sorted(
                self.backups.items(),
                key=lambda x: x[1].created_at
            )
            
            backups_to_remove = len(self.backups) - self.max_backups
            total_size_removed = 0
            
            for i in range(backups_to_remove):
                backup_id, backup = sorted_backups[i]
                del self.backups[backup_id]
                
                # Remove backup file
                backup_path = Path(backup.backup_path)
                if backup_path.exists():
                    total_size_removed += backup_path.stat().st_size
                    backup_path.unlink()
            
            # Update metrics
            self.metrics["storage_size_bytes"] -= total_size_removed
            
            logger.info(f"Cleaned up {backups_to_remove} old backups, freed {total_size_removed} bytes")
        
        except Exception as e:
            logger.error(f"Failed to cleanup old backups: {e}")
    
    async def _auto_save_loop(self) -> None:
        """Auto-save loop"""
        while self.running:
            try:
                await asyncio.sleep(self.auto_save_interval)
                
                if self.storage_backend == StorageBackend.FILE:
                    await self._save_states()
                
            except Exception as e:
                logger.error(f"Error in auto-save loop: {e}")
    
    async def _cleanup_loop(self) -> None:
        """Cleanup loop for expired states"""
        while self.running:
            try:
                await asyncio.sleep(300)  # Check every 5 minutes
                
                now = datetime.now(timezone.utc)
                expired_keys = []
                
                for key, state_entry in self.states.items():
                    if state_entry.expires_at and state_entry.expires_at < now:
                        expired_keys.append(key)
                
                for key in expired_keys:
                    await self.remove_state(key)
                
                if expired_keys:
                    logger.info(f"Cleaned up {len(expired_keys)} expired states")
            
            except Exception as e:
                logger.error(f"Error in cleanup loop: {e}")
