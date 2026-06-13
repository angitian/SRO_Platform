"""
Domain Adapters for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Domain Adapters
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.4.1: สร้าง Enhanced SRO Extraction
"""

from typing import Dict, Any, Optional, List
from abc import ABC, abstractmethod
import logging

logger = logging.getLogger(__name__)


class DomainAdapter(ABC):
    """Base class for domain-specific adapters"""
    
    def __init__(self, domain_name: str):
        self._domain_name = domain_name
        self._domain_patterns: Dict[str, List[str]] = {}
        self._domain_keywords: Dict[str, float] = {}
        
        logger.debug(f"DomainAdapter initialized for domain '{domain_name}'")
    
    @abstractmethod
    def adapt_text(self, text: str) -> str:
        """
        Adapt text for domain-specific extraction
        
        Args:
            text: Input text to adapt
        
        Returns:
            Adapted text
        """
        pass
    
    @abstractmethod
    def validate_sro(self, sro: Dict[str, Any]) -> bool:
        """
        Validate SRO for domain
        
        Args:
            sro: SRO to validate
        
        Returns:
            True if valid for domain
        """
        pass
    
    @abstractmethod
    def enhance_sro(self, sro: Dict[str, Any]) -> Dict[str, Any]:
        """
        Enhance SRO with domain-specific attributes
        
        Args:
            sro: SRO to enhance
        
        Returns:
            Enhanced SRO
        """
        pass
    
    def get_domain_name(self) -> str:
        """Get domain name"""
        return self._domain_name
    
    def add_pattern(self, pattern_name: str, patterns: List[str]) -> None:
        """
        Add extraction pattern for domain
        
        Args:
            pattern_name: Pattern name
            patterns: List of pattern strings
        """
        self._domain_patterns[pattern_name] = patterns
        logger.debug(f"Added pattern '{pattern_name}' for domain '{self._domain_name}'")
    
    def add_keyword(self, keyword: str, weight: float) -> None:
        """
        Add domain keyword with weight
        
        Args:
            keyword: Keyword string
            weight: Keyword weight
        """
        self._domain_keywords[keyword] = weight
        logger.debug(f"Added keyword '{keyword}' (weight={weight}) for domain '{self._domain_name}'")


class KRUAdapter(DomainAdapter):
    """
    KRU Domain Adapter
    
    Adapter for KRU (Knowledge Representation Unit) domain
    """
    
    def __init__(self):
        super().__init__("KRU")
        
        # KRU-specific patterns
        self.add_pattern('learning_objective', [
            r'students will be able to',
            r'learners can',
            r'understand the concept of',
            r'demonstrate knowledge of'
        ])
        
        self.add_pattern('assessment', [
            r'assess student',
            r'evaluate learner',
            r'measure understanding',
            r'test knowledge'
        ])
        
        # KRU-specific keywords
        self.add_keyword('student', 1.0)
        self.add_keyword('learner', 1.0)
        self.add_keyword('knowledge', 0.9)
        self.add_keyword('understanding', 0.9)
        self.add_keyword('assessment', 0.8)
        self.add_keyword('objective', 0.8)
    
    def adapt_text(self, text: str) -> str:
        """Adapt text for KRU domain"""
        # Normalize text for KRU extraction
        adapted = text.lower()
        
        # Replace common KRU terms
        replacements = {
            'pupil': 'student',
            'trainee': 'learner',
            'exam': 'assessment',
            'test': 'assessment'
        }
        
        for old, new in replacements.items():
            adapted = adapted.replace(old, new)
        
        return adapted
    
    def validate_sro(self, sro: Dict[str, Any]) -> bool:
        """Validate SRO for KRU domain"""
        text = sro.get('text', '').lower()
        
        # Check for KRU-specific keywords
        has_keyword = any(keyword in text for keyword in self._domain_keywords.keys())
        
        # Check for appropriate structure
        words = text.split()
        has_verb = any(word in ['will', 'can', 'should', 'must'] for word in words)
        
        return has_keyword and has_verb
    
    def enhance_sro(self, sro: Dict[str, Any]) -> Dict[str, Any]:
        """Enhance SRO with KRU-specific attributes"""
        enhanced = sro.copy()
        
        text = sro.get('text', '')
        
        # Add KRU-specific attributes
        enhanced['domain'] = 'KRU'
        enhanced['kru_type'] = self._classify_kru_type(text)
        enhanced['kru_level'] = self._determine_kru_level(text)
        
        return enhanced
    
    def _classify_kru_type(self, text: str) -> str:
        """Classify KRU type from text"""
        text_lower = text.lower()
        
        if any(word in text_lower for word in ['assess', 'evaluate', 'measure', 'test']):
            return 'assessment'
        elif any(word in text_lower for word in ['learn', 'understand', 'comprehend', 'know']):
            return 'learning_objective'
        elif any(word in text_lower for word in ['demonstrate', 'show', 'perform', 'apply']):
            return 'skill'
        else:
            return 'knowledge'
    
    def _determine_kru_level(self, text: str) -> str:
        """Determine KRU cognitive level"""
        text_lower = text.lower()
        
        # Bloom's taxonomy levels
        if any(word in text_lower for word in ['remember', 'identify', 'list']):
            return 'remember'
        elif any(word in text_lower for word in ['understand', 'explain', 'describe']):
            return 'understand'
        elif any(word in text_lower for word in ['apply', 'use', 'implement']):
            return 'apply'
        elif any(word in text_lower for word in ['analyze', 'compare', 'differentiate']):
            return 'analyze'
        elif any(word in text_lower for word in ['evaluate', 'assess', 'judge']):
            return 'evaluate'
        elif any(word in text_lower for word in ['create', 'design', 'construct']):
            return 'create'
        else:
            return 'understand'


class PaperAdapter(DomainAdapter):
    """
    Paper Domain Adapter
    
    Adapter for academic paper domain
    """
    
    def __init__(self):
        super().__init__("Paper")
        
        # Paper-specific patterns
        self.add_pattern('research_objective', [
            r'this study aims to',
            r'the purpose of this research',
            r'we investigate',
            r'this paper examines'
        ])
        
        self.add_pattern('hypothesis', [
            r'we hypothesize that',
            r'we propose that',
            r'we expect that',
            r'our hypothesis is'
        ])
        
        # Paper-specific keywords
        self.add_keyword('study', 1.0)
        self.add_keyword('research', 1.0)
        self.add_keyword('investigate', 0.9)
        self.add_keyword('analyze', 0.9)
        self.add_keyword('hypothesis', 0.8)
        self.add_keyword('method', 0.8)
    
    def adapt_text(self, text: str) -> str:
        """Adapt text for Paper domain"""
        # Normalize text for paper extraction
        adapted = text.lower()
        
        # Replace common academic terms
        replacements = {
            'article': 'paper',
            'manuscript': 'paper',
            'experiment': 'study',
            'investigation': 'research'
        }
        
        for old, new in replacements.items():
            adapted = adapted.replace(old, new)
        
        return adapted
    
    def validate_sro(self, sro: Dict[str, Any]) -> bool:
        """Validate SRO for Paper domain"""
        text = sro.get('text', '').lower()
        
        # Check for paper-specific keywords
        has_keyword = any(keyword in text for keyword in self._domain_keywords.keys())
        
        # Check for academic structure
        words = text.split()
        has_academic_verb = any(word in ['investigates', 'examines', 'explores', 'analyzes'] for word in words)
        
        return has_keyword and has_academic_verb
    
    def enhance_sro(self, sro: Dict[str, Any]) -> Dict[str, Any]:
        """Enhance SRO with Paper-specific attributes"""
        enhanced = sro.copy()
        
        text = sro.get('text', '')
        
        # Add Paper-specific attributes
        enhanced['domain'] = 'Paper'
        enhanced['paper_type'] = self._classify_paper_type(text)
        enhanced['methodology'] = self._infer_methodology(text)
        
        return enhanced
    
    def _classify_paper_type(self, text: str) -> str:
        """Classify paper type from text"""
        text_lower = text.lower()
        
        if any(word in text_lower for word in ['experiment', 'empirical', 'data', 'result']):
            return 'empirical'
        elif any(word in text_lower for word in ['theory', 'framework', 'model', 'conceptual']):
            return 'theoretical'
        elif any(word in text_lower for word in ['review', 'survey', 'literature', 'meta-analysis']):
            return 'review'
        elif any(word in text_lower for word in ['case study', 'qualitative', 'interview']):
            return 'case_study'
        else:
            return 'general'
    
    def _infer_methodology(self, text: str) -> str:
        """Infer methodology from text"""
        text_lower = text.lower()
        
        if any(word in text_lower for word in ['quantitative', 'statistical', 'numerical']):
            return 'quantitative'
        elif any(word in text_lower for word in ['qualitative', 'interview', 'observation']):
            return 'qualitative'
        elif any(word in text_lower for word in ['mixed', 'both']):
            return 'mixed_method'
        else:
            return 'unspecified'


class AdapterRegistry:
    """
    Registry for domain adapters
    """
    
    def __init__(self):
        self._adapters: Dict[str, DomainAdapter] = {}
        
        # Register default adapters
        self.register_adapter(KRUAdapter())
        self.register_adapter(PaperAdapter())
        
        logger.info("AdapterRegistry initialized with default adapters")
    
    def register_adapter(self, adapter: DomainAdapter) -> None:
        """
        Register a domain adapter
        
        Args:
            adapter: Adapter to register
        """
        self._adapters[adapter.get_domain_name()] = adapter
        logger.debug(f"Registered adapter for domain '{adapter.get_domain_name()}'")
    
    def unregister_adapter(self, domain_name: str) -> bool:
        """
        Unregister a domain adapter
        
        Args:
            domain_name: Domain name
        
        Returns:
            True if adapter was unregistered
        """
        if domain_name in self._adapters:
            del self._adapters[domain_name]
            logger.debug(f"Unregistered adapter for domain '{domain_name}'")
            return True
        return False
    
    def get_adapter(self, domain_name: str) -> Optional[DomainAdapter]:
        """
        Get adapter for domain
        
        Args:
            domain_name: Domain name
        
        Returns:
            Adapter or None if not found
        """
        return self._adapters.get(domain_name)
    
    def get_available_domains(self) -> List[str]:
        """Get list of available domains"""
        return list(self._adapters.keys())
    
    def register_custom_adapter(self, domain_name: str, adapter: DomainAdapter) -> None:
        """
        Register a custom domain adapter
        
        Args:
            domain_name: Domain name
            adapter: Custom adapter
        """
        self._adapters[domain_name] = adapter
        logger.info(f"Registered custom adapter for domain '{domain_name}'")
