# -*- coding: utf-8 -*-
"""Unit tests for image asset extraction & optimization (plugins.kru.image_assets)."""
import io
import os
import hashlib
import zipfile
from pathlib import Path

import pytest
from PIL import Image

from plugins.kru.image_assets import (
    _optimize_image_bytes,
    build_optimized_image_handler,
    probe_docx_media,
    _iter_image_srcs,
)


def _make_png_bytes(w: int, h: int, color=(255, 0, 0)) -> bytes:
    img = Image.new("RGB", (w, h), color)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _make_jpeg_bytes(w: int, h: int) -> bytes:
    img = Image.new("RGB", (w, h), (0, 128, 255))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=95)
    return buf.getvalue()


# ── _optimize_image_bytes ──────────────────────────────────────────────

def test_optimize_resizes_large_image():
    raw = _make_png_bytes(4000, 3000)
    optimized, ext, mime, w, h = _optimize_image_bytes(raw, "big.png")
    assert ext == "webp"
    assert mime == "image/webp"
    assert w <= 1600 and h <= 1600
    # Aspect ratio preserved (4:3)
    assert abs((w / h) - (4000 / 3000)) < 0.05
    # Optimized should be much smaller than raw PNG
    assert len(optimized) < len(raw)


def test_optimize_keeps_small_image_dimensions():
    raw = _make_png_bytes(200, 150)
    _optimized, _ext, _mime, w, h = _optimize_image_bytes(raw, "small.png")
    assert w == 200 and h == 150


def test_optimize_jpeg_to_webp():
    raw = _make_jpeg_bytes(800, 600)
    optimized, ext, mime, _w, _h = _optimize_image_bytes(raw, "photo.jpg")
    assert ext == "webp"
    assert mime == "image/webp"
    assert len(optimized) > 0


def test_optimize_fallback_on_unreadable_bytes():
    # SVG-like bytes that Pillow cannot open as an image
    raw = b"<svg xmlns='http://www.w3.org/2000/svg'></svg>"
    optimized, ext, mime, w, h = _optimize_image_bytes(raw, "icon.svg")
    # Fallback: stored unchanged
    assert optimized == raw
    assert ext == "svg"
    assert mime == "image/svg+xml"
    assert w is None and h is None


# ── P9: animated GIF → static + metadata ───────────────────────────────

def _make_animated_gif_bytes() -> bytes:
    """Build a 2-frame animated GIF."""
    frames = [
        Image.new("RGB", (10, 10), (255, 0, 0)),
        Image.new("RGB", (10, 10), (0, 0, 255)),
    ]
    buf = io.BytesIO()
    frames[0].save(buf, format="GIF", save_all=True, append_images=frames[1:], duration=100, loop=0)
    return buf.getvalue()


def test_optimize_animated_gif_flattens_to_static():
    raw = _make_animated_gif_bytes()
    optimized, ext, mime, w, h, meta = _optimize_image_bytes(raw, "anim.gif", return_meta=True)
    assert ext == "webp"
    assert meta["animated"] is True
    assert meta["n_frames"] == 2
    assert meta["original_format"] == "GIF"
    assert meta["original_size"] == len(raw)
    # Result is a single static frame (not animated)
    result = Image.open(io.BytesIO(optimized))
    assert getattr(result, "is_animated", False) is False
    assert getattr(result, "n_frames", 1) == 1


def test_optimize_returns_meta_only_when_requested():
    raw = _make_png_bytes(200, 150)
    # Default (return_meta=False) → 5-tuple
    result_default = _optimize_image_bytes(raw, "small.png")
    assert len(result_default) == 5
    # return_meta=True → 6-tuple
    result_meta = _optimize_image_bytes(raw, "small.png", return_meta=True)
    assert len(result_meta) == 6
    assert result_meta[5]["original_format"] == "PNG"
    assert result_meta[5]["animated"] is False
    assert result_meta[5]["compression_ratio"] >= 1.0  # PNG → WebP usually similar/smaller


def test_optimize_meta_compression_ratio_for_large_image():
    raw = _make_png_bytes(4000, 3000)
    _opt, _ext, _mime, _w, _h, meta = _optimize_image_bytes(raw, "big.png", return_meta=True)
    # Large PNG resized + WebP should compress significantly
    assert meta["compression_ratio"] > 1.0
    assert meta["original_size"] == len(raw)


# ── build_optimized_image_handler ──────────────────────────────────────

class _FakeMammothImage:
    """Minimal stand-in for mammoth's image object."""
    def __init__(self, raw: bytes, alt_text: str = ""):
        self._raw = raw
        self.alt_text = alt_text
    def open(self):
        return io.BytesIO(self._raw)


def test_image_handler_writes_file_and_returns_src(tmp_path):
    asset_dir = str(tmp_path / "images")
    raw = _make_png_bytes(3000, 2000)
    handler = build_optimized_image_handler(asset_dir=asset_dir, document_id="doc123")
    fake_img = _FakeMammothImage(raw, alt_text="diagram")
    elements = handler(fake_img)
    assert len(elements) == 1
    el = elements[0]
    # mammoth html.element stores attributes in .attributes or similar
    attrs = getattr(el, "attributes", None) or {}
    src = attrs.get("src", "")
    assert src.startswith("uploads/images/")
    # File exists on disk
    filename = src.split("/")[-1]
    assert (Path(asset_dir) / filename).exists()
    # File is valid WebP
    with Image.open(Path(asset_dir) / filename) as img:
        assert img.format == "WEBP"


def test_image_handler_falls_back_on_unreadable(tmp_path):
    asset_dir = str(tmp_path / "images")
    handler = build_optimized_image_handler(asset_dir=asset_dir)
    # Pass bytes that Pillow cannot read
    fake_img = _FakeMammothImage(b"not-an-image", alt_text="")
    # Should not raise — falls back to data_uri
    elements = handler(fake_img)
    assert len(elements) == 1


# ── probe_docx_media ───────────────────────────────────────────────────

def test_probe_docx_media_counts_images(tmp_path):
    # Build a minimal .docx-like zip with word/media/ entries
    docx_path = tmp_path / "fake.docx"
    with zipfile.ZipFile(docx_path, "w") as zf:
        zf.writestr("[Content_Types].xml", "<?xml version='1.0'?><Types xmlns='http://schemas.openxmlformats.org/package/2006/content-types'></Types>")
        zf.writestr("_rels/.rels", "")
        zf.writestr("word/document.xml", "<document/>")
        zf.writestr("word/media/image1.png", _make_png_bytes(100, 100))
        zf.writestr("word/media/image2.png", _make_png_bytes(200, 200))
    info = probe_docx_media(str(docx_path))
    assert info["embedded_image_count"] == 2
    assert info["embedded_media_size_bytes"] > 0
    assert info["oversized_warning"] is False


def test_probe_docx_media_flags_oversized(tmp_path):
    docx_path = tmp_path / "big.docx"
    big_blob = b"\x00" * (11 * 1024 * 1024)  # 11MB
    with zipfile.ZipFile(docx_path, "w") as zf:
        zf.writestr("word/media/huge.png", big_blob)
    info = probe_docx_media(str(docx_path))
    assert info["embedded_image_count"] == 1
    assert info["oversized_warning"] is True


def test_probe_docx_media_handles_bad_zip(tmp_path):
    bad_path = tmp_path / "not.docx"
    bad_path.write_bytes(b"not a zip file")
    info = probe_docx_media(str(bad_path))
    assert info["embedded_image_count"] == 0
    assert info["embedded_media_size_bytes"] == 0


# ── _iter_image_srcs ───────────────────────────────────────────────────

def test_iter_image_srcs_from_exam_structured_json():
    payload = {
        "structured_json": {
            "questions": [
                {"question": "![alt](uploads/images/a.webp)", "images": ["uploads/images/a.webp"]},
                {"images": ["uploads/images/b.webp"]},
            ]
        }
    }
    srcs = _iter_image_srcs(payload)
    assert len(srcs) == 2
    assert srcs[0]["src"] == "uploads/images/a.webp"
    assert srcs[0]["alt"] == "alt"
    assert srcs[1]["src"] == "uploads/images/b.webp"


def test_iter_image_srcs_from_lesson_plan_sections():
    payload = {
        "sections": [
            {"content_markdown": "## Objectives\n\n![diagram](uploads/images/c.webp)"},
            {"content_markdown": "No images here"},
        ]
    }
    srcs = _iter_image_srcs(payload)
    assert len(srcs) == 1
    assert srcs[0]["src"] == "uploads/images/c.webp"
    assert srcs[0]["alt"] == "diagram"


def test_iter_image_srcs_dedup():
    payload = {
        "structured_json": {
            "questions": [
                {"images": ["uploads/images/x.webp"]},
                {"images": ["uploads/images/x.webp"]},
            ]
        }
    }
    srcs = _iter_image_srcs(payload)
    assert len(srcs) == 1  # deduped


def test_iter_image_srcs_ignores_base64():
    payload = {
        "structured_json": {
            "questions": [{"image_base64": "data:image/png;base64,iVBORw0KGgo="}]
        }
    }
    srcs = _iter_image_srcs(payload)
    assert len(srcs) == 0  # base64 URIs are ignored
