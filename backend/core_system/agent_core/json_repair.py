"""
JSON Repair System for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - JSON Repair System
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.4.2: สร้าง JSON Repair System
"""

import json
import re
from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)


class JSONRepairSystem:
    """
    JSON Repair System
    
    Implements:
    - Pattern-based repair
    - Semantic validation
    - Fallback strategies
    - Learning mechanisms
    """
    
    def __init__(self, system_id: str):
        self._system_id = system_id
        
        # Repair statistics
        self._repair_stats = {
            'total_repairs': 0,
            'successful_repairs': 0,
            'pattern_repairs': 0,
            'fallback_repairs': 0,
            'failed_repairs': 0
        }
        
        # Learning data
        self._repair_history: List[Dict[str, Any]] = []
        self._pattern_frequencies: Dict[str, int] = {}
        
        # Fallback strategies
        self._fallback_strategies = [
            'minimal_fix',
            'aggressive_fix',
            'reconstruct'
        ]
        
        logger.info(f"JSONRepairSystem '{system_id}' initialized")
    
    def get_system_id(self) -> str:
        """Get system ID"""
        return self._system_id
    
    async def repair_json(
        self,
        json_string: str,
        fallback_strategy: str = "minimal_fix"
    ) -> Dict[str, Any]:
        """
        Attempt to repair malformed JSON
        
        Args:
            json_string: Malformed JSON string
            fallback_strategy: Fallback strategy to use
        
        Returns:
            Repair result
        """
        self._repair_stats['total_repairs'] += 1
        
        # Try parsing first
        try:
            parsed = json.loads(json_string)
            return {
                'success': True,
                'repaired': False,
                'data': parsed,
                'original': json_string
            }
        except json.JSONDecodeError:
            pass
        
        # Apply pattern-based repair
        repaired = self._pattern_based_repair(json_string)
        
        # Try parsing repaired version
        try:
            parsed = json.loads(repaired)
            self._repair_stats['successful_repairs'] += 1
            self._repair_stats['pattern_repairs'] += 1
            
            # Record successful repair
            self._record_repair(json_string, repaired, True, 'pattern')
            
            return {
                'success': True,
                'repaired': True,
                'data': parsed,
                'repaired_json': repaired,
                'method': 'pattern'
            }
        except json.JSONDecodeError:
            pass
        
        # Apply fallback strategy
        fallback_result = await self._apply_fallback(json_string, fallback_strategy)
        
        if fallback_result['success']:
            self._repair_stats['successful_repairs'] += 1
            self._repair_stats['fallback_repairs'] += 1
            self._record_repair(json_string, fallback_result['repaired_json'], True, fallback_strategy)
        else:
            self._repair_stats['failed_repairs'] += 1
            self._record_repair(json_string, '', False, fallback_strategy)
        
        return fallback_result
    
    def _pattern_based_repair(self, json_string: str) -> str:
        """
        Apply pattern-based repair
        
        Args:
            json_string: Malformed JSON string
        
        Returns:
            Repaired JSON string
        """
        repaired = json_string
        
        # Pattern 1: Fix missing quotes around keys
        repaired = re.sub(r'(\w+)\s*:', r'"\1":', repaired)
        
        # Pattern 2: Fix trailing commas
        repaired = re.sub(r',\s*}', '}', repaired)
        repaired = re.sub(r',\s*\]', ']', repaired)
        
        # Pattern 3: Fix single quotes to double quotes
        repaired = repaired.replace("'", '"')
        
        # Pattern 4: Fix missing commas between objects
        repaired = re.sub(r'}\s*{', '},{', repaired)
        repaired = re.sub(r']\s*\[', '],[', repaired)
        
        # Pattern 5: Fix unquoted string values
        repaired = re.sub(r':\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*([,\]}])', r': "\1"\2', repaired)
        
        # Pattern 6: Fix boolean values (true/false without quotes)
        repaired = re.sub(r':\s*true\s*([,\]}])', r': true\1', repaired)
        repaired = re.sub(r':\s*false\s*([,\]}])', r': false\1', repaired)
        repaired = re.sub(r':\s*null\s*([,\]}])', r': null\1', repaired)
        
        # Pattern 7: Fix numeric values
        repaired = re.sub(r':\s*(\d+)\s*([,\]}])', r': \1\2', repaired)
        
        return repaired
    
    async def _apply_fallback(self, json_string: str, strategy: str) -> Dict[str, Any]:
        """
        Apply fallback repair strategy
        
        Args:
            json_string: Malformed JSON string
            strategy: Fallback strategy
        
        Returns:
            Repair result
        """
        if strategy == 'minimal_fix':
            repaired = self._minimal_fix(json_string)
        elif strategy == 'aggressive_fix':
            repaired = self._aggressive_fix(json_string)
        elif strategy == 'reconstruct':
            repaired = self._reconstruct(json_string)
        else:
            repaired = self._minimal_fix(json_string)
        
        # Try parsing
        try:
            parsed = json.loads(repaired)
            return {
                'success': True,
                'repaired': True,
                'data': parsed,
                'repaired_json': repaired,
                'method': strategy
            }
        except json.JSONDecodeError:
            return {
                'success': False,
                'repaired': False,
                'error': 'Fallback repair failed',
                'method': strategy
            }
    
    def _minimal_fix(self, json_string: str) -> str:
        """Minimal fix - only apply basic corrections"""
        repaired = json_string
        
        # Remove extra whitespace
        repaired = re.sub(r'\s+', ' ', repaired)
        
        # Fix quotes
        repaired = repaired.replace("'", '"')
        
        # Fix trailing commas
        repaired = re.sub(r',\s*}', '}', repaired)
        repaired = re.sub(r',\s*\]', ']', repaired)
        
        return repaired.strip()
    
    def _aggressive_fix(self, json_string: str) -> str:
        """Aggressive fix - apply all possible corrections"""
        repaired = self._pattern_based_repair(json_string)
        
        # Additional aggressive fixes
        # Fix missing closing braces/brackets
        open_braces = repaired.count('{')
        close_braces = repaired.count('}')
        if open_braces > close_braces:
            repaired += '}' * (open_braces - close_braces)
        
        open_brackets = repaired.count('[')
        close_brackets = repaired.count(']')
        if open_brackets > close_brackets:
            repaired += ']' * (open_brackets - close_brackets)
        
        # Fix missing colons
        repaired = re.sub(r'"\s*"', '":"', repaired)
        
        return repaired
    def _reconstruct(self, json_string: str) -> str:
        """Reconstruct JSON from fragments"""
        # Extract key-value pairs using regex
        pairs = re.findall(r'["\']?([^"\':\s]+)["\']?\s*:\s*["\']?([^"\':,\s}]+)["\']?', json_string)
        
        if not pairs:
            # Return empty object if no pairs found
            return '{}'
        
        # Reconstruct as simple object
        reconstructed = '{'
        for i, (key, value) in enumerate(pairs):
            if i > 0:
                reconstructed += ','
            reconstructed += f'"{key}":"{value}"'
        reconstructed += '}'
        
        return reconstructed
    
    def _record_repair(self, original: str, repaired: str, success: bool, method: str) -> None:
        """
        Record repair for learning
        
        Args:
            original: Original JSON string
            repaired: Repaired JSON string
            success: Whether repair was successful
            method: Repair method used
        """
        repair_record = {
            'original': original,
            'repaired': repaired,
            'success': success,
            'method': method,
            'timestamp': self._get_timestamp()
        }
        
        self._repair_history.append(repair_record)
        
        # Update pattern frequencies
        if success:
            pattern = self._identify_pattern(original)
            self._pattern_frequencies[pattern] = self._pattern_frequencies.get(pattern, 0) + 1
        
        # Keep history manageable
        if len(self._repair_history) > 1000:
            self._repair_history.pop(0)
    
    def _identify_pattern(self, json_string: str) -> str:
        """
        Identify error pattern in JSON
        
        Args:
            json_string: JSON string to analyze
        
        Returns:
            Pattern identifier
        """
        if "'" in json_string:
            return 'single_quotes'
        elif re.search(r'\w+\s*:', json_string):
            return 'unquoted_keys'
        elif json_string.rstrip().endswith(','):
            return 'trailing_comma'
        elif '{' not in json_string or '}' not in json_string:
            return 'missing_braces'
        else:
            return 'unknown'
    
    def _get_timestamp(self) -> float:
        """Get current timestamp"""
        import time
        return time.time()
    
    def get_repair_stats(self) -> Dict[str, Any]:
        """Get repair statistics"""
        total = self._repair_stats['total_repairs']
        success_rate = (self._repair_stats['successful_repairs'] / total * 100) if total > 0 else 0.0
        
        return {
            'total_repairs': total,
            'successful_repairs': self._repair_stats['successful_repairs'],
            'success_rate': success_rate,
            'pattern_repairs': self._repair_stats['pattern_repairs'],
            'fallback_repairs': self._repair_stats['fallback_repairs'],
            'failed_repairs': self._repair_stats['failed_repairs'],
            'common_patterns': dict(sorted(self._pattern_frequencies.items(), key=lambda x: x[1], reverse=True)[:5])
        }
    
    def get_repair_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get repair history
        
        Args:
            limit: Maximum number of entries to return
        
        Returns:
            Repair history
        """
        return self._repair_history[-limit:]
    
    def reset_stats(self) -> None:
        """Reset repair statistics"""
        self._repair_stats = {
            'total_repairs': 0,
            'successful_repairs': 0,
            'pattern_repairs': 0,
            'fallback_repairs': 0,
            'failed_repairs': 0
        }
        logger.info(f"Reset repair stats for system '{self._system_id}'")
