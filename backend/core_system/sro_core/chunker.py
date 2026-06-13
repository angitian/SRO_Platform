"""
Adaptive Chunker for SRO App V2

Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum
import re
import numpy as np
from datetime import datetime, timezone
import nltk
from nltk.tokenize import sent_tokenize, word_tokenize
from nltk.corpus import stopwords
import spacy

logger = logging.getLogger(__name__)

# Download required NLTK data if not available
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')

try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords')


class ContentType(Enum):
    """Content types for adaptive chunking"""
    ACADEMIC_PAPER = "academic_paper"
    MEDICAL_REPORT = "medical_report"
    LEGAL_DOCUMENT = "legal_document"
    NEWS_ARTICLE = "news_article"
    TECHNICAL_MANUAL = "technical_manual"
    GENERAL_TEXT = "general_text"


class BoundaryType(Enum):
    """Types of semantic boundaries"""
    PARAGRAPH = "paragraph"
    SECTION = "section"
    SENTENCE = "sentence"
    SEMANTIC = "semantic"
    STRUCTURAL = "structural"


@dataclass
class TextChunk:
    """Represents a chunk of text with metadata"""
    chunk_id: str
    text: str
    start_position: int
    end_position: int
    word_count: int
    sentence_count: int
    overlap: int
    metadata: Dict[str, Any]
    chunk_type: str
    semantic_score: float
    created_at: datetime


@dataclass
class ChunkingConfig:
    """Configuration for adaptive chunking"""
    max_chunk_size: int = 4000
    min_chunk_size: int = 500
    overlap_ratio: float = 0.1
    semantic_boundaries: bool = True
    content_type_aware: bool = True
    preserve_metadata: bool = True
    dynamic_overlap: bool = True
    min_sentence_per_chunk: int = 3
    max_sentence_per_chunk: int = 50


class AdaptiveChunker:
    """Adaptive text chunker with semantic boundary detection"""
    
    def __init__(self, config: Optional[ChunkingConfig] = None):
        self.config = config or ChunkingConfig()
        
        # Initialize NLP components
        try:
            self.nlp = spacy.load("en_core_web_sm")
        except OSError:
            logger.warning("spaCy model not found, using basic tokenization")
            self.nlp = None
        
        # Content type patterns
        self.content_patterns = {
            ContentType.ACADEMIC_PAPER: {
                "section_patterns": [
                    r'\n(?:Abstract|Introduction|Methods|Results|Discussion|Conclusion|References)\b',
                    r'\n\d+\.\s+[A-Z][^.]*\.',
                    r'\n(?:\d+\.?\s*)?[A-Z][^.]*(?:analysis|study|research|experiment)'
                ],
                "sentence_patterns": [r'[.!?]+\s+'],
                "min_chunk_size": 800,
                "max_chunk_size": 3000,
                "overlap_ratio": 0.15
            },
            ContentType.MEDICAL_REPORT: {
                "section_patterns": [
                    r'\n(?:Patient Information|Clinical Findings|Diagnosis|Treatment|Prognosis|Follow-up)\b',
                    r'\n(?:History|Examination|Laboratory|Imaging|Assessment)\b'
                ],
                "sentence_patterns": [r'[.!?]+\s+'],
                "min_chunk_size": 600,
                "max_chunk_size": 2500,
                "overlap_ratio": 0.2
            },
            ContentType.LEGAL_DOCUMENT: {
                "section_patterns": [
                    r'\n(?:WHEREAS|THEREFORE|NOW|THEREFORE|IN WITNESS)\b',
                    r'\n(?:Article|Section|Clause|Paragraph)\s+\d+',
                    r'\n\d+\.\s+[A-Z][^.]*\.'
                ],
                "sentence_patterns": [r'[.!?;]+\s+'],
                "min_chunk_size": 1000,
                "max_chunk_size": 4000,
                "overlap_ratio": 0.1
            },
            ContentType.NEWS_ARTICLE: {
                "section_patterns": [
                    r'\n(?:By\s+[A-Z][a-z]+\s+[A-Z][a-z]+)',
                    r'\n(?:[A-Z][^.]*\s-\s*)',
                    r'\n(?:---|\*\*\*)'
                ],
                "sentence_patterns": [r'[.!?]+\s+'],
                "min_chunk_size": 400,
                "max_chunk_size": 2000,
                "overlap_ratio": 0.1
            },
            ContentType.TECHNICAL_MANUAL: {
                "section_patterns": [
                    r'\n(?:Chapter|Section|Step|Procedure|Instructions)\b',
                    r'\n\d+\.\s+[A-Z][^.]*\.',
                    r'\n(?:WARNING|CAUTION|NOTE|IMPORTANT)\b'
                ],
                "sentence_patterns": [r'[.!?]+\s+'],
                "min_chunk_size": 500,
                "max_chunk_size": 3000,
                "overlap_ratio": 0.15
            },
            ContentType.GENERAL_TEXT: {
                "section_patterns": [
                    r'\n\s*\n',  # Paragraph breaks
                    r'\n\d+\.\s*',
                    r'\n(?:[A-Z][a-z]+\s+)+:'
                ],
                "sentence_patterns": [r'[.!?]+\s+'],
                "min_chunk_size": 500,
                "max_chunk_size": 4000,
                "overlap_ratio": 0.1
            }
        }
        
        # Semantic boundary indicators
        self.semantic_boundary_patterns = [
            r'\n\s*\n',  # Double newlines (paragraphs)
            r'[.!?]+\s+[A-Z]',  # Sentence boundaries
            r'\n\d+\.\s*',  # Numbered lists
            r'\n(?:[A-Z][a-z]+\s+)+:',  # Headers
            r'\n(?:---|\*\*\*|\_\_\_)',  # Horizontal rules
            r'\n(?:Figure|Table|Chart|Diagram)\s+\d+',  # Figure/table references
        ]
        
        # Compile regex patterns
        self._compile_patterns()
        
        logger.info("Initialized AdaptiveChunker")
    
    def _compile_patterns(self):
        """Compile regex patterns for efficiency"""
        self.compiled_patterns = {}
        
        for content_type, patterns in self.content_patterns.items():
            self.compiled_patterns[content_type] = {
                "section_patterns": [
                    re.compile(pattern, re.IGNORECASE | re.MULTILINE)
                    for pattern in patterns["section_patterns"]
                ],
                "sentence_patterns": [
                    re.compile(pattern, re.MULTILINE)
                    for pattern in patterns["sentence_patterns"]
                ]
            }
        
        # Compile semantic boundary patterns
        self.compiled_semantic_patterns = [
            re.compile(pattern, re.MULTILINE)
            for pattern in self.semantic_boundary_patterns
        ]
    
    async def chunk_text(
        self, 
        text: str, 
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[TextChunk]:
        """Chunk text using adaptive strategies"""
        try:
            if not text or not text.strip():
                return []
            
            # Detect content type
            content_type = self._detect_content_type(text, metadata)
            
            # Get content-specific configuration
            content_config = self.content_patterns[content_type]
            
            # Find semantic boundaries
            boundaries = await self._find_semantic_boundaries(text, content_type)
            
            # Create chunks based on boundaries and size constraints
            chunks = await self._create_chunks(
                text, boundaries, content_type, content_config, metadata
            )
            
            # Apply dynamic overlap if enabled
            if self.config.dynamic_overlap:
                chunks = await self._apply_dynamic_overlap(chunks)
            
            # Calculate semantic scores
            chunks = await self._calculate_semantic_scores(chunks)
            
            logger.info(f"Chunked text into {len(chunks)} chunks (content type: {content_type.value})")
            return chunks
            
        except Exception as e:
            logger.error(f"Text chunking failed: {e}")
            raise
    
    def _detect_content_type(
        self, 
        text: str, 
        metadata: Optional[Dict[str, Any]] = None
    ) -> ContentType:
        """Detect content type based on text and metadata"""
        if not self.config.content_type_aware:
            return ContentType.GENERAL_TEXT
        
        # Check metadata first
        if metadata:
            content_type_hint = metadata.get("content_type", "").lower()
            if content_type_hint:
                for ct in ContentType:
                    if ct.value == content_type_hint:
                        return ct
        
        # Analyze text patterns
        scores = {}
        
        for content_type in ContentType:
            score = 0
            patterns = self.content_patterns[content_type]["section_patterns"]
            
            for pattern in patterns:
                matches = len(re.findall(pattern, text, re.IGNORECASE))
                score += matches
            
            scores[content_type] = score
        
        # Return content type with highest score
        best_type = max(scores, key=scores.get)
        
        # If no clear winner, use general text
        if scores[best_type] == 0:
            return ContentType.GENERAL_TEXT
        
        return best_type
    
    async def _find_semantic_boundaries(
        self, 
        text: str, 
        content_type: ContentType
    ) -> List[int]:
        """Find semantic boundary positions in text"""
        boundaries = [0]  # Start of text
        
        if not self.config.semantic_boundaries:
            # Simple sentence-based boundaries
            sentences = sent_tokenize(text)
            current_pos = 0
            for sentence in sentences:
                current_pos = text.find(sentence, current_pos)
                if current_pos != -1:
                    boundaries.append(current_pos + len(sentence))
                    current_pos += len(sentence)
            return boundaries
        
        # Use content-specific patterns
        content_patterns = self.compiled_patterns.get(content_type)
        
        if content_patterns:
            # Find section boundaries
            for pattern in content_patterns["section_patterns"]:
                for match in pattern.finditer(text):
                    boundaries.append(match.start())
        
        # Find general semantic boundaries
        for pattern in self.compiled_semantic_patterns:
            for match in pattern.finditer(text):
                boundaries.append(match.start())
        
        # Add sentence boundaries as fallback
        sentences = sent_tokenize(text)
        current_pos = 0
        for sentence in sentences:
            current_pos = text.find(sentence, current_pos)
            if current_pos != -1:
                boundaries.append(current_pos + len(sentence))
                current_pos += len(sentence)
        
        # Sort and deduplicate boundaries
        boundaries = sorted(list(set(boundaries)))
        
        # Filter out boundaries that are too close to each other
        min_distance = 50  # Minimum characters between boundaries
        filtered_boundaries = [boundaries[0]]
        
        for boundary in boundaries[1:]:
            if boundary - filtered_boundaries[-1] >= min_distance:
                filtered_boundaries.append(boundary)
        
        return filtered_boundaries
    
    async def _create_chunks(
        self,
        text: str,
        boundaries: List[int],
        content_type: ContentType,
        content_config: Dict[str, Any],
        metadata: Optional[Dict[str, Any]]
    ) -> List[TextChunk]:
        """Create chunks based on boundaries and size constraints"""
        chunks = []
        chunk_id = 0
        
        # Get size constraints
        min_size = content_config.get("min_chunk_size", self.config.min_chunk_size)
        max_size = content_config.get("max_chunk_size", self.config.max_chunk_size)
        
        i = 0
        while i < len(boundaries) - 1:
            start_pos = boundaries[i]
            
            # Find the best end position
            end_pos = await self._find_optimal_end_position(
                text, start_pos, boundaries, i, max_size
            )
            
            # Extract chunk text
            chunk_text = text[start_pos:end_pos].strip()
            
            # Validate chunk size
            if len(chunk_text) < min_size and i + 1 < len(boundaries):
                # Try to extend the chunk
                next_boundary = boundaries[i + 1] if i + 1 < len(boundaries) else len(text)
                extended_end = min(start_pos + max_size, next_boundary)
                chunk_text = text[start_pos:extended_end].strip()
            
            # Skip if still too small (unless it's the last chunk)
            if len(chunk_text) < min_size and i + 1 < len(boundaries):
                i += 1
                continue
            
            # Create chunk
            chunk = await self._create_chunk(
                chunk_id, chunk_text, start_pos, end_pos, content_type, metadata
            )
            
            if chunk:
                chunks.append(chunk)
                chunk_id += 1
            
            # Move to next boundary
            i += 1
        
        return chunks
    
    async def _find_optimal_end_position(
        self,
        text: str,
        start_pos: int,
        boundaries: List[int],
        current_boundary_idx: int,
        max_size: int
    ) -> int:
        """Find the optimal end position for a chunk"""
        max_end = start_pos + max_size
        
        # Look for the best boundary within size limit
        best_end = start_pos + max_size  # Default to max size
        
        for j in range(current_boundary_idx + 1, len(boundaries)):
            boundary_pos = boundaries[j]
            
            if boundary_pos > max_end:
                break
            
            # Prefer boundaries that create complete sentences
            if self._is_complete_sentence(text[start_pos:boundary_pos]):
                best_end = boundary_pos
            else:
                # Check if we can extend to next boundary
                if j + 1 < len(boundaries) and boundaries[j + 1] <= max_end:
                    continue
                else:
                    best_end = boundary_pos
        
        # Ensure we don't exceed text length
        return min(best_end, len(text))
    
    def _is_complete_sentence(self, text: str) -> bool:
        """Check if text ends with a complete sentence"""
        text = text.strip()
        if not text:
            return False
        
        # Check for sentence ending punctuation
        return text[-1] in '.!?' and len(text) > 10
    
    async def _create_chunk(
        self,
        chunk_id: int,
        text: str,
        start_pos: int,
        end_pos: int,
        content_type: ContentType,
        metadata: Optional[Dict[str, Any]]
    ) -> Optional[TextChunk]:
        """Create a TextChunk object"""
        try:
            # Calculate basic statistics
            word_count = len(word_tokenize(text))
            sentence_count = len(sent_tokenize(text))
            
            # Create chunk metadata
            chunk_metadata = {
                "content_type": content_type.value,
                "chunk_strategy": "adaptive_semantic"
            }
            
            if self.config.preserve_metadata and metadata:
                chunk_metadata.update(metadata)
            
            chunk = TextChunk(
                chunk_id=f"chunk_{chunk_id}",
                text=text,
                start_position=start_pos,
                end_position=end_pos,
                word_count=word_count,
                sentence_count=sentence_count,
                overlap=0,  # Will be calculated later
                metadata=chunk_metadata,
                chunk_type=content_type.value,
                semantic_score=0.0,  # Will be calculated later
                created_at=datetime.now(timezone.utc)
            )
            
            return chunk
            
        except Exception as e:
            logger.error(f"Failed to create chunk {chunk_id}: {e}")
            return None
    
    async def _apply_dynamic_overlap(self, chunks: List[TextChunk]) -> List[TextChunk]:
        """Apply dynamic overlap between chunks"""
        if len(chunks) < 2:
            return chunks
        
        for i in range(1, len(chunks)):
            prev_chunk = chunks[i - 1]
            curr_chunk = chunks[i]
            
            # Calculate overlap based on content similarity
            overlap_size = await self._calculate_overlap_size(prev_chunk, curr_chunk)
            
            if overlap_size > 0:
                # Add overlap text to current chunk
                overlap_text = prev_chunk.text[-overlap_size:]
                curr_chunk.text = overlap_text + curr_chunk.text
                curr_chunk.overlap = overlap_size
                curr_chunk.start_position -= overlap_size
        
        return chunks
    
    async def _calculate_overlap_size(self, chunk1: TextChunk, chunk2: TextChunk) -> int:
        """Calculate optimal overlap size between two chunks"""
        # Base overlap ratio
        base_overlap = int(len(chunk1.text) * self.config.overlap_ratio)
        
        # Adjust based on content similarity
        similarity = await self._calculate_content_similarity(chunk1.text, chunk2.text)
        
        # Reduce overlap for high similarity (to avoid redundancy)
        if similarity > 0.8:
            return int(base_overlap * 0.5)
        elif similarity > 0.6:
            return int(base_overlap * 0.7)
        else:
            return base_overlap
    
    async def _calculate_content_similarity(self, text1: str, text2: str) -> float:
        """Calculate semantic similarity between two text segments"""
        # Simple word overlap similarity for now
        # TODO: Implement more sophisticated similarity using embeddings
        
        words1 = set(word_tokenize(text1.lower()))
        words2 = set(word_tokenize(text2.lower()))
        
        # Remove stopwords
        try:
            stop_words = set(stopwords.words('english'))
            words1 -= stop_words
            words2 -= stop_words
        except Exception:
            pass
        
        # Calculate Jaccard similarity
        intersection = len(words1.intersection(words2))
        union = len(words1.union(words2))
        
        return intersection / union if union > 0 else 0.0
    
    async def _calculate_semantic_scores(self, chunks: List[TextChunk]) -> List[TextChunk]:
        """Calculate semantic scores for chunks"""
        for chunk in chunks:
            # Simple semantic score based on various factors
            score = 0.0
            
            # Length factor (prefer medium-length chunks)
            length_score = 1.0 - abs(len(chunk.text) - 1500) / 1500
            score += length_score * 0.3
            
            # Sentence completeness factor
            if self._is_complete_sentence(chunk.text):
                score += 0.3
            
            # Word diversity factor
            words = word_tokenize(chunk.text.lower())
            unique_words = len(set(words))
            word_diversity = unique_words / len(words) if words else 0
            score += word_diversity * 0.2
            
            # Entity density factor (placeholder)
            # TODO: Implement actual entity density calculation
            score += 0.2  # Default value
            
            chunk.semantic_score = min(score, 1.0)
        
        return chunks
    
    def get_chunking_statistics(self, chunks: List[TextChunk]) -> Dict[str, Any]:
        """Get statistics about chunking results"""
        if not chunks:
            return {}
        
        chunk_sizes = [len(chunk.text) for chunk in chunks]
        word_counts = [chunk.word_count for chunk in chunks]
        sentence_counts = [chunk.sentence_count for chunk in chunks]
        semantic_scores = [chunk.semantic_score for chunk in chunks]
        
        return {
            "total_chunks": len(chunks),
            "size_statistics": {
                "min": min(chunk_sizes),
                "max": max(chunk_sizes),
                "mean": np.mean(chunk_sizes),
                "median": np.median(chunk_sizes),
                "std": np.std(chunk_sizes)
            },
            "word_count_statistics": {
                "min": min(word_counts),
                "max": max(word_counts),
                "mean": np.mean(word_counts),
                "median": np.median(word_counts),
                "std": np.std(word_counts)
            },
            "sentence_count_statistics": {
                "min": min(sentence_counts),
                "max": max(sentence_counts),
                "mean": np.mean(sentence_counts),
                "median": np.median(sentence_counts),
                "std": np.std(sentence_counts)
            },
            "semantic_score_statistics": {
                "min": min(semantic_scores),
                "max": max(semantic_scores),
                "mean": np.mean(semantic_scores),
                "median": np.median(semantic_scores),
                "std": np.std(semantic_scores)
            },
            "overlap_statistics": {
                "chunks_with_overlap": sum(1 for chunk in chunks if chunk.overlap > 0),
                "total_overlap_chars": sum(chunk.overlap for chunk in chunks),
                "average_overlap": np.mean([chunk.overlap for chunk in chunks if chunk.overlap > 0]) if any(chunk.overlap > 0 for chunk in chunks) else 0
            }
        }
