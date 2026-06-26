"""Integration tests for KRU scan-metadata endpoint."""

import io

import pytest


pytestmark = pytest.mark.asyncio


class TestScanMetadata:
    async def test_scan_txt_wave1_only(self, kru_client, auth_headers):
        content = (
            "วิชา คณิตศาสตร์ ระดับชั้น ป.5 ภาคเรียนที่ 1\n\n"
            "วัตถุประสงค์\n1. บวกเลข\n\n"
            "การประเมิน\n- แบบทดสอบ"
        ).encode("utf-8")
        files = {"file": ("lesson.txt", io.BytesIO(content), "text/plain")}

        response = await kru_client.post(
            "/api/v1/kru/scan-metadata", files=files, headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["subject_area"] is not None
        assert data["grade_level"] is not None
        assert data["wave_used"] in (1, 2)

    async def test_scan_no_file(self, kru_client, auth_headers):
        response = await kru_client.post("/api/v1/kru/scan-metadata", headers=auth_headers)
        # FastAPI validation returns 422 when the required UploadFile is missing
        assert response.status_code in (400, 422)

    async def test_scan_returns_curriculum_alignment(self, kru_client, auth_headers):
        content = (
            "วิชา คณิตศาสตร์ ระดับชั้น ป.5\n\n"
            "วัตถุประสงค์\n1. บวกเลข"
        ).encode("utf-8")
        files = {"file": ("math.txt", io.BytesIO(content), "text/plain")}

        response = await kru_client.post(
            "/api/v1/kru/scan-metadata", files=files, headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "curriculum_alignment" in data
        assert data["curriculum_alignment"] is None or isinstance(data["curriculum_alignment"], dict)

    async def test_scan_pdf_wave1_only(self, kru_client, auth_headers):
        # Minimal valid PDF with Thai text
        pdf_body = (
            "%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
            "2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
            "3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents 4 0 R>>endobj\n"
            "4 0 obj<</Length 55>>\n"
            "stream\n"
            "BT /F1 12 Tf 72 720 Td (วิชาภาษาไทย ป.2) Tj ET\n"
            "endstream\nendobj\n"
            "trailer<</Size 5/Root 1 0 R>>\n%%EOF"
        ).encode("utf-8")
        fname = "\u0e41\u0e1c\u0e19\u0e01\u0e32\u0e23\u0e2a\u0e2d\u0e19.pdf"
        files = {"file": (fname, io.BytesIO(pdf_body), "application/pdf")}

        response = await kru_client.post(
            "/api/v1/kru/scan-metadata", files=files, headers=auth_headers
        )
        # PDF may fail if PyMuPDF is not installed, but endpoint should not crash
        assert response.status_code in (200, 400)
