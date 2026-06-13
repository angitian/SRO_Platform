"""
Compression Engine for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Compression Engine
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.7.1: สร้าง Context Optimization
"""

import zlib
import json
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class CompressionResult:
    """Compression result"""
    original_size: int
    compressed_size: int
    compression_ratio: float
    method: str
    quality_score: float


class CompressionEngine:
    """
    Compression Engine for token optimization
    
    Implements:
    - Semantic compression
    - Lossless compression
    - Adaptive compression
    - Quality preservation
    """
    
    def __init__(self, engine_id: str):
        self._engine_id = engine_id
        
        # Compression statistics
        self._statistics = {
            'total_compressions': 0,
            'total_original_size': 0,
            'total_compressed_size': 0,
            'by_method': {}
        }
        
        logger.info(f"CompressionEngine '{engine_id}' initialized")
    
    def get_engine_id(self) -> str:
        """Get engine ID"""
        return self._engine_id
    
    def compress_lossless(self, data: str) -> CompressionResult:
        """
        Compress data using lossless compression
        
        Args:
            data: Data to compress
        
        Returns:
            Compression result
        """
        original_size = len(data.encode('utf-8'))
        
        # Use zlib for lossless compression
        compressed = zlib.compress(data.encode('utf-8'))
        compressed_size = len(compressed)
        
        compression_ratio = compressed_size / original_size if original_size > 0 else 1.0
        
        # Update statistics
        self._statistics['total_compressions'] += 1
        self._statistics['total_original_size'] += original_size
        self._statistics['total_compressed_size'] += compressed_size
        self._statistics['by_method']['lossless'] = self._statistics['by_method'].get('lossless', 0) + 1
        
        # Quality score (lossless = 1.0)
        quality_score = 1.0
        
        result = CompressionResult(
            original_size=original_size,
            compressed_size=compressed_size,
            compression_ratio=compression_ratio,
            method='lossless',
            quality_score=quality_score
        )
        
        logger.debug(f"Lossless compression: ratio={compression_ratio:.2f}")
        
        return result
    
    def compress_semantic(self, data: str, preserve_keys: List[str] = None) -> CompressionResult:
        """
        Compress data using semantic compression
        
        Args:
            data: Data to compress
            preserve_keys: Keys to preserve (for JSON data)
        
        Returns:
            Compression result
        """
        original_size = len(data.encode('utf-8'))
        
        # Try to parse as JSON for semantic compression
        try:
            json_data = json.loads(data)
            
            if preserve_keys:
                # Preserve only specified keys
                compressed_data = {k: json_data.get(k) for k in preserve_keys if k in json_data}
            else:
                # Remove null values and empty strings
                compressed_data = {
                    k: v for k, v in json_data.items()
                    if v is not None and v != ""
                }
            
            compressed = json.dumps(compressed_data, separators=(',', ':'))
        except (json.JSONDecodeError, AttributeError):
            # Fallback to simple text compression
            compressed = data.replace('  ', ' ').replace('\n\n', '\n').strip()
        
        compressed_size = len(compressed.encode('utf-8'))
        compression_ratio = compressed_size / original_size if original_size > 0 else 1.0
        
        # Update statistics
        self._statistics['total_compressions'] += 1
        self._statistics['total_original_size'] += original_size
        self._statistics['total_compressed_size'] += compressed_size
        self._statistics['by_method']['semantic'] = self._statistics['by_method'].get('semantic', 0) + 1
        
        # Quality score based on compression ratio
        quality_score = max(0, 1.0 - (compression_ratio - 0.5) * 2)
        
        result = CompressionResult(
            original_size=original_size,
            compressed_size=compressed_size,
            compression_ratio=compression_ratio,
            method='semantic',
            quality_score=quality_score
        )
        
        logger.debug(f"Semantic compression: ratio={compression_ratio:.2f}, quality={quality_score:.2f}")
        
        return result
    
    def compress_adaptive(
        self,
        data: str,
        target_ratio: float = 0.5,
        max_iterations: int = 3
    ) -> CompressionResult:
        """
        Compress data using adaptive compression
        
        Args:
            data: Data to compress
            target_ratio: Target compression ratio
            max_iterations: Maximum compression iterations
        
        Returns:
            Compression result
        """
        # Start with semantic compression
        result = self.compress_semantic(data)
        
        # If not compressed enough, try lossless
        if result.compression_ratio > target_ratio:
            lossless_result = self.compress_lossless(data)
            
            # Use the better method
            if lossless_result.compression_ratio < result.compression_ratio:
                result = lossless_result
        
        # Update statistics
        self._statistics['by_method']['adaptive'] = self._statistics['by_method'].get('adaptive', 0) + 1
        
        logger.debug(f"Adaptive compression: ratio={result.compression_ratio:.2f}")
        
        return result
    
    def decompress_lossless(self, compressed_data: bytes) -> Optional[str]:
        """
        Decompress lossless compressed data
        
        Args:
            compressed_data: Compressed data
        
        Returns:
            Decompressed data or None if failed
        """
        try:
            decompressed = zlib.decompress(compressed_data)
            return decompressed.decode('utf-8')
        except Exception as e:
            logger.error(f"Decompression failed: {str(e)}")
            return None
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get compression statistics"""
        total = self._statistics['total_compressions']
        
        if total == 0:
            return {
                'total_compressions': 0,
                'average_ratio': 0.0,
                'by_method': self._statistics['by_method'].copy()
            }
        
        avg_ratio = self._statistics['total_compressed_size'] / self._statistics['total_original_size'] if self._statistics['total_original_size'] > 0 else 0.0
        
        return {
            'total_compressions': total,
            'total_original_size': self._statistics['total_original_size'],
            'total_compressed_size': self._statistics['total_compressed_size'],
            'average_ratio': avg_ratio,
            'space_saved': self._statistics['total_original_size'] - self._statistics['total_compressed_size'],
            'by_method': self._statistics['by_method'].copy()
        }
    
    def reset_statistics(self) -> None:
        """Reset compression statistics"""
        self._statistics = {
            'total_compressions': 0,
            'total_original_size': 0,
            'total_compressed_size': 0,
            'by_method': {}
        }
        logger.info("Reset compression statistics")
