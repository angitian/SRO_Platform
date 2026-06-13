"""
Quality Control for SRO App V2

Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timezone
import re
import numpy as np
from collections import Counter

from app.models.knowledge_graph import SRO
from app.models.entity import Entity

logger = logging.getLogger(__name__)

# ... (rest of the code remains the same)

class QualityController:
    """Quality control mechanisms for SROs and entities"""
    
    def __init__(
        self,
        min_confidence_threshold: float = 0.7,
        strict_mode: bool = False,
        enable_auto_fix: bool = False
    ):
        self.min_confidence_threshold = min_confidence_threshold
        self.strict_mode = strict_mode
        self.enable_auto_fix = enable_auto_fix
        
        # Quality thresholds
        self.thresholds = {
            "confidence": {
                "high": 0.9,
                "medium": 0.7,
                "low": 0.5,
                "reject": 0.3
            },
            "completeness": {
                "high": 0.9,
                "medium": 0.7,
                "low": 0.5,
                "reject": 0.3
            },
            "consistency": {
                "high": 0.8,
                "medium": 0.6,
                "low": 0.4,
                "reject": 0.2
            },
            "validity": {
                "high": 0.9,
                "medium": 0.7,
                "low": 0.5,
                "reject": 0.3
            },
            "relevance": {
                "high": 0.8,
                "medium": 0.6,
                "low": 0.4,
                "reject": 0.2
            }
        }
        
        # Strict mode thresholds (higher requirements)
        if self.strict_mode:
            for metric in self.thresholds:
                for level in self.thresholds[metric]:
                    self.thresholds[metric][level] += 0.1
        
        # Invalid relationship patterns
        self.invalid_relationship_patterns = [
            r"is\s+(?:a|an|the)\s+$",  # Incomplete relationships
            r"^(?:a|an|the)\s+is\s+",  # Generic relationships
            r"(?:very|really|quite|rather)\s+",  # Weak qualifiers
            r"(?:good|bad|nice|okay)\s+",  # Subjective relationships
        ]
        
        # Required entity types for different relationship types
        self.required_entity_types = {
            "causes": {"person", "organization", "concept", "process"},
            "treats": {"person", "organization", "method", "tool"},
            "prevents": {"person", "organization", "method", "tool"},
            "diagnoses": {"person", "organization", "method", "tool"},
            "requires": {"process", "tool", "resource", "method"},
            "enables": {"process", "tool", "method", "concept"},
            "inhibits": {"process", "method", "tool", "concept"},
            "associated_with": {"person", "organization", "concept", "location"}
        }
        
        logger.info(f"Initialized QualityController (strict_mode={strict_mode})")
    
    async def evaluate_quality(
        self,
        sros: List[SRO],
        entities: List[Entity]
    ) -> QualityReport:
        """Evaluate quality of SROs and entities"""
        try:
            report_id = f"quality_report_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"
            
            # Analyze SROs
            sro_metrics, sro_issues = await self._analyze_sros(sros)
            
            # Analyze entities
            entity_metrics, entity_issues = await self._analyze_entities(entities)
            
            # Filter based on quality
            filtered_sros, filtered_entities = await self._filter_items(
                sros, entities, sro_metrics, entity_metrics
            )
            
            # Check consistency
            consistency_issues = await self._check_consistency(
                filtered_sros, filtered_entities
            )
            
            # Combine all issues
            all_issues = sro_issues + entity_issues + consistency_issues
            
            # Generate summary
            summary = await self._generate_summary(
                sros, entities, filtered_sros, filtered_entities, all_issues
            )
            
            # Generate recommendations
            recommendations = await self._generate_recommendations(all_issues, summary)
            
            # Create quality report
            report = QualityReport(
                report_id=report_id,
                total_sros=len(sros),
                total_entities=len(entities),
                filtered_sros=filtered_sros,
                filtered_entities=filtered_entities,
                quality_metrics={**sro_metrics, **entity_metrics},
                issues=all_issues,
                summary=summary,
                recommendations=recommendations
            )
            
            logger.info("Quality evaluation completed")
            return report
            
        except Exception as e:
            logger.error(f"Quality evaluation failed: {e}")
            raise
    
    async def _analyze_sros(self, sros: List[SRO]) -> Tuple[Dict[str, QualityMetrics], List[QualityIssue]]:
        """Analyze quality of SROs"""
        metrics = {}
        issues = []
        
        for i, sro in enumerate(sros):
            try:
                # Calculate individual quality scores
                confidence_score = await self._calculate_confidence_score(sro)
                completeness_score = await self._calculate_completeness_score(sro)
                consistency_score = await self._calculate_sro_consistency_score(sro)
                validity_score = await self._calculate_validity_score(sro)
                relevance_score = await self._calculate_relevance_score(sro)
                
                # Calculate overall score
                overall_score = (
                    confidence_score * 0.3 +
                    completeness_score * 0.25 +
                    consistency_score * 0.2 +
                    validity_score * 0.15 +
                    relevance_score * 0.1
                )
                
                metrics[f"sro_{i}"] = QualityMetrics(
                    confidence_score=confidence_score,
                    completeness_score=completeness_score,
                    consistency_score=consistency_score,
                    validity_score=validity_score,
                    relevance_score=relevance_score,
                    overall_score=overall_score
                )
                
                # Identify issues
                sro_issues = await self._identify_sro_issues(
                    sro, i, confidence_score, completeness_score, 
                    consistency_score, validity_score, relevance_score
                )
                issues.extend(sro_issues)
                
            except Exception as e:
                logger.warning(f"Failed to analyze SRO: {e}")
                issues.append(QualityIssue(
                    issue_id=f"sro_{i}_analysis_error",
                    item_type="sro",
                    item_id=str(sro.id),
                    issue_type="analysis_error",
                    severity="high",
                    description=f"Failed to analyze SRO: {str(e)}"
                ))
        
        return metrics, issues
    
    async def _analyze_entities(self, entities: List[Entity]) -> Tuple[Dict[str, QualityMetrics], List[QualityIssue]]:
        """Analyze quality of entities"""
        metrics = {}
        issues = []
        
        for i, entity in enumerate(entities):
            try:
                # Calculate individual quality scores
                confidence_score = entity.confidence or 0.5
                completeness_score = await self._calculate_entity_completeness_score(entity)
                consistency_score = await self._calculate_entity_consistency_score(entity)
                validity_score = await self._calculate_entity_validity_score(entity)
                relevance_score = await self._calculate_entity_relevance_score(entity)
                
                # Calculate overall score
                overall_score = (
                    confidence_score * 0.3 +
                    completeness_score * 0.25 +
                    consistency_score * 0.2 +
                    validity_score * 0.15 +
                    relevance_score * 0.1
                )
                
                metrics[f"entity_{i}"] = QualityMetrics(
                    confidence_score=confidence_score,
                    completeness_score=completeness_score,
                    consistency_score=consistency_score,
                    validity_score=validity_score,
                    relevance_score=relevance_score,
                    overall_score=overall_score
                )
                
                # Identify issues
                entity_issues = await self._identify_entity_issues(
                    entity, i, confidence_score, completeness_score,
                    consistency_score, validity_score, relevance_score
                )
                issues.extend(entity_issues)
                
            except Exception as e:
                logger.warning(f"Failed to analyze entity: {e}")
                issues.append(QualityIssue(
                    issue_id=f"entity_{i}_analysis_error",
                    item_type="entity",
                    item_id=str(entity.id),
                    issue_type="analysis_error",
                    severity="high",
                    description=f"Failed to analyze entity: {str(e)}"
                ))
        
        return metrics, issues
    
    async def _filter_items(
        self,
        sros: List[SRO],
        entities: List[Entity],
        sro_metrics: Dict[str, QualityMetrics],
        entity_metrics: Dict[str, QualityMetrics]
    ) -> Tuple[List[SRO], List[Entity]]:
        """Filter SROs and entities based on quality metrics"""
        filtered_sros = []
        filtered_entities = []
        
        # Filter SROs
        for i, sro in enumerate(sros):
            metrics_key = f"sro_{i}"
            if metrics_key in sro_metrics:
                metrics = sro_metrics[metrics_key]
                
                # Apply filtering criteria
                if (metrics.confidence_score >= self.min_confidence_threshold and
                    metrics.completeness_score >= self.thresholds["completeness"]["reject"] and
                    metrics.validity_score >= self.thresholds["validity"]["reject"]):
                    filtered_sros.append(sro)
        
        # Filter entities
        for i, entity in enumerate(entities):
            metrics_key = f"entity_{i}"
            if metrics_key in entity_metrics:
                metrics = entity_metrics[metrics_key]
                
                # Apply filtering criteria
                if (metrics.confidence_score >= self.min_confidence_threshold and
                    metrics.completeness_score >= self.thresholds["completeness"]["reject"] and
                    metrics.validity_score >= self.thresholds["validity"]["reject"]):
                    filtered_entities.append(entity)
        
        logger.info(f"Filtered {len(sros)} SROs to {len(filtered_sros)}")
        logger.info(f"Filtered {len(entities)} entities to {len(filtered_entities)}")
        
        return filtered_sros, filtered_entities
    
    async def _check_consistency(
        self,
        sros: List[SRO],
        entities: List[Entity]
    ) -> List[QualityIssue]:
        """Check consistency across SROs and entities"""
        issues = []
        
        # Check for duplicate SROs
        duplicate_sros = await self._find_duplicate_sros(sros)
        for duplicate_group in duplicate_sros:
            if len(duplicate_group) > 1:
                for i, sro in enumerate(duplicate_group[1:], 1):
                    issues.append(QualityIssue(
                        issue_id=f"duplicate_sro_{i}",
                        item_type="sro",
                        item_id=str(sro.id),
                        issue_type="duplicate",
                        severity="medium",
                        description=f"Duplicate SRO found: {sro.subject_entity.name} {sro.relationship_type} {sro.object_entity.name}",
                        suggestion="Consider merging or removing duplicate SROs"
                    ))
        
        # Check for contradictory SROs
        contradictory_sros = await self._find_contradictory_sros(sros)
        for sro1, sro2 in contradictory_sros:
            issues.append(QualityIssue(
                issue_id=f"contradictory_sros",
                item_type="sro",
                item_id=f"{sro1.id}_{sro2.id}",
                issue_type="contradictory",
                severity="high",
                description=f"Contradictory SROs found: {sro1.subject_entity.name} {sro1.relationship_type} {sro1.object_entity.name} vs {sro2.subject_entity.name} {sro2.relationship_type} {sro2.object_entity.name}",
                suggestion="Review contradictory relationships for accuracy"
            ))
        
        return issues
    
    async def _find_duplicate_sros(self, sros: List[SRO]) -> List[List[SRO]]:
        """Find duplicate SROs"""
        duplicates = []
        seen = {}
        
        for sro in sros:
            # Create a key for comparison
            key = (
                sro.subject_entity.name.lower().strip(),
                sro.relationship_type.lower().strip(),
                sro.object_entity.name.lower().strip()
            )
            
            if key in seen:
                seen[key].append(sro)
            else:
                seen[key] = [sro]
        
        # Return only groups with duplicates
        for sro_list in seen.values():
            if len(sro_list) > 1:
                duplicates.append(sro_list)
        
        return duplicates
    
    async def _find_contradictory_sros(self, sros: List[SRO]) -> List[Tuple[SRO, SRO]]:
        """Find contradictory SROs"""
        contradictions = []
        
        # Define contradictory relationship pairs
        contradictory_pairs = [
            ("causes", "prevents"),
            ("enables", "inhibits"),
            ("treats", "causes"),
            ("improves", "worsens")
        ]
        
        for i, sro1 in enumerate(sros):
            for sro2 in sros[i+1:]:
                # Check if entities are the same but relationships are contradictory
                if (sro1.subject_entity.name.lower() == sro2.subject_entity.name.lower() and
                    sro1.object_entity.name.lower() == sro2.object_entity.name.lower()):
                    
                    for rel1, rel2 in contradictory_pairs:
                        if ((sro1.relationship_type.lower() == rel1 and sro2.relationship_type.lower() == rel2) or
                            (sro1.relationship_type.lower() == rel2 and sro2.relationship_type.lower() == rel1)):
                            contradictions.append((sro1, sro2))
        
        return contradictions
    
    async def _generate_summary(
        self,
        original_sros: List[SRO],
        original_entities: List[Entity],
        filtered_sros: List[SRO],
        filtered_entities: List[Entity],
        issues: List[QualityIssue]
    ) -> Dict[str, Any]:
        """Generate quality summary"""
        # Count issues by severity
        severity_counts = Counter(issue.severity for issue in issues)
        
        # Count issues by type
        type_counts = Counter(issue.issue_type for issue in issues)
        
        # Calculate quality distribution
        quality_levels = {"high": 0, "medium": 0, "low": 0, "rejected": 0}
        
        # TODO: Calculate actual quality levels from metrics
        
        return {
            "original_counts": {
                "sros": len(original_sros),
                "entities": len(original_entities)
            },
            "filtered_counts": {
                "sros": len(filtered_sros),
                "entities": len(filtered_entities)
            },
            "filtering_rates": {
                "sros": 1 - (len(filtered_sros) / len(original_sros)) if original_sros else 0,
                "entities": 1 - (len(filtered_entities) / len(original_entities)) if original_entities else 0
            },
            "issue_counts": {
                "total": len(issues),
                "by_severity": dict(severity_counts),
                "by_type": dict(type_counts)
            },
            "quality_distribution": quality_levels,
            "auto_fixable_issues": sum(1 for issue in issues if issue.auto_fixable)
        }
    
    async def _generate_recommendations(
        self,
        issues: List[QualityIssue],
        summary: Dict[str, Any]
    ) -> List[str]:
        """Generate quality improvement recommendations"""
        recommendations = []
        
        # Based on issue types
        issue_types = Counter(issue.issue_type for issue in issues)
        
        if issue_types.get("low_confidence", 0) > 5:
            recommendations.append(
                "Consider improving source quality or adding more evidence to increase confidence scores"
            )
        
        if issue_types.get("incomplete", 0) > 5:
            recommendations.append(
                "Review extraction process to ensure complete SROs are captured"
            )
        
        if issue_types.get("duplicate", 0) > 3:
            recommendations.append(
                "Implement better deduplication logic to reduce duplicate SROs"
            )
        
        if issue_types.get("contradictory", 0) > 2:
            recommendations.append(
                "Review contradictory relationships and resolve conflicts"
            )
        
        # Based on filtering rates
        if summary["filtering_rates"]["sros"] > 0.5:
            recommendations.append(
                "High SRO filtering rate detected - consider adjusting extraction parameters"
            )
        
        if summary["filtering_rates"]["entities"] > 0.5:
            recommendations.append(
                "High entity filtering rate detected - consider improving entity recognition"
            )
        
        # Based on auto-fixable issues
        if summary["auto_fixable_issues"] > 0:
            recommendations.append(
                f"Enable auto-fix to resolve {summary['auto_fixable_issues']} automatically fixable issues"
            )
        
        if not recommendations:
            recommendations.append("Quality is good - consider tightening thresholds for higher standards")
        
        return recommendations
