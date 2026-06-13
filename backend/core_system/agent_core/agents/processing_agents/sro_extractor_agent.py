"""
SRO Extractor Processing Agent for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - SRO Extractor Agent
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.2.3: สร้าง Processing Agents
"""

from typing import Dict, Any, Optional
import logging

from .base_processing_agent import BaseProcessingAgent

logger = logging.getLogger(__name__)


class SROExtractorAgent(BaseProcessingAgent):
    """
    SRO Extraction Specialist Agent
    
    Implements:
    - SRO extraction from text
    - Domain-specific extraction patterns
    - Learning objective identification
    - Assessment relationship extraction
    """
    
    def __init__(
        self,
        agent_id: str,
        extraction_domain: Optional[str] = None,
        domain_knowledge: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            agent_id=agent_id,
            processing_type="sro_extraction",
            domain_knowledge=domain_knowledge
        )
        
        self._extraction_domain = extraction_domain or "general"
        
        # Add SRO-specific domain knowledge
        self._domain_knowledge.update({
            'sro_types': ['learning_objective', 'assessment', 'competency', 'standard'],
            'extraction_patterns': ['verb_noun', 'action_outcome', 'criteria_level'],
            'quality_indicators': ['measurable', 'observable', 'achievable', 'relevant']
        })
        
        logger.info(f"SROExtractorAgent '{agent_id}' initialized for domain '{extraction_domain}'")
    
    def _validate_input(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate SRO extraction input"""
        errors = []
        
        if 'text' not in data:
            errors.append("Missing 'text' field in input")
        
        if 'text' in data and len(data['text']) < 10:
            errors.append("Text too short for extraction")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors
        }
    
    async def _apply_algorithm(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Apply SRO extraction algorithm"""
        text = data.get('text', '')
        context = data.get('context', {})
        
        # Extract SROs using domain-specific patterns
        sros = self._extract_sros(text, context)
        
        return {
            'sros': sros,
            'extraction_count': len(sros),
            'domain': self._extraction_domain,
            'confidence_scores': [sro.get('confidence', 0.0) for sro in sros]
        }
    
    def _extract_sros(self, text: str, context: Dict[str, Any]) -> list:
        """
        Extract SROs from text
        
        Args:
            text: Input text
            context: Extraction context
        
        Returns:
            List of extracted SROs
        """
        # Simplified SRO extraction - in real implementation, use NLP/ML
        sros = []
        
        sentences = text.split('.')
        for i, sentence in enumerate(sentences):
            if len(sentence.strip()) < 10:
                continue
            
            # Simple pattern matching for SRO-like sentences
            sro = {
                'id': f"sro_{i}",
                'text': sentence.strip(),
                'type': self._classify_sro_type(sentence),
                'confidence': self._calculate_extraction_confidence(sentence),
                'attributes': self._extract_attributes(sentence)
            }
            
            if sro['confidence'] > 0.5:
                sros.append(sro)
        
        return sros
    
    def _classify_sro_type(self, sentence: str) -> str:
        """Classify SRO type from sentence"""
        sentence_lower = sentence.lower()
        
        if any(word in sentence_lower for word in ['learn', 'understand', 'comprehend']):
            return 'learning_objective'
        elif any(word in sentence_lower for word in ['assess', 'evaluate', 'measure']):
            return 'assessment'
        elif any(word in sentence_lower for word in ['competent', 'skill', 'ability']):
            return 'competency'
        else:
            return 'standard'
    
    def _calculate_extraction_confidence(self, sentence: str) -> float:
        """Calculate confidence score for extracted SRO"""
        confidence = 0.5
        
        # Check for quality indicators
        quality_indicators = self._domain_knowledge.get('quality_indicators', [])
        for indicator in quality_indicators:
            if indicator in sentence.lower():
                confidence += 0.1
        
        # Check for structure
        if len(sentence.split()) > 5:
            confidence += 0.1
        
        return min(confidence, 1.0)
    
    def _extract_attributes(self, sentence: str) -> Dict[str, Any]:
        """Extract attributes from SRO"""
        return {
            'verb': self._extract_verb(sentence),
            'object': self._extract_object(sentence),
            'conditions': self._extract_conditions(sentence)
        }
    
    def _extract_verb(self, sentence: str) -> str:
        """Extract verb from sentence"""
        words = sentence.split()
        if words:
            return words[0]
        return ""
    
    def _extract_object(self, sentence: str) -> str:
        """Extract object from sentence"""
        words = sentence.split()
        if len(words) > 1:
            return ' '.join(words[1:])
        return ""
    
    def _extract_conditions(self, sentence: str) -> list:
        """Extract conditions from sentence"""
        conditions = []
        
        if 'if' in sentence.lower():
            conditions.append('conditional')
        if 'when' in sentence.lower():
            conditions.append('temporal')
        
        return conditions
    
    def _quality_assurance(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """Perform quality assurance on SRO extraction"""
        sros = result.get('sros', [])
        issues = []
        
        # Check for low-confidence extractions
        low_confidence = [sro for sro in sros if sro.get('confidence', 0.0) < 0.6]
        if low_confidence:
            issues.append(f"{len(low_confidence)} low-confidence SROs")
        
        # Check for duplicate SROs
        sro_texts = [sro.get('text', '') for sro in sros]
        if len(sro_texts) != len(set(sro_texts)):
            issues.append("Duplicate SROs detected")
        
        # Calculate overall quality score
        quality_score = 1.0
        if issues:
            quality_score -= 0.1 * len(issues)
        
        return {
            'score': max(quality_score, 0.0),
            'issues': issues,
            'sro_count': len(sros),
            'average_confidence': sum(sro.get('confidence', 0.0) for sro in sros) / len(sros) if sros else 0.0
        }
