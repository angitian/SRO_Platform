"""
KRU Assessment Analyzer for SRO App V2
Assessment analysis system for educational content and evaluation

Reference: KRU_Architecture_Summary.md - Database Schema, API Endpoints, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
import re
from typing import Dict, List, Optional, Any
from datetime import datetime, timezone
from dataclasses import dataclass
from enum import Enum

from .models import LearningOutcomeLevel

logger = logging.getLogger(__name__)


class QuestionType(Enum):
    """Assessment question types"""
    MULTIPLE_CHOICE = "multiple_choice"
    TRUE_FALSE = "true_false"
    SHORT_ANSWER = "short_answer"
    ESSAY = "essay"
    FILL_IN_BLANK = "fill_in_blank"
    MATCHING = "matching"
    ORDERING = "ordering"
    PERFORMANCE_TASK = "performance_task"
    PROJECT = "project"
    OBSERVATION = "observation"


class DifficultyLevel(Enum):
    """Assessment difficulty levels"""
    VERY_EASY = 1
    EASY = 2
    MEDIUM = 3
    DIFFICULT = 4
    VERY_DIFFICULT = 5


class CognitiveDemand(Enum):
    """Cognitive demand levels (Webb's Depth of Knowledge)"""
    RECALL = "recall"
    SKILL = "skill"
    STRATEGIC_THINKING = "strategic_thinking"
    EXTENDED_THINKING = "extended_thinking"


@dataclass
class QuestionAnalysis:
    """Analysis result for a single question"""
    question_text: str
    question_type: QuestionType
    difficulty_level: DifficultyLevel
    cognitive_demand: CognitiveDemand
    bloom_level: Optional[LearningOutcomeLevel]
    confidence_score: float
    metadata: Dict[str, Any]


@dataclass
class RubricAnalysis:
    """Analysis result for assessment rubric"""
    rubric_text: str
    criteria_count: int
    has_clear_levels: bool
    has_descriptors: bool
    quality_score: float
    suggestions: List[str]


@dataclass
class LearningOutcomeMapping:
    """Mapping between assessment and learning outcomes"""
    assessment_item: str
    learning_objectives: List[str]
    alignment_strength: float
    coverage_completeness: float
    gaps: List[str]


@dataclass
class AssessmentAnalysisResult:
    """Complete assessment analysis result"""
    success: bool
    questions: List[QuestionAnalysis]
    rubric_analysis: Optional[RubricAnalysis]
    learning_outcome_mappings: List[LearningOutcomeMapping]
    overall_quality_score: float
    difficulty_distribution: Dict[str, int]
    cognitive_demand_distribution: Dict[str, int]
    recommendations: List[str]
    metadata: Dict[str, Any]
    analysis_time: float


class AssessmentAnalyzer:
    """Assessment analyzer for KRU educational content"""
    
    def __init__(self):
        # Question type patterns
        self.question_type_patterns = {
            QuestionType.MULTIPLE_CHOICE: [
                r'[^.]*?(?:เลือก|choose|select)[^.]*?(?:\d+\.|\([a-z]\))',
                r'[^.]*?(?:ก\)|ข\)|ค\)|ง\)|จ\)|A\)|B\)|C\)|D\))',
                r'[^.]*?(?:ตัวเลือก|options|choices)[^.]*'
            ],
            QuestionType.TRUE_FALSE: [
                r'[^.]*?(?:ถูก|ผิด|true|false|ถูกหรือผิด|จริงหรือเท็จ)[^.]*',
                r'[^.]*?(?:\s+T\s+|\s+F\s+|\s+จ\s+|\s+ผ\s+)'
            ],
            QuestionType.SHORT_ANSWER: [
                r'[^.]*?(?:อธิบาย|explain|describe|บอก|state)[^.]*\?',
                r'[^.]*?(?:อะไร|what|why|how|อย่างไร)[^.]*\?'
            ],
            QuestionType.ESSAY: [
                r'[^.]*?(?:วิเคราะห์|analyze|discuss|อภิปราย)[^.]*',
                r'[^.]*?(?:เปรียบเทียบ|compare|contrast)[^.]*'
            ],
            QuestionType.FILL_IN_BLANK: [
                r'[^.]*?_____+[^.]*',
                r'[^.]*?\(\s*\)[^.]*',
                r'[^.]*?\[\s*\][^.]*'
            ],
            QuestionType.MATCHING: [
                r'[^.]*?(?:จับคู่|match|pair)[^.]*',
                r'[^.]*?(?:คู่|pair|matching)[^.]*'
            ]
        }
        
        # Difficulty indicators
        self.difficulty_keywords = {
            DifficultyLevel.VERY_EASY: [
                'จดจำ', 'บอก', 'ระบุ', 'remember', 'identify', 'list', 'name'
            ],
            DifficultyLevel.EASY: [
                'อธิบาย', 'สรุป', 'describe', 'summarize', 'explain'
            ],
            DifficultyLevel.MEDIUM: [
                'ประยุกต์', 'ใช้', 'apply', 'use', 'implement'
            ],
            DifficultyLevel.DIFFICULT: [
                'วิเคราะห์', 'แยก', 'analyze', 'differentiate', 'compare'
            ],
            DifficultyLevel.VERY_DIFFICULT: [
                'ประเมิน', 'สร้าง', 'ออกแบบ', 'evaluate', 'create', 'design'
            ]
        }
        
        # Cognitive demand keywords
        self.cognitive_demand_keywords = {
            CognitiveDemand.RECALL: [
                'จดจำ', 'บอก', 'ระบุ', 'remember', 'identify', 'list'
            ],
            CognitiveDemand.SKILL: [
                'คำนวณ', 'ทำ', 'calculate', 'use', 'apply'
            ],
            CognitiveDemand.STRATEGIC_THINKING: [
                'วิเคราะห์', 'เปรียบเทียบ', 'analyze', 'compare', 'explain'
            ],
            CognitiveDemand.EXTENDED_THINKING: [
                'ประเมิน', 'สร้าง', 'ออกแบบ', 'evaluate', 'create', 'design'
            ]
        }
        
        # Bloom's taxonomy keywords
        self.bloom_keywords = {
            LearningOutcomeLevel.REMEMBER: [
                'จดจำ', 'บอก', 'ระบุ', 'remember', 'recall', 'list', 'identify'
            ],
            LearningOutcomeLevel.UNDERSTAND: [
                'อธิบาย', 'สรุป', 'explain', 'summarize', 'describe'
            ],
            LearningOutcomeLevel.APPLY: [
                'ใช้', 'ประยุกต์', 'apply', 'implement', 'use'
            ],
            LearningOutcomeLevel.ANALYZE: [
                'วิเคราะห์', 'แยก', 'analyze', 'differentiate', 'organize'
            ],
            LearningOutcomeLevel.EVALUATE: [
                'ประเมิน', 'ตัดสิน', 'evaluate', 'judge', 'critique'
            ],
            LearningOutcomeLevel.CREATE: [
                'สร้าง', 'ออกแบบ', 'create', 'design', 'construct'
            ]
        }
        
        # Rubric quality indicators
        self.rubric_indicators = {
            'criteria_words': ['เกณฑ์', 'criteria', 'standard', 'indicator'],
            'level_words': ['ดีมาก', 'ดี', 'พอใช้', 'excellent', 'good', 'satisfactory', '4', '3', '2', '1'],
            'descriptor_words': ['อธิบาย', 'describe', 'characteristics', 'features']
        }
        
        logger.info("AssessmentAnalyzer initialized")
    
    async def analyze_assessment(
        self,
        assessment_content: str,
        learning_objectives: Optional[List[str]] = None,
        analyze_rubric: bool = True,
        map_outcomes: bool = True
    ) -> AssessmentAnalysisResult:
        """Analyze assessment content"""
        try:
            start_time = datetime.now(timezone.utc)
            
            # Extract questions
            questions = await self._extract_questions(assessment_content)
            
            # Analyze each question
            question_analyses = []
            for question in questions:
                analysis = await self._analyze_question(question)
                question_analyses.append(analysis)
            
            # Analyze rubric if requested
            rubric_analysis = None
            if analyze_rubric:
                rubric_analysis = await self._analyze_rubric(assessment_content)
            
            # Map to learning outcomes if requested
            outcome_mappings = []
            if map_outcomes and learning_objectives:
                for question_analysis in question_analyses:
                    mapping = await self._map_to_learning_outcomes(
                        question_analysis.question_text,
                        learning_objectives
                    )
                    outcome_mappings.append(mapping)
            
            # Calculate overall quality score
            quality_score = await self._calculate_quality_score(
                question_analyses, rubric_analysis, outcome_mappings
            )
            
            # Generate recommendations
            recommendations = await self._generate_recommendations(
                question_analyses, rubric_analysis, outcome_mappings
            )
            
            # Calculate distributions
            difficulty_distribution = self._calculate_distribution(
                [q.difficulty_level.value for q in question_analyses]
            )
            cognitive_demand_distribution = self._calculate_distribution(
                [q.cognitive_demand.value for q in question_analyses]
            )
            
            analysis_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            
            metadata = {
                "questions_analyzed": len(question_analyses),
                "has_rubric": rubric_analysis is not None,
                "learning_objectives_mapped": len(outcome_mappings),
                "analyzed_at": datetime.now(timezone.utc).isoformat()
            }
            
            return AssessmentAnalysisResult(
                success=True,
                questions=question_analyses,
                rubric_analysis=rubric_analysis,
                learning_outcome_mappings=outcome_mappings,
                overall_quality_score=quality_score,
                difficulty_distribution=difficulty_distribution,
                cognitive_demand_distribution=cognitive_demand_distribution,
                recommendations=recommendations,
                metadata=metadata,
                analysis_time=analysis_time
            )
        
        except Exception as e:
            logger.error(f"Failed to analyze assessment: {e}")
            return AssessmentAnalysisResult(
                success=False,
                questions=[],
                rubric_analysis=None,
                learning_outcome_mappings=[],
                overall_quality_score=0.0,
                difficulty_distribution={},
                cognitive_demand_distribution={},
                recommendations=[f"Analysis failed: {str(e)}"],
                metadata={"error": str(e)},
                analysis_time=0.0
            )
    
    async def _extract_questions(self, content: str) -> List[str]:
        """Extract individual questions from content"""
        questions = []
        
        # Split by common question delimiters
        question_patterns = [
            r'\d+\.\s*([^.]*(?:\?[^.]*)*\.?)',
            r'[a-h]\)\s*([^.]*(?:\?[^.]*)*\.?)',
            r'([^.]*(?:\?|:)[^.]*\.?)',
        ]
        
        for pattern in question_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            for match in matches:
                question = match.strip()
                if len(question) > 10:  # Filter out very short matches
                    questions.append(question)
        
        # Additional extraction for numbered lists
        numbered_questions = re.findall(r'^\s*\d+[\.\)]\s*(.+)$', content, re.MULTILINE)
        for question in numbered_questions:
            question = question.strip()
            if len(question) > 10 and question not in questions:
                questions.append(question)
        
        return questions
    
    async def _analyze_question(self, question_text: str) -> QuestionAnalysis:
        """Analyze a single question"""
        # Determine question type
        question_type = self._determine_question_type(question_text)
        
        # Determine difficulty level
        difficulty_level = self._determine_difficulty_level(question_text)
        
        # Determine cognitive demand
        cognitive_demand = self._determine_cognitive_demand(question_text)
        
        # Determine Bloom's level
        bloom_level = self._determine_bloom_level(question_text)
        
        # Calculate confidence score
        confidence_score = self._calculate_question_confidence(
            question_text, question_type, difficulty_level, cognitive_demand
        )
        
        metadata = {
            "length": len(question_text),
            "has_question_mark": "?" in question_text,
            "word_count": len(question_text.split())
        }
        
        return QuestionAnalysis(
            question_text=question_text,
            question_type=question_type,
            difficulty_level=difficulty_level,
            cognitive_demand=cognitive_demand,
            bloom_level=bloom_level,
            confidence_score=confidence_score,
            metadata=metadata
        )
    
    def _determine_question_type(self, question_text: str) -> QuestionType:
        """Determine question type"""
        text_lower = question_text.lower()
        
        # Check for multiple choice
        if any(pattern in text_lower for pattern in ['เลือก', 'choose', 'select', 'ตัวเลือก', 'options']):
            return QuestionType.MULTIPLE_CHOICE
        
        # Check for true/false
        if any(pattern in text_lower for pattern in ['ถูก', 'ผิด', 'true', 'false', 'จริง', 'เท็จ']):
            return QuestionType.TRUE_FALSE
        
        # Check for fill in blank
        if '___' in question_text or '( )' in question_text or '[ ]' in question_text:
            return QuestionType.FILL_IN_BLANK
        
        # Check for matching
        if any(pattern in text_lower for pattern in ['จับคู่', 'match', 'pair']):
            return QuestionType.MATCHING
        
        # Check for essay indicators
        if any(pattern in text_lower for pattern in ['วิเคราะห์', 'analyze', 'อภิปราย', 'discuss']):
            return QuestionType.ESSAY
        
        # Check for short answer indicators
        if any(pattern in text_lower for pattern in ['อธิบาย', 'explain', 'describe', 'อะไร', 'what']):
            return QuestionType.SHORT_ANSWER
        
        # Default to short answer
        return QuestionType.SHORT_ANSWER
    
    def _determine_difficulty_level(self, question_text: str) -> DifficultyLevel:
        """Determine difficulty level"""
        text_lower = question_text.lower()
        
        level_scores = {}
        for level, keywords in self.difficulty_keywords.items():
            score = sum(1 for keyword in keywords if keyword in text_lower)
            level_scores[level] = score
        
        if not any(level_scores.values()):
            return DifficultyLevel.MEDIUM
        
        return max(level_scores, key=level_scores.get)
    
    def _determine_cognitive_demand(self, question_text: str) -> CognitiveDemand:
        """Determine cognitive demand level"""
        text_lower = question_text.lower()
        
        level_scores = {}
        for level, keywords in self.cognitive_demand_keywords.items():
            score = sum(1 for keyword in keywords if keyword in text_lower)
            level_scores[level] = score
        
        if not any(level_scores.values()):
            return CognitiveDemand.SKILL
        
        return max(level_scores, key=level_scores.get)
    
    def _determine_bloom_level(self, question_text: str) -> Optional[LearningOutcomeLevel]:
        """Determine Bloom's taxonomy level"""
        text_lower = question_text.lower()
        
        level_scores = {}
        for level, keywords in self.bloom_keywords.items():
            score = sum(1 for keyword in keywords if keyword in text_lower)
            level_scores[level] = score
        
        if not any(level_scores.values()):
            return None
        
        return max(level_scores, key=level_scores.get)
    
    def _calculate_question_confidence(
        self,
        question_text: str,
        question_type: QuestionType,
        difficulty_level: DifficultyLevel,
        cognitive_demand: CognitiveDemand
    ) -> float:
        """Calculate confidence score for question analysis"""
        confidence = 0.5
        
        # Length factor
        if 10 <= len(question_text) <= 200:
            confidence += 0.1
        
        # Question mark factor
        if "?" in question_text:
            confidence += 0.1
        
        # Clear question type factor
        if question_type != QuestionType.SHORT_ANSWER:  # Default type
            confidence += 0.1
        
        # Consistent difficulty and cognitive demand
        difficulty_value = difficulty_level.value
        cognitive_priority = {
            CognitiveDemand.RECALL: 1,
            CognitiveDemand.SKILL: 2,
            CognitiveDemand.STRATEGIC_THINKING: 3,
            CognitiveDemand.EXTENDED_THINKING: 4
        }
        
        cognitive_value = cognitive_priority.get(cognitive_demand, 2)
        
        if abs(difficulty_value - cognitive_value) <= 1:
            confidence += 0.1
        
        return min(1.0, confidence)
    
    async def _analyze_rubric(self, content: str) -> Optional[RubricAnalysis]:
        """Analyze assessment rubric"""
        # Look for rubric section
        rubric_patterns = [
            r'เกณฑ์การประเมิน[:\s]*([^.]*(?:\n[^.]*){0,10})',
            r'rubric[:\s]*([^.]*(?:\n[^.]*){0,10})',
            r'การให้คะแนน[:\s]*([^.]*(?:\n[^.]*){0,10})'
        ]
        
        rubric_text = ""
        for pattern in rubric_patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                rubric_text = match.group(1).strip()
                break
        
        if not rubric_text:
            return None
        
        # Analyze rubric quality
        criteria_count = len(re.findall(r'เกณฑ์|criteria|standard', rubric_text, re.IGNORECASE))
        has_clear_levels = any(word in rubric_text.lower() for word in self.rubric_indicators['level_words'])
        has_descriptors = any(word in rubric_text.lower() for word in self.rubric_indicators['descriptor_words'])
        
        # Calculate quality score
        quality_score = 0.0
        if criteria_count > 0:
            quality_score += 0.3
        if has_clear_levels:
            quality_score += 0.4
        if has_descriptors:
            quality_score += 0.3
        
        # Generate suggestions
        suggestions = []
        if criteria_count == 0:
            suggestions.append("Add clear evaluation criteria")
        if not has_clear_levels:
            suggestions.append("Define performance levels (e.g., excellent, good, satisfactory)")
        if not has_descriptors:
            suggestions.append("Add descriptive indicators for each performance level")
        
        return RubricAnalysis(
            rubric_text=rubric_text,
            criteria_count=criteria_count,
            has_clear_levels=has_clear_levels,
            has_descriptors=has_descriptors,
            quality_score=quality_score,
            suggestions=suggestions
        )
    
    async def _map_to_learning_outcomes(
        self,
        question_text: str,
        learning_objectives: List[str]
    ) -> LearningOutcomeMapping:
        """Map assessment question to learning outcomes"""
        alignments = []
        
        for objective in learning_objectives:
            # Simple keyword-based alignment
            alignment_score = self._calculate_alignment_score(question_text, objective)
            if alignment_score > 0.3:
                alignments.append((objective, alignment_score))
        
        # Sort by alignment strength
        alignments.sort(key=lambda x: x[1], reverse=True)
        
        aligned_objectives = [obj for obj, _ in alignments]
        alignment_strength = alignments[0][1] if alignments else 0.0
        
        # Calculate coverage completeness
        coverage_completeness = min(1.0, len(aligned_objectives) / max(1, len(learning_objectives)))
        
        # Identify gaps
        all_objectives = set(learning_objectives)
        aligned_set = set(aligned_objectives)
        gaps = list(all_objectives - aligned_set)
        
        return LearningOutcomeMapping(
            assessment_item=question_text,
            learning_objectives=aligned_objectives,
            alignment_strength=alignment_strength,
            coverage_completeness=coverage_completeness,
            gaps=gaps
        )
    
    def _calculate_alignment_score(self, question_text: str, objective: str) -> float:
        """Calculate alignment score between question and objective"""
        question_words = set(question_text.lower().split())
        objective_words = set(objective.lower().split())
        
        # Jaccard similarity
        intersection = question_words.intersection(objective_words)
        union = question_words.union(objective_words)
        
        if not union:
            return 0.0
        
        return len(intersection) / len(union)
    
    async def _calculate_quality_score(
        self,
        question_analyses: List[QuestionAnalysis],
        rubric_analysis: Optional[RubricAnalysis],
        outcome_mappings: List[LearningOutcomeMapping]
    ) -> float:
        """Calculate overall assessment quality score"""
        score = 0.0
        
        # Question quality (0-0.4)
        if question_analyses:
            avg_confidence = sum(q.confidence_score for q in question_analyses) / len(question_analyses)
            question_score = avg_confidence * 0.4
            score += question_score
        
        # Rubric quality (0-0.3)
        if rubric_analysis:
            rubric_score = rubric_analysis.quality_score * 0.3
            score += rubric_score
        
        # Learning outcome alignment (0-0.3)
        if outcome_mappings:
            avg_alignment = sum(m.alignment_strength for m in outcome_mappings) / len(outcome_mappings)
            alignment_score = avg_alignment * 0.3
            score += alignment_score
        
        return min(1.0, score)
    
    async def _generate_recommendations(
        self,
        question_analyses: List[QuestionAnalysis],
        rubric_analysis: Optional[RubricAnalysis],
        outcome_mappings: List[LearningOutcomeMapping]
    ) -> List[str]:
        """Generate improvement recommendations"""
        recommendations = []
        
        # Question diversity recommendations
        if question_analyses:
            question_types = [q.question_type for q in question_analyses]
            type_counts = {}
            for qtype in question_types:
                type_counts[qtype] = type_counts.get(qtype, 0) + 1
            
            # Check for over-reliance on one question type
            if len(type_counts) == 1:
                recommendations.append("Consider using diverse question types for better assessment")
            
            # Check difficulty distribution
            difficulties = [q.difficulty_level.value for q in question_analyses]
            avg_difficulty = sum(difficulties) / len(difficulties)
            
            if avg_difficulty < 2.5:
                recommendations.append("Consider adding more challenging questions")
            elif avg_difficulty > 3.5:
                recommendations.append("Consider adding easier questions to build confidence")
        
        # Rubric recommendations
        if rubric_analysis:
            recommendations.extend(rubric_analysis.suggestions)
        else:
            recommendations.append("Consider adding a rubric for more objective evaluation")
        
        # Learning outcome alignment recommendations
        if outcome_mappings:
            avg_alignment = sum(m.alignment_strength for m in outcome_mappings) / len(outcome_mappings)
            if avg_alignment < 0.5:
                recommendations.append("Improve alignment between assessments and learning objectives")
            
            # Check for gaps
            all_gaps = set()
            for mapping in outcome_mappings:
                all_gaps.update(mapping.gaps)
            
            if all_gaps:
                recommendations.append(f"Add assessments to cover {len(all_gaps)} unmapped learning objectives")
        
        return recommendations
    
    def _calculate_distribution(self, values: List[int]) -> Dict[str, int]:
        """Calculate distribution of values"""
        distribution = {}
        for value in values:
            key = str(value)
            distribution[key] = distribution.get(key, 0) + 1
        return distribution
