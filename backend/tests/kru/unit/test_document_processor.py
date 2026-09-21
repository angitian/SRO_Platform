# -*- coding: utf-8 -*-
"""Live tests for KRUDocumentProcessor (moved from tests/test_plugins/).

The legacy tests called process_document() with a dict and extract_content()
which no longer exist in the current API (process_document takes a file path;
content handling is process_text_content). These tests exercise the real
public surface used by _extraction_endpoints wave-1 scanning.
"""
import pytest

from plugins.kru.document_processor import KRUDocumentProcessor

LONG_TEXT = (
    "แผนการจัดการเรียนรู้ วิชาคณิตศาสตร์ ระดับชั้นประถมศึกษาปีที่ 4 เรื่องเศษส่วน "
    "จุดประสงค์การเรียนรู้ นักเรียนสามารถเปรียบเทียบเศษส่วนที่มีตัวส่วนเท่ากันได้ "
    "กิจกรรมการเรียนรู้ ครูอธิบายหลักการเปรียบเทียบเศษส่วน ให้นักเรียนทำแบบฝึกหัด "
    "การวัดและประเมินผล แบบทดสอบย่อย 10 ข้อ ใช้เวลา 50 นาที สื่อการเรียนรู้ หนังสือเรียน"
)


class TestKRUDocumentProcessor:
    def test_supported_formats(self):
        processor = KRUDocumentProcessor()
        fmts = processor.get_supported_formats()
        assert "application/pdf" in fmts
        assert "text/plain" in fmts
        assert "application/msword" in fmts

    def test_is_format_supported(self, tmp_path):
        processor = KRUDocumentProcessor()
        p = tmp_path / "plan.txt"
        p.write_text(LONG_TEXT, encoding="utf-8")
        assert processor.is_format_supported(str(p)) is True
        assert processor.is_format_supported(str(tmp_path / "plan.xyz")) is False

    @pytest.mark.asyncio
    async def test_process_text_document(self, tmp_path):
        processor = KRUDocumentProcessor()
        p = tmp_path / "plan.txt"
        p.write_text(LONG_TEXT, encoding="utf-8")
        result = await processor.process_document(str(p))
        assert result.success is True, result.metadata
        assert "คณิตศาสตร์" in result.content
        assert result.processing_time >= 0

    @pytest.mark.asyncio
    async def test_process_text_content(self):
        processor = KRUDocumentProcessor()
        result = await processor.process_text_content(LONG_TEXT)
        assert result.success is True, result.metadata
        assert "เศษส่วน" in result.content

    @pytest.mark.asyncio
    async def test_process_text_content_too_short(self):
        processor = KRUDocumentProcessor()
        result = await processor.process_text_content("สั้นเกินไป")
        assert result.success is False
        assert "too short" in " ".join(result.validation_errors or []).lower()
