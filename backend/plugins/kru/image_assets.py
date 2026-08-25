# -*- coding: utf-8 -*-
"""Image asset extraction & optimization for KRU DOCX ingestion.

This module replaces mammoth's default ``data_uri`` image handler with a
custom handler that:

1. Reads each embedded image via Pillow.
2. Resizes it down to ``MAX_IMAGE_DIM`` (preserving aspect ratio, LANCZOS).
3. Re-encodes as WebP q80 (or JPEG q80 for opaque originals).
4. Writes the optimized file to ``uploads/images/<uuid>.<ext>``.
5. Returns an ``<img src="uploads/images/...">`` element so downstream
   parsers store a *path* in ``structured_json`` / ``sections`` instead of
   a multi-megabyte base64 blob — keeping the JSON column in the DB small.

Also provides:

- :func:`probe_docx_media` — opens a .docx with ``zipfile`` and reports the
  total size + count of ``word/media/*`` entries, used to flag oversized
  uploads without modifying the source file.
- :func:`save_document_assets` — walks a parsed payload (exam
  ``structured_json`` or lesson-plan ``sections``), collects every image
  ``src`` that points into ``uploads/images/``, computes SHA-256, and
  persists ``DocumentAsset`` rows.

Design notes:
- Pillow 12.x is already installed (verified). ``python-magic`` is NOT
  installed; we use ``Image.format`` from Pillow to detect mime instead.
- Images Pillow cannot read (SVG / EMF / WMF / corrupt) fall back to the
  default ``mammoth.images.data_uri`` handler so the pipeline never breaks.
- The original DOCX is preserved untouched in ``uploads/`` — optimized
  copies live in ``uploads/images/``. If the original is ever needed it
  can be re-extracted from the DOCX.
"""
from __future__ import annotations

import base64
import hashlib
import io
import logging
import os
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


# ── Optimization policy ────────────────────────────────────────────────
MAX_IMAGE_DIM = 1600          # resize if width OR height exceeds this
WEBP_QUALITY = 80
JPEG_QUALITY = 80
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP", "GIF", "BMP", "TIPP", "TIFF"}

# Format → (extension, mime, encode kwargs)
_ENCODE_MAP = {
    "PNG":  ("webp", "image/webp", {"format": "WEBP", "quality": WEBP_QUALITY, "method": 6}),
    "JPEG": ("webp", "image/webp", {"format": "WEBP", "quality": WEBP_QUALITY, "method": 6}),
    "WEBP": ("webp", "image/webp", {"format": "WEBP", "quality": WEBP_QUALITY, "method": 6}),
    "GIF":  ("webp", "image/webp", {"format": "WEBP", "quality": WEBP_QUALITY, "method": 6}),
    "BMP":  ("webp", "image/webp", {"format": "WEBP", "quality": WEBP_QUALITY, "method": 6}),
    "TIFF": ("webp", "image/webp", {"format": "WEBP", "quality": WEBP_QUALITY, "method": 6}),
}

# Fallback when Pillow cannot read the format (SVG/EMF/WMF). We keep the
# raw bytes as-is with their original extension so the file is at least
# preserved on disk; downstream parsers will see a path instead of base64.
_FALLBACK_EXT = {".svg": "image/svg+xml", ".emf": "image/emf", ".wmf": "image/wmf"}


def _ensure_asset_dir(asset_dir: str) -> None:
    os.makedirs(asset_dir, exist_ok=True)


def _optimize_image_bytes(
    raw: bytes,
    original_name: str = "",
    return_meta: bool = False,
):
    """Optimize raw image bytes with Pillow.

    Returns ``(optimized_bytes, extension, mime, width, height)`` by default.
    When ``return_meta=True``, returns a 6-tuple with an extra ``meta`` dict
    containing ``original_format``, ``animated``, ``n_frames``,
    ``original_size`` (bytes), and ``compression_ratio``.

    Falls back to writing the raw bytes unchanged if Pillow cannot read it.
    Animated GIFs are flattened to a single static frame (``seek(0)``) before
    re-encoding to WebP — the resulting file is not animated, and
    ``meta["animated"]`` reflects the source.
    """
    try:
        from PIL import Image
    except ImportError:  # pragma: no cover - Pillow is a verified dep
        logger.warning("Pillow not installed; storing image %r unchanged", original_name)
        ext = Path(original_name).suffix.lower() or ".bin"
        mime = _FALLBACK_EXT.get(ext, "application/octet-stream")
        meta = {"original_format": None, "animated": False, "n_frames": 1,
                "original_size": len(raw), "compression_ratio": 1.0}
        return (raw, ext.lstrip("."), mime, None, None, meta) if return_meta else (raw, ext.lstrip("."), mime, None, None)

    try:
        img = Image.open(io.BytesIO(raw))
        img.load()  # force decode so format/dims are populated
    except Exception as e:
        logger.warning("Pillow could not read %r (%s); storing unchanged", original_name, e)
        ext = Path(original_name).suffix.lower() or ".bin"
        mime = _FALLBACK_EXT.get(ext, "application/octet-stream")
        meta = {"original_format": None, "animated": False, "n_frames": 1,
                "original_size": len(raw), "compression_ratio": 1.0}
        return (raw, ext.lstrip("."), mime, None, None, meta) if return_meta else (raw, ext.lstrip("."), mime, None, None)

    fmt = (img.format or "").upper()
    original_w, original_h = img.size

    # Animated GIF/APNG: flatten to first frame (static). WebP animated export
    # is out of scope for the dataset pipeline — we want a single deterministic
    # thumbnail per image. Record the original animation state in metadata.
    is_animated = bool(getattr(img, "is_animated", False))
    n_frames = int(getattr(img, "n_frames", 1) or 1)
    if is_animated:
        try:
            img.seek(0)
            img.load()
        except Exception:
            pass  # best-effort; continue with whatever frame is active

    # Resize if exceeds MAX_IMAGE_DIM (preserve aspect ratio)
    if original_w > MAX_IMAGE_DIM or original_h > MAX_IMAGE_DIM:
        img.thumbnail((MAX_IMAGE_DIM, MAX_IMAGE_DIM), Image.Resampling.LANCZOS)

    # Convert mode for WebP (RGBA supported; P → RGBA; L → L)
    if img.mode == "P":
        img = img.convert("RGBA")
    elif img.mode == "CMYK":
        img = img.convert("RGB")

    encode = _ENCODE_MAP.get(fmt)
    if encode is None:
        # Unknown format — try WebP anyway, fall back to PNG
        encode = ("webp", "image/webp", {"format": "WEBP", "quality": WEBP_QUALITY, "method": 6})

    ext, mime, kwargs = encode
    buf = io.BytesIO()
    try:
        img.save(buf, **kwargs)
    except Exception as e:
        logger.warning("WebP encode failed for %r (%s); falling back to PNG", original_name, e)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        ext, mime = "png", "image/png"

    optimized = buf.getvalue()
    compression_ratio = round(len(raw) / len(optimized), 3) if len(optimized) > 0 else 0.0
    meta = {
        "original_format": fmt or None,
        "animated": is_animated,
        "n_frames": n_frames,
        "original_size": len(raw),
        "compression_ratio": compression_ratio,
    }
    if return_meta:
        return optimized, ext, mime, img.size[0], img.size[1], meta
    return optimized, ext, mime, img.size[0], img.size[1]


def build_optimized_image_handler(asset_dir: str, document_id: Optional[str] = None) -> Any:
    """Build a mammoth ``convert_image`` handler that writes optimized files.

    The handler returns ``[html.element("img", {"src": path, "alt": ...})]``
    so mammoth embeds a *path* in the HTML instead of a base64 data URI.

    Parameters
    ----------
    asset_dir : str
        Absolute or relative path to ``uploads/images``. Created if missing.
    document_id : str, optional
        Used as a filename prefix so assets are traceable to their document.
    """
    _ensure_asset_dir(asset_dir)

    # Import mammoth lazily so the module loads even if mammoth is absent
    try:
        import mammoth  # type: ignore
        from mammoth import html as mammoth_html  # type: ignore
        _data_uri_fallback = mammoth.images.data_uri
    except ImportError:  # pragma: no cover
        raise RuntimeError("mammoth not installed. pip install mammoth")

    prefix = (document_id or "doc")[:8]

    def convert_image(image) -> List[Any]:
        try:
            with image.open() as fh:
                raw = fh.read()
        except Exception as e:
            logger.warning("image handler: cannot read image stream (%s); using data_uri fallback", e)
            return _data_uri_fallback(image)

        original_name = getattr(image, "alt_text", "") or ""
        optimized, ext, mime, w, h, meta = _optimize_image_bytes(raw, original_name, return_meta=True)
        file_hash = hashlib.sha256(optimized).hexdigest()
        filename = f"{prefix}-{file_hash[:12]}.{ext}"
        file_path = os.path.join(asset_dir, filename)

        try:
            with open(file_path, "wb") as out:
                out.write(optimized)
        except Exception as e:
            logger.warning("image handler: cannot write %s (%s); using data_uri fallback", file_path, e)
            return _data_uri_fallback(image)

        # Use forward-slash relative path for HTML src (works on Windows + URLs)
        rel_path = f"uploads/images/{filename}"
        attributes: Dict[str, str] = {"src": rel_path}
        alt = getattr(image, "alt_text", None)
        if alt:
            attributes["alt"] = alt

        # Stash metadata on the element so downstream parsers can recover it
        # (mammoth html.element supports arbitrary attribute keys)
        attributes["data-asset-path"] = rel_path
        attributes["data-asset-hash"] = file_hash
        attributes["data-asset-mime"] = mime
        if w:
            attributes["data-asset-width"] = str(w)
        if h:
            attributes["data-asset-height"] = str(h)
        # P9: provenance for animated originals + compression accounting
        attributes["data-asset-animated"] = "true" if meta.get("animated") else "false"
        attributes["data-asset-original-format"] = str(meta.get("original_format") or "")
        attributes["data-asset-original-size"] = str(meta.get("original_size") or len(raw))
        attributes["data-asset-compression-ratio"] = str(meta.get("compression_ratio") or 1.0)

        return [mammoth_html.element("img", attributes)]

    return convert_image


# ── DOCX media probe (no extraction, just size accounting) ─────────────

def probe_docx_media(file_path: str) -> Dict[str, Any]:
    """Open a .docx (zip) and report total size + count of ``word/media/*``.

    Does NOT modify the source file. Used to flag oversized uploads.
    """
    import zipfile

    info: Dict[str, Any] = {
        "embedded_image_count": 0,
        "embedded_media_size_bytes": 0,
        "embedded_media_size_mb": 0.0,
        "media_entries": [],
        "oversized_warning": False,
    }
    try:
        with zipfile.ZipFile(file_path, "r") as zf:
            for name in zf.namelist():
                if name.startswith("word/media/"):
                    try:
                        zinfo = zf.getinfo(name)
                    except KeyError:
                        continue
                    info["embedded_image_count"] += 1
                    info["embedded_media_size_bytes"] += zinfo.file_size
                    info["media_entries"].append({
                        "name": name,
                        "size_bytes": zinfo.file_size,
                    })
    except (zipfile.BadZipFile, FileNotFoundError) as e:
        logger.warning("probe_docx_media: cannot read %s (%s)", file_path, e)
        return info

    info["embedded_media_size_mb"] = round(info["embedded_media_size_bytes"] / (1024 * 1024), 2)
    if info["embedded_media_size_bytes"] > 10 * 1024 * 1024:
        info["oversized_warning"] = True
    return info


# ── Asset persistence (walk payload, create DocumentAsset rows) ────────

def _iter_image_srcs(node: Any) -> List[Dict[str, Any]]:
    """Recursively yield ``{"src": ..., "alt": ..., "attrs": ...}`` dicts from a parsed payload.

    Handles both exam ``structured_json`` (questions with ``images`` /
    ``image_base64`` / Markdown ``![alt](src)``) and lesson-plan ``sections``
    (``content_markdown`` with ``![alt](src)``). When the parser preserves
    ``data-asset-*`` attributes on an img dict, they are captured in
    ``attrs`` so ``save_document_assets`` can populate provenance metadata.
    """
    import re

    srcs: List[Dict[str, Any]] = []
    md_img_re = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")

    def _visit(obj: Any) -> None:
        if isinstance(obj, dict):
            # Markdown content first (captures alt text)
            for key in ("content_markdown", "question", "question_text", "text", "description"):
                v = obj.get(key)
                if isinstance(v, str):
                    for m in md_img_re.finditer(v):
                        srcs.append({"src": m.group(2), "alt": m.group(1), "attrs": {}})
            # Direct image fields
            for key in ("image_base64", "src", "image_src"):
                v = obj.get(key)
                if isinstance(v, str) and v.startswith("uploads/images/"):
                    srcs.append({"src": v, "alt": obj.get("alt_text", ""), "attrs": obj})
            # images: [str|dict]
            imgs = obj.get("images")
            if isinstance(imgs, list):
                for im in imgs:
                    if isinstance(im, str) and im.startswith("uploads/images/"):
                        srcs.append({"src": im, "alt": "", "attrs": {}})
                    elif isinstance(im, dict):
                        s = im.get("src") or im.get("image_base64")
                        if isinstance(s, str) and s.startswith("uploads/images/"):
                            srcs.append({"src": s, "alt": im.get("alt_text", ""), "attrs": im})
            # Recurse
            for v in obj.values():
                _visit(v)
        elif isinstance(obj, list):
            for item in obj:
                _visit(item)

    _visit(node)
    # Dedup by src, preferring non-empty alt
    seen: Dict[str, str] = {}
    out = []
    for s in srcs:
        if s["src"] not in seen:
            seen[s["src"]] = s["alt"]
            out.append(s)
        elif not seen[s["src"]] and s["alt"]:
            # Replace empty alt with non-empty
            for o in out:
                if o["src"] == s["src"]:
                    o["alt"] = s["alt"]
                    break
            seen[s["src"]] = s["alt"]
    return out


def save_document_assets(
    db_session: Any,
    document_id: str,
    payload: Dict[str, Any],
    source_type: str,
    uploads_root: str = "uploads",
) -> List[Dict[str, Any]]:
    """Walk a parsed payload, persist ``DocumentAsset`` rows for each image.

    Returns a list of asset dicts (id, file_path, file_hash, ...) for the
    caller to attach to the response if desired. Safe to call inside a
    try/except — failures are logged and do not break extraction.
    """
    # Lazy imports so the module is importable without the app context
    from plugins.kru.models import DocumentAsset

    structured = payload.get("structured_json")
    sections = payload.get("sections")
    node = structured if structured is not None else sections
    if node is None:
        return []

    srcs = _iter_image_srcs(node)
    if not srcs:
        return []

    assets: List[Dict[str, Any]] = []
    for idx, s in enumerate(srcs):
        rel = s["src"]
        # Resolve absolute path
        abs_path = os.path.join(uploads_root, os.path.relpath(rel, "uploads/"))
        if not os.path.exists(abs_path):
            logger.warning("save_document_assets: missing file %s", abs_path)
            continue
        try:
            with open(abs_path, "rb") as fh:
                file_hash = hashlib.sha256(fh.read()).hexdigest()
            file_size = os.path.getsize(abs_path)
        except OSError as e:
            logger.warning("save_document_assets: cannot stat %s (%s)", abs_path, e)
            continue

        # Detect mime from extension (Pillow already normalized to webp)
        ext = Path(abs_path).suffix.lower().lstrip(".")
        mime = "image/webp" if ext == "webp" else f"image/{ext}"

        # P9: recover provenance metadata stashed on the img element by the
        # custom mammoth handler (data-asset-* attrs). These survive into the
        # structured payload when the parser keeps the img tag attributes.
        attrs = s.get("attrs") or {}
        original_size = _safe_int(attrs.get("data-asset-original-size"))
        animated = attrs.get("data-asset-animated") == "true"
        original_format = attrs.get("data-asset-original-format") or None
        compression_ratio = _safe_float(attrs.get("data-asset-compression-ratio"))
        if compression_ratio is None and original_size and file_size:
            compression_ratio = round(original_size / file_size, 3) if file_size > 0 else 0.0

        extra_metadata = {
            "original_format": original_format,
            "animated": animated,
            "compression_ratio": compression_ratio,
        } if (original_format or animated or compression_ratio is not None) else None

        asset = DocumentAsset(
            document_id=uuid.UUID(document_id) if isinstance(document_id, str) else document_id,
            source_type=source_type,
            asset_type="image",
            file_path=rel,
            mime_type=mime,
            file_hash=file_hash,
            file_size=file_size,
            original_size=original_size,
            position=idx,
            context_ref=s.get("alt") or f"image_{idx}",
            extra_metadata=extra_metadata,
        )
        db_session.add(asset)
        assets.append({
            "file_path": rel,
            "file_hash": file_hash,
            "file_size": file_size,
            "original_size": original_size,
            "mime": mime,
            "alt": s.get("alt", ""),
            "animated": animated,
            "compression_ratio": compression_ratio,
        })

    return assets


def _safe_int(v: Any) -> Optional[int]:
    try:
        return int(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def _safe_float(v: Any) -> Optional[float]:
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None
