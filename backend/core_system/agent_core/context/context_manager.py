"""
Context Manager for Phase 3 - Enhanced Debate Engine

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Context Manager
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.3.3: สร้าง Context Management System
"""

import time
from typing import Dict, Any, Optional, List
import logging

logger = logging.getLogger(__name__)


class ContextManager:
    """
    Context Manager
    
    Implements:
    - Context lifecycle management
    - Context versioning
    - Context sharing
    - Context cleanup
    """
    
    def __init__(self, manager_id: str):
        self._manager_id = manager_id
        
        # Context storage
        self._contexts: Dict[str, Dict[str, Any]] = {}
        self._context_counter = 0
        
        # Version management
        self._versions: Dict[str, List[Dict[str, Any]]] = {}
        
        # Sharing management
        self._shared_contexts: Dict[str, List[str]] = {}  # context_id -> list of agent_ids
        self._agent_contexts: Dict[str, List[str]] = {}  # agent_id -> list of context_ids
        
        # Cleanup configuration
        self._cleanup_config = {
            'max_age_seconds': 3600,  # 1 hour
            'max_versions_per_context': 10,
            'auto_cleanup_enabled': True
        }
        
        logger.info(f"ContextManager '{manager_id}' initialized")
    
    def get_manager_id(self) -> str:
        """Get manager ID"""
        return self._manager_id
    
    def create_context(
        self,
        context_data: Dict[str, Any],
        owner_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Create a new context
        
        Args:
            context_data: Context data
            owner_id: Optional owner agent ID
            metadata: Optional metadata
        
        Returns:
            Context ID
        """
        context_id = f"ctx_{self._context_counter}_{int(time.time())}"
        self._context_counter += 1
        
        self._contexts[context_id] = {
            'data': context_data,
            'owner_id': owner_id,
            'metadata': metadata or {},
            'created_at': time.time(),
            'updated_at': time.time(),
            'version': 1
        }
        
        # Initialize version history
        self._versions[context_id] = [{
            'version': 1,
            'data': context_data,
            'created_at': time.time()
        }]
        
        # Register with owner
        if owner_id:
            if owner_id not in self._agent_contexts:
                self._agent_contexts[owner_id] = []
            self._agent_contexts[owner_id].append(context_id)
        
        logger.debug(f"Created context '{context_id}' for owner '{owner_id}'")
        
        return context_id
    
    def get_context(self, context_id: str, version: Optional[int] = None) -> Optional[Dict[str, Any]]:
        """
        Get context by ID
        
        Args:
            context_id: Context identifier
            version: Optional version to retrieve
        
        Returns:
            Context data or None if not found
        """
        context = self._contexts.get(context_id)
        if not context:
            return None
        
        if version is None:
            return context['data']
        
        # Get specific version
        versions = self._versions.get(context_id, [])
        for v in versions:
            if v['version'] == version:
                return v['data']
        
        return context['data']
    
    def update_context(self, context_id: str, new_data: Dict[str, Any]) -> bool:
        """
        Update context and create new version
        
        Args:
            context_id: Context identifier
            new_data: New context data
        
        Returns:
            True if context was updated
        """
        context = self._contexts.get(context_id)
        if not context:
            return False
        
        # Create new version
        new_version = context['version'] + 1
        self._versions[context_id].append({
            'version': new_version,
            'data': new_data,
            'created_at': time.time()
        })
        
        # Limit versions
        if len(self._versions[context_id]) > self._cleanup_config['max_versions_per_context']:
            self._versions[context_id].pop(0)
        
        # Update context
        context['data'] = new_data
        context['updated_at'] = time.time()
        context['version'] = new_version
        
        logger.debug(f"Updated context '{context_id}' to version {new_version}")
        
        return True
    
    def delete_context(self, context_id: str) -> bool:
        """
        Delete context
        
        Args:
            context_id: Context identifier
        
        Returns:
            True if context was deleted
        """
        if context_id not in self._contexts:
            return False
        
        # Remove from owner
        owner_id = self._contexts[context_id]['owner_id']
        if owner_id and owner_id in self._agent_contexts:
            if context_id in self._agent_contexts[owner_id]:
                self._agent_contexts[owner_id].remove(context_id)
        
        # Remove from sharing
        if context_id in self._shared_contexts:
            for agent_id in self._shared_contexts[context_id]:
                if agent_id in self._agent_contexts:
                    if context_id in self._agent_contexts[agent_id]:
                        self._agent_contexts[agent_id].remove(context_id)
            del self._shared_contexts[context_id]
        
        # Remove context
        del self._contexts[context_id]
        
        # Remove versions
        if context_id in self._versions:
            del self._versions[context_id]
        
        logger.info(f"Deleted context '{context_id}'")
        
        return True
    
    def share_context(self, context_id: str, target_agent_id: str) -> bool:
        """
        Share context with another agent
        
        Args:
            context_id: Context identifier
            target_agent_id: Target agent ID
        
        Returns:
            True if context was shared
        """
        if context_id not in self._contexts:
            return False
        
        # Add to shared contexts
        if context_id not in self._shared_contexts:
            self._shared_contexts[context_id] = []
        self._shared_contexts[context_id].append(target_agent_id)
        
        # Add to agent's contexts
        if target_agent_id not in self._agent_contexts:
            self._agent_contexts[target_agent_id] = []
        self._agent_contexts[target_agent_id].append(context_id)
        
        logger.debug(f"Shared context '{context_id}' with agent '{target_agent_id}'")
        
        return True
    
    def unshare_context(self, context_id: str, target_agent_id: str) -> bool:
        """
        Unshare context from agent
        
        Args:
            context_id: Context identifier
            target_agent_id: Target agent ID
        
        Returns:
            True if context was unshared
        """
        if context_id not in self._shared_contexts:
            return False
        
        if target_agent_id in self._shared_contexts[context_id]:
            self._shared_contexts[context_id].remove(target_agent_id)
        
        if target_agent_id in self._agent_contexts:
            if context_id in self._agent_contexts[target_agent_id]:
                self._agent_contexts[target_agent_id].remove(context_id)
        
        logger.debug(f"Unshared context '{context_id}' from agent '{target_agent_id}'")
        
        return True
    
    def get_agent_contexts(self, agent_id: str) -> List[Dict[str, Any]]:
        """
        Get all contexts for an agent
        
        Args:
            agent_id: Agent identifier
        
        Returns:
            List of context data
        """
        context_ids = self._agent_contexts.get(agent_id, [])
        contexts = []
        
        for context_id in context_ids:
            context = self.get_context(context_id)
            if context:
                contexts.append({
                    'context_id': context_id,
                    'data': context
                })
        
        return contexts
    
    def get_context_versions(self, context_id: str) -> List[Dict[str, Any]]:
        """
        Get version history for context
        
        Args:
            context_id: Context identifier
        
        Returns:
            List of version information
        """
        return self._versions.get(context_id, [])
    
    def cleanup_old_contexts(self) -> Dict[str, Any]:
        """
        Clean up old contexts based on configuration
        
        Returns:
            Cleanup result
        """
        if not self._cleanup_config['auto_cleanup_enabled']:
            return {
                'success': False,
                'reason': 'Auto-cleanup disabled'
            }
        
        current_time = time.time()
        max_age = self._cleanup_config['max_age_seconds']
        
        to_delete = []
        
        for context_id, context in self._contexts.items():
            age = current_time - context['created_at']
            if age > max_age:
                to_delete.append(context_id)
        
        deleted_count = 0
        for context_id in to_delete:
            if self.delete_context(context_id):
                deleted_count += 1
        
        logger.info(f"Cleaned up {deleted_count} old contexts")
        
        return {
            'success': True,
            'deleted_count': deleted_count,
            'total_checked': len(self._contexts)
        }
    
    def get_manager_stats(self) -> Dict[str, Any]:
        """Get manager statistics"""
        return {
            'manager_id': self._manager_id,
            'total_contexts': len(self._contexts),
            'total_versions': sum(len(v) for v in self._versions.values()),
            'shared_contexts': len(self._shared_contexts),
            'total_shares': sum(len(v) for v in self._shared_contexts.values()),
            'registered_agents': len(self._agent_contexts),
            'cleanup_config': self._cleanup_config
        }
    
    def set_cleanup_config(self, max_age_seconds: Optional[int] = None, max_versions: Optional[int] = None) -> None:
        """
        Update cleanup configuration
        
        Args:
            max_age_seconds: Maximum context age in seconds
            max_versions: Maximum versions per context
        """
        if max_age_seconds is not None:
            self._cleanup_config['max_age_seconds'] = max_age_seconds
        if max_versions is not None:
            self._cleanup_config['max_versions_per_context'] = max_versions
        
        logger.debug(f"Updated cleanup config for manager '{self._manager_id}'")
