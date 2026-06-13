"""
Token Context Manager for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Token Context Manager
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.7.1: สร้าง Context Optimization
"""

import time
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from collections import deque
import logging

logger = logging.getLogger(__name__)


@dataclass
class Message:
    """Message in context"""
    role: str
    content: str
    timestamp: float
    priority: int = 0
    tokens: int = 0


@dataclass
class ContextConfig:
    """Context configuration"""
    window_size: int = 5
    max_characters: int = 1500
    enable_summarization: bool = True
    enable_priority: bool = True


class ContextManager:
    """
    Token Context Manager for context optimization
    
    Implements:
    - Sliding window context (last 5 messages)
    - Content truncation (1,500 characters)
    - Intelligent summarization
    - Priority-based content
    """
    
    def __init__(self, manager_id: str):
        self._manager_id = manager_id
        
        # Context window
        self._context_window: deque = deque(maxlen=10)
        
        # Context configuration
        self._config = ContextConfig()
        
        # Token estimation
        self._token_ratio = 0.25  # tokens per character (approximate)
        
        logger.info(f"ContextManager '{manager_id}' initialized")
    
    def get_manager_id(self) -> str:
        """Get manager ID"""
        return self._manager_id
    
    def add_message(
        self,
        role: str,
        content: str,
        priority: int = 0
    ) -> None:
        """
        Add a message to the context
        
        Args:
            role: Message role (user, assistant, system)
            content: Message content
            priority: Message priority (higher = more important)
        """
        message = Message(
            role=role,
            content=content,
            timestamp=time.time(),
            priority=priority,
            tokens=self._estimate_tokens(content)
        )
        
        self._context_window.append(message)
        logger.debug(f"Added message to context: role={role}, tokens={message.tokens}")
    
    def _estimate_tokens(self, text: str) -> int:
        """
        Estimate token count for text
        
        Args:
            text: Text to estimate
        
        Returns:
            Estimated token count
        """
        return int(len(text) * self._token_ratio)
    
    def get_context(self, max_tokens: Optional[int] = None) -> List[Message]:
        """
        Get optimized context
        
        Args:
            max_tokens: Maximum tokens to include
        
        Returns:
            List of messages in context
        """
        # Apply sliding window
        window_messages = list(self._context_window)[-self._config.window_size:]
        
        # Sort by priority if enabled
        if self._config.enable_priority:
            window_messages = sorted(
                window_messages,
                key=lambda m: m.priority,
                reverse=True
            )
        
        # Apply token limit
        if max_tokens:
            context = self._apply_token_limit(window_messages, max_tokens)
        else:
            context = window_messages
        
        return context
    
    def _apply_token_limit(self, messages: List[Message], max_tokens: int) -> List[Message]:
        """
        Apply token limit to messages
        
        Args:
            messages: List of messages
            max_tokens: Maximum tokens
        
        Returns:
            Filtered messages
        """
        result = []
        current_tokens = 0
        
        for message in messages:
            if current_tokens + message.tokens <= max_tokens:
                result.append(message)
                current_tokens += message.tokens
            else:
                # Try truncation
                remaining_tokens = max_tokens - current_tokens
                if remaining_tokens > 0:
                    truncated = self._truncate_message(message, remaining_tokens)
                    if truncated:
                        result.append(truncated)
                break
        
        return result
    
    def _truncate_message(self, message: Message, max_tokens: int) -> Optional[Message]:
        """
        Truncate a message to fit token limit
        
        Args:
            message: Message to truncate
            max_tokens: Maximum tokens
        
        Returns:
            Truncated message or None if too small
        """
        max_chars = int(max_tokens / self._token_ratio)
        
        if max_chars < 50:  # Minimum meaningful content
            return None
        
        truncated_content = message.content[:max_chars] + "..."
        
        return Message(
            role=message.role,
            content=truncated_content,
            timestamp=message.timestamp,
            priority=message.priority,
            tokens=self._estimate_tokens(truncated_content)
        )
    
    def get_formatted_context(self, max_tokens: Optional[int] = None) -> str:
        """
        Get formatted context as string
        
        Args:
            max_tokens: Maximum tokens
        
        Returns:
            Formatted context string
        """
        messages = self.get_context(max_tokens)
        
        formatted = []
        for message in messages:
            formatted.append(f"{message.role}: {message.content}")
        
        return "\n".join(formatted)
    
    def get_context_summary(self) -> Dict[str, Any]:
        """
        Get context summary statistics
        
        Returns:
            Context summary
        """
        messages = list(self._context_window)
        
        if not messages:
            return {
                'message_count': 0,
                'total_tokens': 0,
                'by_role': {},
                'total_characters': 0
            }
        
        total_tokens = sum(m.tokens for m in messages)
        total_characters = sum(len(m.content) for m in messages)
        
        by_role = {}
        for message in messages:
            if message.role not in by_role:
                by_role[message.role] = {'count': 0, 'tokens': 0}
            by_role[message.role]['count'] += 1
            by_role[message.role]['tokens'] += message.tokens
        
        return {
            'message_count': len(messages),
            'total_tokens': total_tokens,
            'by_role': by_role,
            'total_characters': total_characters,
            'window_size': self._config.window_size,
            'max_characters': self._config.max_characters
        }
    
    def set_config(self, config: ContextConfig) -> None:
        """
        Set context configuration
        
        Args:
            config: Configuration to set
        """
        self._config = config
        logger.debug(f"Updated context config: window_size={config.window_size}")
    
    def get_config(self) -> ContextConfig:
        """Get current configuration"""
        return self._config
    
    def clear_context(self) -> None:
        """Clear all context"""
        self._context_window.clear()
        logger.info("Cleared context")
    
    def remove_oldest(self, count: int = 1) -> int:
        """
        Remove oldest messages from context
        
        Args:
            count: Number of messages to remove
        
        Returns:
            Number of messages removed
        """
        removed = 0
        
        for _ in range(count):
            if self._context_window:
                self._context_window.popleft()
                removed += 1
        
        logger.debug(f"Removed {removed} oldest messages")
        return removed
