"""
Repair Patterns for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Repair Patterns
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.4.2: สร้าง JSON Repair System
"""

import re
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class RepairPattern:
    """Repair pattern definition"""
    pattern_id: str
    name: str
    regex_pattern: str
    replacement: str
    description: str
    frequency: int = 0
    success_rate: float = 1.0


class RepairPatterns:
    """
    Repair Patterns Manager
    
    Implements:
    - Common error patterns
    - Pattern matching
    - Automated fixes
    - Pattern learning
    """
    
    def __init__(self):
        # Pattern registry
        self._patterns: Dict[str, RepairPattern] = {}
        
        # Initialize common patterns
        self._initialize_common_patterns()
        
        # Pattern learning data
        self._learning_data: Dict[str, List[bool]] = {}  # pattern_id -> list of success/failure
        
        logger.info("RepairPatterns initialized with common patterns")
    
    def _initialize_common_patterns(self) -> None:
        """Initialize common JSON error patterns"""
        common_patterns = [
            RepairPattern(
                pattern_id="single_quotes",
                name="Single Quotes to Double Quotes",
                regex_pattern=r"'([^']*)'",
                replacement=r'"\1"',
                description="Convert single quotes to double quotes"
            ),
            RepairPattern(
                pattern_id="unquoted_keys",
                name="Unquoted Keys",
                regex_pattern=r'(\w+)\s*:',
                replacement=r'"\1":',
                description="Add quotes around unquoted keys"
            ),
            RepairPattern(
                pattern_id="trailing_comma_object",
                name="Trailing Comma in Object",
                regex_pattern=r',\s*}',
                replacement=r'}',
                description="Remove trailing comma in object"
            ),
            RepairPattern(
                pattern_id="trailing_comma_array",
                name="Trailing Comma in Array",
                regex_pattern=r',\s*\]',
                replacement=r']',
                description="Remove trailing comma in array"
            ),
            RepairPattern(
                pattern_id="missing_comma_objects",
                name="Missing Comma Between Objects",
                regex_pattern=r'}\s*{',
                replacement=r'},{',
                description="Add comma between objects"
            ),
            RepairPattern(
                pattern_id="missing_comma_arrays",
                name="Missing Comma Between Arrays",
                regex_pattern=r']\s*\[',
                replacement=r'],[',
                description="Add comma between arrays"
            ),
            RepairPattern(
                pattern_id="unquoted_string_values",
                name="Unquoted String Values",
                regex_pattern=r':\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*([,\]}])',
                replacement=r': "\1"\2',
                description="Add quotes around unquoted string values"
            ),
            RepairPattern(
                pattern_id="boolean_true",
                name="Boolean True",
                regex_pattern=r':\s*true\b',
                replacement=r': true',
                description="Fix boolean true (ensure no quotes)"
            ),
            RepairPattern(
                pattern_id="boolean_false",
                name="Boolean False",
                regex_pattern=r':\s*false\b',
                replacement=r': false',
                description="Fix boolean false (ensure no quotes)"
            ),
            RepairPattern(
                pattern_id="null_value",
                name="Null Value",
                regex_pattern=r':\s*null\b',
                replacement=r': null',
                description="Fix null value (ensure no quotes)"
            ),
            RepairPattern(
                pattern_id="extra_whitespace",
                name="Extra Whitespace",
                regex_pattern=r'\s+',
                replacement=r' ',
                description="Remove extra whitespace"
            ),
            RepairPattern(
                pattern_id="missing_colon",
                name="Missing Colon",
                regex_pattern=r'"([^"]+)"\s*"([^"]+)"',
                replacement=r'"\1":"\2"',
                description="Add missing colon between key and value"
            )
        ]
        
        for pattern in common_patterns:
            self.register_pattern(pattern)
    
    def register_pattern(self, pattern: RepairPattern) -> None:
        """
        Register a repair pattern
        
        Args:
            pattern: Pattern to register
        """
        self._patterns[pattern.pattern_id] = pattern
        logger.debug(f"Registered pattern '{pattern.pattern_id}'")
    
    def unregister_pattern(self, pattern_id: str) -> bool:
        """
        Unregister a pattern
        
        Args:
            pattern_id: Pattern identifier
        
        Returns:
            True if pattern was unregistered
        """
        if pattern_id in self._patterns:
            del self._patterns[pattern_id]
            logger.debug(f"Unregistered pattern '{pattern_id}'")
            return True
        return False
    
    def match_patterns(self, json_string: str) -> List[Dict[str, Any]]:
        """
        Match patterns against JSON string
        
        Args:
            json_string: JSON string to match
        
        Returns:
            List of matched patterns
        """
        matches = []
        
        for pattern_id, pattern in self._patterns.items():
            if re.search(pattern.regex_pattern, json_string):
                matches.append({
                    'pattern_id': pattern_id,
                    'name': pattern.name,
                    'description': pattern.description,
                    'frequency': pattern.frequency,
                    'success_rate': pattern.success_rate
                })
        
        return matches
    
    def apply_pattern(self, pattern_id: str, json_string: str) -> str:
        """
        Apply a specific pattern to JSON string
        
        Args:
            pattern_id: Pattern identifier
            json_string: JSON string to repair
        
        Returns:
            Repaired JSON string
        """
        pattern = self._patterns.get(pattern_id)
        if not pattern:
            logger.warning(f"Pattern '{pattern_id}' not found")
            return json_string
        
        repaired = re.sub(pattern.regex_pattern, pattern.replacement, json_string)
        
        # Update frequency
        pattern.frequency += 1
        
        logger.debug(f"Applied pattern '{pattern_id}' to JSON string")
        
        return repaired
    
    def apply_all_patterns(self, json_string: str, priority_order: Optional[List[str]] = None) -> str:
        """
        Apply all patterns to JSON string
        
        Args:
            json_string: JSON string to repair
            priority_order: Optional priority order for patterns
        
        Returns:
            Repaired JSON string
        """
        repaired = json_string
        
        # Determine pattern order
        if priority_order:
            pattern_order = [pid for pid in priority_order if pid in self._patterns]
            remaining = [pid for pid in self._patterns if pid not in priority_order]
            pattern_order.extend(remaining)
        else:
            # Order by frequency and success rate
            pattern_order = sorted(
                self._patterns.keys(),
                key=lambda x: (self._patterns[x].frequency * self._patterns[x].success_rate),
                reverse=True
            )
        
        # Apply patterns in order
        for pattern_id in pattern_order:
            repaired = self.apply_pattern(pattern_id, repaired)
        
        return repaired
    
    def learn_from_repair(self, pattern_id: str, success: bool) -> None:
        """
        Learn from repair result
        
        Args:
            pattern_id: Pattern identifier
            success: Whether repair was successful
        """
        if pattern_id not in self._learning_data:
            self._learning_data[pattern_id] = []
        
        self._learning_data[pattern_id].append(success)
        
        # Update success rate
        if pattern_id in self._patterns:
            pattern = self._patterns[pattern_id]
            successes = self._learning_data[pattern_id].count(True)
            total = len(self._learning_data[pattern_id])
            pattern.success_rate = successes / total if total > 0 else 1.0
        
        logger.debug(f"Learned from repair of pattern '{pattern_id}': success={success}")
    
    def add_custom_pattern(
        self,
        pattern_id: str,
        name: str,
        regex_pattern: str,
        replacement: str,
        description: str
    ) -> None:
        """
        Add a custom repair pattern
        
        Args:
            pattern_id: Pattern identifier
            name: Pattern name
            regex_pattern: Regex pattern to match
            replacement: Replacement string
            description: Pattern description
        """
        pattern = RepairPattern(
            pattern_id=pattern_id,
            name=name,
            regex_pattern=regex_pattern,
            replacement=replacement,
            description=description
        )
        
        self.register_pattern(pattern)
        logger.info(f"Added custom pattern '{pattern_id}'")
    
    def get_pattern(self, pattern_id: str) -> Optional[RepairPattern]:
        """
        Get pattern by ID
        
        Args:
            pattern_id: Pattern identifier
        
        Returns:
            Pattern or None if not found
        """
        return self._patterns.get(pattern_id)
    
    def get_all_patterns(self) -> List[RepairPattern]:
        """Get all registered patterns"""
        return list(self._patterns.values())
    
    def get_pattern_stats(self) -> Dict[str, Any]:
        """Get pattern statistics"""
        stats = {
            'total_patterns': len(self._patterns),
            'total_applications': sum(p.frequency for p in self._patterns.values()),
            'average_success_rate': 0.0,
            'top_patterns': []
        }
        
        if self._patterns:
            stats['average_success_rate'] = sum(p.success_rate for p in self._patterns.values()) / len(self._patterns)
            stats['top_patterns'] = sorted(
                self._patterns.values(),
                key=lambda p: p.frequency * p.success_rate,
                reverse=True
            )[:5]
        
        return stats
    
    def reset_learning_data(self) -> None:
        """Reset learning data for all patterns"""
        self._learning_data.clear()
        for pattern in self._patterns.values():
            pattern.success_rate = 1.0
            pattern.frequency = 0
        
        logger.info("Reset learning data for all patterns")
