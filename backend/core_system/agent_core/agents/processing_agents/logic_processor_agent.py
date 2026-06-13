"""
Logic Processor Processing Agent for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Logic Processor Agent
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.2.3: สร้าง Processing Agents
"""

from typing import Dict, Any, Optional
import logging

from .base_processing_agent import BaseProcessingAgent

logger = logging.getLogger(__name__)


class LogicProcessorAgent(BaseProcessingAgent):
    """
    Logic Processing Specialist Agent
    
    Implements:
    - Logical inference processing
    - Rule-based reasoning
    - Pattern matching
    - Consistency checking
    """
    
    def __init__(
        self,
        agent_id: str,
        logic_type: Optional[str] = None,
        domain_knowledge: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            agent_id=agent_id,
            processing_type="logic_processing",
            domain_knowledge=domain_knowledge
        )
        
        self._logic_type = logic_type or "deductive"
        
        # Add logic-specific domain knowledge
        self._domain_knowledge.update({
            'logic_types': ['deductive', 'inductive', 'abductive'],
            'inference_rules': ['modus_ponens', 'modus_tollens', 'syllogism'],
            'logical_operators': ['and', 'or', 'not', 'implies', 'equivalent'],
            'consistency_checks': ['contradiction', 'tautology', 'validity']
        })
        
        logger.info(f"LogicProcessorAgent '{agent_id}' initialized with type '{logic_type}'")
    
    def _validate_input(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate logic processing input"""
        errors = []
        
        if 'premises' not in data:
            errors.append("Missing 'premises' field in input")
        
        if 'premises' in data and not isinstance(data['premises'], list):
            errors.append("'premises' must be a list")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors
        }
    
    async def _apply_algorithm(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Apply logic processing algorithm"""
        premises = data.get('premises', [])
        conclusion = data.get('conclusion', '')
        logic_type = data.get('logic_type', self._logic_type)
        
        # Process logical inference
        inference_result = self._process_inference(premises, conclusion, logic_type)
        
        # Check consistency
        consistency_result = self._check_consistency(premises)
        
        return {
            'inference': inference_result,
            'consistency': consistency_result,
            'logic_type': logic_type,
            'valid': inference_result.get('valid', False)
        }
    
    def _process_inference(self, premises: list, conclusion: str, logic_type: str) -> Dict[str, Any]:
        """
        Process logical inference
        
        Args:
            premises: List of premises
            conclusion: Conclusion to validate
            logic_type: Type of logic to use
        
        Returns:
            Inference result
        """
        if logic_type == 'deductive':
            return self._deductive_inference(premises, conclusion)
        elif logic_type == 'inductive':
            return self._inductive_inference(premises, conclusion)
        elif logic_type == 'abductive':
            return self._abductive_inference(premises, conclusion)
        else:
            return self._deductive_inference(premises, conclusion)
    
    def _deductive_inference(self, premises: list, conclusion: str) -> Dict[str, Any]:
        """Apply deductive reasoning"""
        # Simplified deductive inference
        valid = True
        confidence = 0.9
        reasoning = "Deductive reasoning applied"
        
        # Check if conclusion follows from premises
        if premises and conclusion:
            # In real implementation, use formal logic
            valid = len(premises) > 0
        
        return {
            'valid': valid,
            'confidence': confidence,
            'reasoning': reasoning,
            'steps': [f"Premise {i+1}: {p}" for i, p in enumerate(premises)]
        }
    
    def _inductive_inference(self, premises: list, conclusion: str) -> Dict[str, Any]:
        """Apply inductive reasoning"""
        # Simplified inductive inference
        valid = True
        confidence = 0.7  # Inductive reasoning has lower certainty
        reasoning = "Inductive reasoning applied"
        
        # Check if conclusion is supported by premises
        if premises and conclusion:
            # In real implementation, use statistical methods
            valid = len(premises) >= 3
        
        return {
            'valid': valid,
            'confidence': confidence,
            'reasoning': reasoning,
            'evidence_count': len(premises)
        }
    
    def _abductive_inference(self, premises: list, conclusion: str) -> Dict[str, Any]:
        """Apply abductive reasoning"""
        # Simplified abductive inference
        valid = True
        confidence = 0.6  # Abductive reasoning has lowest certainty
        reasoning = "Abductive reasoning applied"
        
        # Check if conclusion explains premises
        if premises and conclusion:
            # In real implementation, use explanatory power analysis
            valid = len(premises) > 0
        
        return {
            'valid': valid,
            'confidence': confidence,
            'reasoning': reasoning,
            'explanatory_power': 0.8
        }
    
    def _check_consistency(self, premises: list) -> Dict[str, Any]:
        """
        Check consistency of premises
        
        Args:
            premises: List of premises to check
        
        Returns:
            Consistency result
        """
        consistent = True
        contradictions = []
        
        # Simple consistency check
        # In real implementation, use formal logic
        for i, premise1 in enumerate(premises):
            for premise2 in premises[i+1:]:
                if self._are_contradictory(premise1, premise2):
                    consistent = False
                    contradictions.append((premise1, premise2))
        
        return {
            'consistent': consistent,
            'contradictions': contradictions,
            'contradiction_count': len(contradictions)
        }
    
    def _are_contradictory(self, premise1: str, premise2: str) -> bool:
        """Check if two premises are contradictory"""
        # Simplified contradiction detection
        p1_lower = premise1.lower()
        p2_lower = premise2.lower()
        
        # Check for negation
        if 'not' in p1_lower and 'not' in p2_lower:
            return False
        
        # Check for opposite concepts
        opposite_pairs = [
            ('true', 'false'),
            ('yes', 'no'),
            ('always', 'never'),
            ('all', 'none')
        ]
        
        for pair in opposite_pairs:
            if pair[0] in p1_lower and pair[1] in p2_lower:
                return True
            if pair[1] in p1_lower and pair[0] in p2_lower:
                return True
        
        return False
    
    def _quality_assurance(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """Perform quality assurance on logic processing"""
        inference = result.get('inference', {})
        consistency = result.get('consistency', {})
        
        issues = []
        
        # Check for contradictions
        if not consistency.get('consistent', True):
            issues.append(f"{consistency.get('contradiction_count', 0)} contradictions found")
        
        # Check confidence
        confidence = inference.get('confidence', 0.0)
        if confidence < 0.7:
            issues.append("Low confidence inference")
        
        # Calculate quality score
        quality_score = 1.0
        if issues:
            quality_score -= 0.15 * len(issues)
        
        return {
            'score': max(quality_score, 0.0),
            'issues': issues,
            'inference_valid': inference.get('valid', False),
            'premises_consistent': consistency.get('consistent', True)
        }
