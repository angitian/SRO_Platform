"""
Playwright PDF Exporter for KRU Diagnostic Reports

Renders Thai-language diagnostic reports as A4 PDF files
from Jinja2 HTML templates (no running frontend required).

Usage:
    exporter = PlaywrightPDFExporter()
    pdf_path = await exporter.export_individual_pdf(composite_token, student_data)
    pdf_path = await exporter.export_class_summary_pdf(classroom_token, class_data)

Prerequisite (run once after install):
    python -m playwright install chromium
"""

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from jinja2 import Environment, FileSystemLoader

logger = logging.getLogger(__name__)


class PlaywrightPDFExporter:
    """Headless-Chromium PDF export for Thai diagnostic reports."""

    DEFAULT_REPORTS_DIR: Path = Path(__file__).parent.parent.parent / "reports"
    TEMPLATES_DIR: Path = Path(__file__).parent / "templates"

    def __init__(self):
        self._jinja_env = Environment(
            loader=FileSystemLoader(str(self.TEMPLATES_DIR)),
            autoescape=False
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def export_individual_pdf(
        self,
        composite_token: str,
        student_data: Dict[str, Any],
        output_dir: Optional[Path] = None,
    ) -> Path:
        """Render individual student diagnostic report → A4 PDF.

        Args:
            composite_token: V2 composite token (STD-V2-…-G*-C*-Y*-SUBJ)
            student_data: dict with keys expected by the template
            output_dir: where to write the PDF (default backend/reports/)
        """
        template = self._jinja_env.get_template("individual.html")
        html = template.render(composite_token=composite_token, student_data=student_data)
        return await self._render_to_pdf(
            html, f"individual_{composite_token.replace('-', '_')}.pdf", output_dir
        )

    async def export_class_summary_pdf(
        self,
        classroom_token: str,
        class_data: List[Dict[str, Any]],
        output_dir: Optional[Path] = None,
    ) -> Path:
        """Render class-level summary report → A4 PDF.

        Args:
            classroom_token: classroom identifier (e.g. "ม.1/1")
            class_data: list of student dicts for the template
            output_dir: where to write the PDF (default backend/reports/)
        """
        template = self._jinja_env.get_template("class_summary.html")
        template_context = self._prepare_class_summary_context(classroom_token, class_data)
        html = template.render(**template_context)
        safe_token = classroom_token.replace("/", "_").replace(" ", "_")
        return await self._render_to_pdf(
            html, f"class_{safe_token}.pdf", output_dir
        )

    # ------------------------------------------------------------------
    # Core: render HTML string → PDF via Playwright
    # ------------------------------------------------------------------

    async def _render_to_pdf(
        self,
        html: str,
        filename: str,
        output_dir: Optional[Path],
    ) -> Path:
        """Launch headless Chromium, print HTML to A4 PDF."""
        try:
            from playwright.async_api import async_playwright
        except ImportError as exc:
            raise RuntimeError(
                "playwright is not installed. Run: pip install playwright>=1.40.0 "
                "&& python -m playwright install chromium"
            ) from exc

        output_dir = Path(output_dir or self.DEFAULT_REPORTS_DIR)
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / filename

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            await page.set_content(html, wait_until="networkidle")
            await page.pdf(
                path=str(output_path),
                format="A4",
                print_background=True,
                margin={"top": "15mm", "bottom": "15mm", "left": "15mm", "right": "15mm"},
            )
            await browser.close()

        logger.info("PDF written: %s", output_path)
        return output_path

    # ------------------------------------------------------------------
    # Template Context Preparation
    # ------------------------------------------------------------------

    def _prepare_class_summary_context(
        self, classroom_token: str, class_data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Prepare context variables for class summary template."""
        total = len(class_data)
        if total == 0:
            avg_pct = 0
        else:
            avg_pct = round(
                sum(s.get("percentage", 0) for s in class_data) / total, 1
            )

        # Count performance tiers
        excellent = sum(1 for s in class_data if s.get("percentage", 0) >= 80)
        good = sum(1 for s in class_data if 60 <= s.get("percentage", 0) < 80)
        needs_improvement = sum(1 for s in class_data if s.get("percentage", 0) < 60)

        # At-risk list
        at_risk = [s for s in class_data if s.get("percentage", 0) < 50]

        return {
            "classroom_token": classroom_token,
            "class_data": class_data,
            "avg_pct": avg_pct,
            "excellent": excellent,
            "good": good,
            "needs_improvement": needs_improvement,
            "at_risk": at_risk,
        }
