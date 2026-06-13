"""
Summarization Engine for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Summarization Engine
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.7.1: สร้าง Context Optimization
"""

import re
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class SummaryResult:
    """Summarization result"""
    original_text: str
    summary: str
    original_length: int
    summary_length: int
    compression_ratio: float
    quality_score: float
    retained_keys: List[str]


class SummarizationEngine:
    """
    Summarization Engine for intelligent text summarization
    
    Implements:
    - Intelligent summarization
    - Context preservation
    - Key information retention
    - Summary quality scoring
    """
    
    def __init__(self, engine_id: str):
        self._engine_id = engine_id
        
        # Key phrases to preserve
        self._key_phrases = [
            'important', 'critical', 'error', 'warning', 'note',
            'must', 'should', 'required', 'essential'
        ]
        
        # Summarization statistics
        self._statistics = {
            'total_summaries': 0,
            'total_original_length': 0,
            'total_summary_length': 0,
            'average_quality': 0.0
        }
        
        logger.info(f"SummarizationEngine '{engine_id}' initialized")
    
    def get_engine_id(self) -> str:
        """Get engine ID"""
        return self._engine_id
    
    def summarize(
        self,
        text: str,
        target_length: int = 500,
        preserve_keys: Optional[List[str]] = None
    ) -> SummaryResult:
        """
        Summarize text intelligently
        
        Args:
            text: Text to summarize
            target_length: Target summary length
            preserve_keys: Keys/phrases to preserve
        
        Returns:
            Summary result
        """
        original_length = len(text)
        
        # Extract key information
        key_info = self._extract_key_information(text, preserve_keys)
        
        # Build summary
        summary = self._build_summary(text, key_info, target_length)
        
        summary_length = len(summary)
        compression_ratio = summary_length / original_length if original_length > 0 else 1.0
        
        # Calculate quality score
        quality_score = self._calculate_quality_score(text, summary, key_info)
        
        # Update statistics
        self._statistics['total_summaries'] += 1
        self._statistics['total_original_length'] += original_length
        self._statistics['total_summary_length'] += summary_length
        
        result = SummaryResult(
            original_text=text,
            summary=summary,
            original_length=original_length,
            summary_length=summary_length,
            compression_ratio=compression_ratio,
            quality_score=quality_score,
            retained_keys=key_info['retained_keys']
        )
        
        logger.debug(f"Summarization: ratio={compression_ratio:.2f}, quality={quality_score:.2f}")
        
        return result
    
    def _extract_key_information(
        self,
        text: str,
        preserve_keys: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Extract key information from text
        
        Args:
            text: Text to analyze
            preserve_keys: Additional keys to preserve
        
        Returns:
            Key information dictionary
        """
        sentences = self._split_sentences(text)
        
        key_sentences = []
        retained_keys = []
        
        # Check for preserved keys
        all_keys = self._key_phrases + (preserve_keys or [])
        
        for sentence in sentences:
            sentence_lower = sentence.lower()
            
            # Check if sentence contains key phrases
            for key in all_keys:
                if key.lower() in sentence_lower:
                    key_sentences.append(sentence)
                    if key not in retained_keys:
                        retained_keys.append(key)
                    break
        
        # If no key sentences found, use first and last sentences
        if not key_sentences and sentences:
            key_sentences = [sentences[0]]
            if len(sentences) > 1:
                key_sentences.append(sentences[-1])
        
        return {
            'key_sentences': key_sentences,
            'retained_keys': retained_keys
        }
    
    def _split_sentences(self, text: str) -> List[str]:
        """
        Split text into sentences
        
        Args:
            text: Text to split
        
        Returns:
            List of sentences
        """
        # Simple sentence splitting
        sentences = re.split(r'(?<=[.!?])\s+', text)
        return [s.strip() for s in sentences if s.strip()]
    
    def _build_summary(
        self,
        original_text: str,
        key_info: Dict[str, Any],
        target_length: int
    ) -> str:
        """
        Build summary from key information
        
        Args:
            original_text: Original text
            key_info: Key information
            target_length: Target summary length
        
        Returns:
            Summary text
        """
        key_sentences = key_info['key_sentences']
        
        if not key_sentences:
            # Fallback: truncate original text
            summary = original_text[:target_length]
            if len(original_text) > target_length:
                summary += "..."
            return summary
        
        # Build summary from key sentences
        summary = " ".join(key_sentences)
        
        # Truncate if too long
        if len(summary) > target_length:
            summary = summary[:target_length]
            summary = summary.rsplit(' ', 1)[0] + "..."
        
        return summary
    
    def _calculate_quality_score(
        self,
        original_text: str,
        summary: str,
        key_info: Dict[str, Any]
    ) -> float:
        """
        Calculate summary quality score
        
        Args:
            original_text: Original text
            summary: Summary text
            key_info: Key information
        
        Returns:
            Quality score (0-1)
        """
        score = 0.0
        
        # Length preservation (0-0.3)
        original_length = len(original_text)
        summary_length = len(summary)
        length_ratio = summary_length / original_length if original_length > 0 else 0
        
        # Ideal ratio is 0.2-0.5
        if 0.2 <= length_ratio <= 0.5:
            score += 0.3
        elif 0.1 <= length_ratio < 0.2 or 0.5 < length_ratio <= 0.7:
            score += 0.2
        elif length_ratio > 0.7:
            score += 0.1
        
        # Key information preservation (0-0.4)
        retained_keys = key_info['retained_keys']
        if retained_keys:
            score += 0.4
        elif summary_length > 0:
            score += 0.2
        
        # Sentence structure (0-0.3)
        if summary and summary[0].isupper() and summary[-1] in '.!?':
            score += 0.3
        elif summary:
            score += 0.15
        
        return score
    
    def summarize_conversation(
        self,
        messages: List[Dict[str, str]],
        max_messages: int = 5
    ) -> Dict[str, Any]:
        """
        Summarize conversation context
        
        Args:
            messages: List of messages with 'role' and 'content'
            max_messages: Maximum messages to include
        
        Returns:
            Summarized conversation
        """
        # Take last N messages
        recent_messages = messages[-max_messages:]
        
        # Summarize each message if needed
        summarized = []
        for msg in recent_messages:
            content = msg.get('content', '')
            
            if len(content) > 200:
                summary_result = self.summarize(content, target_length=150)
                content = summary_result.summary
            
            summarized.append({
                'role': msg.get('role'),
                'content': content
            })
        
        return {
            'messages': summarized,
            'original_count': len(messages),
            'summarized_count': len(summarized)
        }
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get summarization statistics"""
        total = self._statistics['total_summaries']
        
        if total == 0:
            return {
                'total_summaries': 0,
                'average_compression_ratio': 0.0,
                'average_quality': 0.0
            }
        
        avg_ratio = (
            self._statistics['total_summary_length'] /
            self._statistics['total_original_length']
            if self._statistics['total_original_length'] > 0 else 0.0
        )
        
        return {
            'total_summaries': total,
            'total_original_length': self._statistics['total_original_length'],
            'total_summary_length': self._statistics['total_summary_length'],
            'average_compression_ratio': avg_ratio,
            'average_quality': self._statistics['average_quality']
        }
    
    def reset_statistics(self) -> None:
        """Reset summarization statistics"""
        self._statistics = {
            'total_summaries': 0,
            'total_original_length': 0,
            'total_summary_length': 0,
            'average_quality': 0.0
        }
        logger.info("Reset summarization statistics")
