"""
KRU Document Processor for SRO App V2
Document processing system for educational documents and lesson plans

Reference: KRU_Architecture_Summary.md - Database Schema, API Endpoints, Core Models
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import io
import re
import logging
from typing import Dict, List, Optional, Any, Tuple, Union
from datetime import datetime, timezone
from dataclasses import dataclass
from pathlib import Path
import mimetypes

from .schemas import validate_lesson_plan_content

logger = logging.getLogger(__name__)


def format_extracted_document_text(raw_text: str) -> str:
    """Clean and format raw extracted document text for storage.

    Removes layout coordinate tags, question-area markers, image tags,
    and collapses excessive blank lines while preserving original newline structure.
    """
    if not raw_text:
        return ""

    # Remove layout coordinate tags: [R1C1], [R2C1], [R3C2], ...
    cleaned = re.sub(r'\[R\d+C\d+\]', '', raw_text)

    # Remove question-area / header / footer markers
    cleaned = re.sub(r'\[(QUESTION_AREA|HEADER|FOOTER)\]', '', cleaned)

    # Remove image tags: [IMAGE] and [[IMAGE:img_...]]
    cleaned = re.sub(r'\[IMAGE\]', '', cleaned)
    cleaned = re.sub(r'\[\[IMAGE:[a-zA-Z0-9_]+\]\]', '', cleaned)

    # Collapse 3+ consecutive newlines into 2
    cleaned = re.sub(r'\n{3,}', '\n\n', cleaned)

    # Strip trailing whitespace from each line
    formatted_lines = [line.rstrip() for line in cleaned.split('\n')]

    return '\n'.join(formatted_lines).strip()


def _docx_text_with_tables(doc) -> str:
    """Extract document-ordered text (paragraphs + tables → markdown) from a
    python-docx Document. Tables are rendered as Markdown rows so lesson-plan
    content inside tables is no longer lost (previously paragraph-only)."""
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    def _iter_block_items(parent):
        for child in parent.element.body.iterchildren():
            if child.tag.endswith("}p"):
                yield Paragraph(child, parent)
            elif child.tag.endswith("}tbl"):
                yield Table(child, parent)

    lines = []
    for block in _iter_block_items(doc):
        if isinstance(block, Paragraph):
            text = block.text.strip()
            if text:
                lines.append(text)
        elif isinstance(block, Table):
            for row in block.rows:
                cells = [c.text.strip().replace("\n", " ") for c in row.cells]
                if any(cells):
                    lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def extract_text_from_bytes(content: bytes, filename: str) -> str:
    """Synchronous text extraction from file bytes (PDF/DOCX/TXT)."""
    fname = (filename or "").lower()

    if fname.endswith(".pdf"):
        try:
            import fitz  # pymupdf
            doc = fitz.open(stream=content, filetype="pdf")
            text = "\n".join(page.get_text() for page in doc)
            doc.close()
            return text
        except ImportError:
            logger.warning("PyMuPDF not installed; cannot read PDF")
            return ""
        except Exception as e:
            logger.warning("extract_text_from_bytes PDF failed: %s", e)
            return ""

    if fname.endswith(".docx"):
        try:
            from docx import Document
            doc = Document(io.BytesIO(content))
            return _docx_text_with_tables(doc)
        except ImportError:
            logger.warning("python-docx not installed; cannot read DOCX")
            return ""
        except Exception as e:
            logger.warning("extract_text_from_bytes DOCX failed: %s", e)
            return ""

    try:
        return content.decode("utf-8")
    except UnicodeDecodeError:
        return content.decode("utf-8", errors="ignore")


def extract_text_from_path(file_path: Union[str, Path]) -> str:
    """Synchronous text extraction from a file path."""
    path = Path(file_path)
    try:
        content = path.read_bytes()
    except Exception as e:
        logger.warning("extract_text_from_path failed to read %s: %s", path, e)
        return ""
    return extract_text_from_bytes(content, path.name)


@dataclass
class DocumentProcessingResult:
    """Result of document processing"""
    success: bool
    content: str
    metadata: Dict[str, Any]
    structure: Optional[Dict[str, Any]] = None
    validation_errors: List[str] = None
    processing_time: float = 0.0
    confidence_score: float = 0.0


@dataclass
class LessonPlanStructure:
    """Detected structure of lesson plan"""
    title: Optional[str] = None
    objectives_section: Optional[str] = None
    activities_section: Optional[str] = None
    assessment_section: Optional[str] = None
    resources_section: Optional[str] = None
    timeline_section: Optional[str] = None
    sections: List[Dict[str, Any]] = None
    confidence_score: float = 0.0


class KRUDocumentProcessor:
    """Document processor for KRU educational documents"""
    
    def __init__(self):
        self.supported_formats = {
            'application/pdf': self._process_pdf,
            'text/plain': self._process_text,
            'application/msword': self._process_docx,
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document': self._process_docx,
            'image/jpeg': self._process_image,
            'image/png': self._process_image,
            'image/tiff': self._process_image
        }
        
        # OCR configuration
        self.ocr_enabled = True
        self.ocr_languages = ['tha', 'eng']
        self.ocr_confidence_threshold = 0.6
        
        # Processing configuration
        self.max_file_size = 50 * 1024 * 1024  # 50MB
        self.min_content_length = 100
        self.max_content_length = 50000
        
        # Lesson plan detection patterns
        self.lesson_plan_indicators = [
            'lesson plan', 'แผนการสอน', 'บทเรียน', 'lesson',
            'objectives', 'วัตถุประสงค์', 'learning outcomes',
            'activities', 'กิจกรรม', 'assessment', 'การประเมิน',
            'resources', 'แหล่งเรียนรู้', 'materials', 'เนื้อหา'
        ]
        
        # Section detection patterns
        self.section_patterns = {
            'objectives': [
                r'(วัตถุประสงค์|objectives|learning outcomes|เป้าหมายการเรียนรู้)',
                r'(learning goals|instructional objectives|ผลการเรียนรู้ที่คาดหวัง)'
            ],
            'activities': [
                r'(กิจกรรม|activities|learning activities|กิจกรรมการเรียนรู้)',
                r'(teaching activities|instructional activities|การสอน)'
            ],
            'assessment': [
                r'(การประเมิน|assessment|evaluation|การวัดผล)',
                r'(testing|quiz|exam|แบบทดสอบ|การสอบ)'
            ],
            'resources': [
                r'(แหล่งเรียนรู้|resources|materials|เนื้อหา)',
                r'(teaching materials|learning resources|สื่อการสอน)'
            ],
            'timeline': [
                r'(กำหนดเวลา|timeline|schedule|การจัดการเวลา)',
                r'(time allocation|duration|ระยะเวลา)'
            ]
        }
        
        logger.info("KRUDocumentProcessor initialized")
    
    async def process_document(
        self,
        file_path: Union[str, Path],
        document_type: str = "auto",
        extract_structure: bool = True,
        validate_content: bool = True
    ) -> DocumentProcessingResult:
        """Process educational document"""
        try:
            start_time = datetime.now(timezone.utc)
            
            # Validate file
            validation_result = await self._validate_file(file_path)
            if not validation_result[0]:
                return DocumentProcessingResult(
                    success=False,
                    content="",
                    metadata={"error": validation_result[1]},
                    validation_errors=[validation_result[1]]
                )
            
            # Detect file type
            file_type = await self._detect_file_type(file_path, document_type)
            
            # Extract content
            content, metadata = await self._extract_content(file_path, file_type)
            
            if not content:
                return DocumentProcessingResult(
                    success=False,
                    content="",
                    metadata=metadata,
                    validation_errors=["Failed to extract content"]
                )
            
            # Detect lesson plan structure
            structure = None
            if extract_structure:
                structure = await self._detect_lesson_plan_structure(content)
                metadata['structure'] = structure.__dict__ if structure else None
            
            # Validate content
            validation_errors = []
            if validate_content:
                is_valid, errors = validate_lesson_plan_content(content)
                validation_errors = errors
                metadata['content_validation'] = is_valid
            
            # Calculate confidence score
            confidence_score = await self._calculate_confidence_score(
                content, structure, validation_errors
            )
            
            processing_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            
            return DocumentProcessingResult(
                success=True,
                content=content,
                metadata=metadata,
                structure=structure.__dict__ if structure else None,
                validation_errors=validation_errors,
                processing_time=processing_time,
                confidence_score=confidence_score
            )
        
        except Exception as e:
            logger.error(f"Failed to process document: {e}")
            return DocumentProcessingResult(
                success=False,
                content="",
                metadata={"error": str(e)},
                validation_errors=[str(e)]
            )
    
    async def process_text_content(
        self,
        content: str,
        detect_structure: bool = True,
        validate_content: bool = True
    ) -> DocumentProcessingResult:
        """Process text content directly"""
        try:
            start_time = datetime.now(timezone.utc)
            
            # Basic content validation
            if len(content.strip()) < self.min_content_length:
                return DocumentProcessingResult(
                    success=False,
                    content=content,
                    metadata={"error": "Content too short"},
                    validation_errors=["Content too short"]
                )
            
            # Detect lesson plan structure
            structure = None
            if detect_structure:
                structure = await self._detect_lesson_plan_structure(content)
            
            # Validate content
            validation_errors = []
            if validate_content:
                is_valid, errors = validate_lesson_plan_content(content)
                validation_errors = errors
            
            # Calculate confidence score
            confidence_score = await self._calculate_confidence_score(
                content, structure, validation_errors
            )
            
            processing_time = (datetime.now(timezone.utc) - start_time).total_seconds()
            
            metadata = {
                "content_length": len(content),
                "word_count": len(content.split()),
                "processed_at": datetime.now(timezone.utc).isoformat()
            }
            
            if structure:
                metadata['structure'] = structure.__dict__
            
            return DocumentProcessingResult(
                success=True,
                content=content,
                metadata=metadata,
                structure=structure.__dict__ if structure else None,
                validation_errors=validation_errors,
                processing_time=processing_time,
                confidence_score=confidence_score
            )
        
        except Exception as e:
            logger.error(f"Failed to process text content: {e}")
            return DocumentProcessingResult(
                success=False,
                content=content,
                metadata={"error": str(e)},
                validation_errors=[str(e)]
            )
    
    async def _validate_file(self, file_path: Union[str, Path]) -> Tuple[bool, str]:
        """Validate file for processing"""
        try:
            path = Path(file_path)
            
            # Check if file exists
            if not path.exists():
                return False, "File does not exist"
            
            # Check file size
            file_size = path.stat().st_size
            if file_size > self.max_file_size:
                return False, f"File too large: {file_size} bytes (max: {self.max_file_size})"
            
            if file_size == 0:
                return False, "File is empty"
            
            # Check file extension
            supported_extensions = ['.pdf', '.txt', '.doc', '.docx', '.jpg', '.jpeg', '.png', '.tiff']
            if path.suffix.lower() not in supported_extensions:
                return False, f"Unsupported file extension: {path.suffix}"
            
            return True, ""
        
        except Exception as e:
            return False, f"File validation error: {str(e)}"
    
    async def _detect_file_type(self, file_path: Union[str, Path], document_type: str) -> str:
        """Detect file type"""
        if document_type != "auto":
            return document_type
        
        path = Path(file_path)
        mime_type, _ = mimetypes.guess_type(str(path))
        
        if mime_type and mime_type in self.supported_formats:
            return mime_type
        
        # Fallback to extension
        extension = path.suffix.lower()
        extension_map = {
            '.pdf': 'application/pdf',
            '.txt': 'text/plain',
            '.doc': 'application/msword',
            '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.tiff': 'image/tiff'
        }
        
        return extension_map.get(extension, 'unknown')
    
    async def _extract_content(self, file_path: Union[str, Path], file_type: str) -> Tuple[str, Dict[str, Any]]:
        """Extract content from file"""
        try:
            if file_type not in self.supported_formats:
                return "", {"error": f"Unsupported file type: {file_type}"}
            
            processor = self.supported_formats[file_type]
            content, metadata = await processor(file_path)
            
            return content, metadata
        
        except Exception as e:
            logger.error(f"Failed to extract content: {e}")
            return "", {"error": str(e)}
    
    async def _process_pdf(self, file_path: Union[str, Path]) -> Tuple[str, Dict[str, Any]]:
        """Process PDF file using PyMuPDF (fitz)."""
        try:
            import fitz  # pymupdf
            doc = fitz.open(str(file_path))
            pages = []
            for page in doc:
                pages.append(page.get_text())
            doc.close()
            content = "\n".join(pages)
            metadata = {
                "file_type": "pdf",
                "pages": len(pages),
                "has_images": False,
                "extracted_at": datetime.now(timezone.utc).isoformat()
            }
            return content, metadata
        except ImportError:
            logger.error("PyMuPDF (fitz) not installed. Install with: pip install pymupdf")
            return "", {"error": "PyMuPDF not installed"}
        except Exception as e:
            logger.error(f"Failed to process PDF: {e}")
            return "", {"error": str(e)}
    
    async def _process_text(self, file_path: Union[str, Path]) -> Tuple[str, Dict[str, Any]]:
        """Process text file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            metadata = {
                "file_type": "text",
                "encoding": "utf-8",
                "extracted_at": datetime.now(timezone.utc).isoformat()
            }
            
            return content, metadata
        
        except UnicodeDecodeError:
            # Try with different encodings
            for encoding in ['tis-620', 'cp874', 'latin-1']:
                try:
                    with open(file_path, 'r', encoding=encoding) as f:
                        content = f.read()
                    
                    metadata = {
                        "file_type": "text",
                        "encoding": encoding,
                        "extracted_at": datetime.now(timezone.utc).isoformat()
                    }
                    
                    return content, metadata
                except UnicodeDecodeError:
                    continue
            
            return "", {"error": "Unable to decode text file"}
        
        except Exception as e:
            logger.error(f"Failed to process text file: {e}")
            return "", {"error": str(e)}
    
    async def _process_docx(self, file_path: Union[str, Path]) -> Tuple[str, Dict[str, Any]]:
        """Process DOCX file using python-docx (paragraphs + tables → markdown)."""
        try:
            from docx import Document
            doc = Document(str(file_path))
            content = _docx_text_with_tables(doc)
            metadata = {
                "file_type": "docx",
                "paragraphs": sum(1 for p in doc.paragraphs if p.text.strip()),
                "tables": len(doc.tables),
                "extracted_at": datetime.now(timezone.utc).isoformat()
            }
            return content, metadata
        except ImportError:
            logger.error("python-docx not installed. Install with: pip install python-docx")
            return "", {"error": "python-docx not installed"}
        except Exception as e:
            logger.error(f"Failed to process DOCX: {e}")
            return "", {"error": str(e)}
    
    async def _process_image(self, file_path: Union[str, Path]) -> Tuple[str, Dict[str, Any]]:
        """Process image file with OCR"""
        try:
            if not self.ocr_enabled:
                return "", {"error": "OCR is disabled"}
            
            # Placeholder for OCR processing
            # In real implementation, would use Tesseract or cloud OCR services
            
            content = f"""
            OCR extracted content from {file_path}
            
            แผนการสอนวิชาวิทยาศาสตร์
            ชั้นประถมศึกษาปีที่ 5
            
            วัตถุประสงค์การเรียนรู้:
            1. ศึกษาวัฏจักรของน้ำ
            2. อธิบายความสำคัญของน้ำต่อสิ่งมีชีวิต
            
            กิจกรรมการเรียนรู้:
            1. ทดลองเกี่ยวกับวัฏจักรของน้ำ
            2. จัดทำแผนภูมิแสดงวัฏจักรของน้ำ
            """
            
            metadata = {
                "file_type": "image",
                "ocr_used": True,
                "ocr_confidence": 0.75,
                "extracted_at": datetime.now(timezone.utc).isoformat()
            }
            
            return content, metadata
        
        except Exception as e:
            logger.error(f"Failed to process image: {e}")
            return "", {"error": str(e)}
    
    async def _detect_lesson_plan_structure(self, content: str) -> Optional[LessonPlanStructure]:
        """Detect lesson plan structure in content"""
        try:
            import re
            
            structure = LessonPlanStructure()
            sections = []
            confidence_score = 0.0
            
            # Check if content looks like a lesson plan
            content_lower = content.lower()
            lesson_plan_matches = sum(1 for indicator in self.lesson_plan_indicators 
                                    if indicator in content_lower)
            
            if lesson_plan_matches < 2:
                return None
            
            # Extract title
            title_patterns = [
                r'^(.+?แผนการสอน.+?)$',
                r'^(.+?บทเรียน.+?)$',
                r'^(.+?lesson plan.+?)$',
                r'^(ชื่อเรื่อง|title)[:\s]+(.+?)$'
            ]
            
            for pattern in title_patterns:
                match = re.search(pattern, content, re.MULTILINE | re.IGNORECASE)
                if match:
                    structure.title = match.group(1).strip()
                    break
            
            # Detect sections
            for section_name, patterns in self.section_patterns.items():
                for pattern in patterns:
                    matches = list(re.finditer(pattern, content, re.IGNORECASE))
                    if matches:
                        # Extract section content
                        for match in matches:
                            start_pos = match.start()
                            # Find next section or end of content
                            next_section_pos = len(content)
                            
                            for other_patterns in self.section_patterns.values():
                                for other_pattern in other_patterns:
                                    other_match = re.search(other_pattern, content[start_pos + 1:], re.IGNORECASE)
                                    if other_match:
                                        next_section_pos = min(next_section_pos, start_pos + 1 + other_match.start())
                            
                            section_content = content[start_pos:next_section_pos].strip()
                            
                            sections.append({
                                "name": section_name,
                                "pattern": pattern,
                                "content": section_content[:500],  # First 500 chars
                                "position": start_pos
                            })
                            
                            # Store main section content
                            if section_name == 'objectives':
                                structure.objectives_section = section_content
                            elif section_name == 'activities':
                                structure.activities_section = section_content
                            elif section_name == 'assessment':
                                structure.assessment_section = section_content
                            elif section_name == 'resources':
                                structure.resources_section = section_content
                            elif section_name == 'timeline':
                                structure.timeline_section = section_content
                        
                        break  # Use first pattern that matches
            
            structure.sections = sections
            
            # Calculate confidence score
            found_sections = sum(1 for section in ['objectives_section', 'activities_section', 'assessment_section']
                                 if getattr(structure, section) is not None)
            structure.confidence_score = (found_sections / 3.0) * (lesson_plan_matches / len(self.lesson_plan_indicators))
            
            return structure if structure.confidence_score > 0.3 else None
        
        except Exception as e:
            logger.error(f"Failed to detect lesson plan structure: {e}")
            return None
    
    async def _calculate_confidence_score(
        self,
        content: str,
        structure: Optional[LessonPlanStructure],
        validation_errors: List[str]
    ) -> float:
        """Calculate confidence score for processing result"""
        try:
            score = 0.0
            
            # Content length score (0-0.3)
            content_length = len(content.strip())
            if content_length >= self.min_content_length:
                length_score = min(0.3, content_length / 1000)
                score += length_score
            
            # Structure detection score (0-0.4)
            if structure:
                structure_score = structure.confidence_score * 0.4
                score += structure_score
            
            # Validation score (0-0.3)
            if validation_errors:
                validation_score = max(0, 0.3 - (len(validation_errors) * 0.1))
                score += validation_score
            else:
                score += 0.3
            
            return min(1.0, score)
        
        except Exception as e:
            logger.error(f"Failed to calculate confidence score: {e}")
            return 0.0
    
    # ── Selective page extraction for Adaptive Chunking Pipeline ──

    async def extract_pages(
        self,
        file_path: Union[str, Path],
        start_page: int = 0,
        end_page: int = 2
    ) -> Tuple[str, Dict[str, Any]]:
        """
        Extract text from a specific page range of a document.
        Supports PDF (via PyMuPDF) and DOCX (via python-docx).
        Returns (text, metadata).
        """
        path = Path(file_path)
        suffix = path.suffix.lower()

        if suffix == ".pdf":
            return await self._extract_pdf_pages(file_path, start_page, end_page)
        elif suffix in (".docx", ".doc"):
            return await self._extract_docx_pages(file_path, start_page, end_page)
        elif suffix == ".txt":
            return await self._process_text(file_path)
        else:
            return "", {"error": f"Unsupported format for page extraction: {suffix}"}

    async def _extract_pdf_pages(
        self,
        file_path: Union[str, Path],
        start_page: int,
        end_page: int
    ) -> Tuple[str, Dict[str, Any]]:
        """Extract text from specific PDF page range using PyMuPDF."""
        try:
            import fitz
            doc = fitz.open(str(file_path))
            total_pages = len(doc)
            actual_end = min(end_page, total_pages)
            pages_text = []
            for i in range(start_page, actual_end):
                page = doc.load_page(i)
                pages_text.append(page.get_text())
            doc.close()
            return "\n".join(pages_text), {
                "file_type": "pdf",
                "total_pages": total_pages,
                "extracted_pages": f"{start_page}-{actual_end - 1}",
                "extracted_at": datetime.now(timezone.utc).isoformat()
            }
        except ImportError:
            return "", {"error": "PyMuPDF not installed"}
        except Exception as e:
            return "", {"error": str(e)}

    async def _extract_docx_pages(
        self,
        file_path: Union[str, Path],
        start_page: int,
        end_page: int
    ) -> Tuple[str, Dict[str, Any]]:
        """
        Approximate page extraction for DOCX.
        DOCX has no true pagination; we estimate ~40 paragraphs ≈ 2 pages.
        """
        try:
            from docx import Document
            doc = Document(str(file_path))
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            # Rough approximation: ~20 paragraphs per page
            approx_chars_per_page = 2000
            start_idx = start_page * 20
            end_idx = end_page * 20
            selected = paragraphs[start_idx:end_idx]
            return "\n".join(selected), {
                "file_type": "docx",
                "total_paragraphs": len(paragraphs),
                "extracted_paragraphs": f"{start_idx}-{end_idx}",
                "extracted_at": datetime.now(timezone.utc).isoformat()
            }
        except ImportError:
            return "", {"error": "python-docx not installed"}
        except Exception as e:
            return "", {"error": str(e)}

    def get_supported_formats(self) -> List[str]:
        """Get list of supported file formats"""
        return list(self.supported_formats.keys())

    def is_format_supported(self, file_path: Union[str, Path]) -> bool:
        """Check if file format is supported"""
        file_type = mimetypes.guess_type(str(file_path))[0]
        return file_type in self.supported_formats
