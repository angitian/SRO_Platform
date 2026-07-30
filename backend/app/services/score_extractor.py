# -*- coding: utf-8 -*-
"""Score Extractor: Excel/CSV parsing, heuristic column mapping, and fuzzy student name matching."""

import io
import re
import logging
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
try:
    from thefuzz import fuzz
except ImportError:
    try:
        from fuzzywuzzy import fuzz
    except ImportError:
        import difflib
        class _FuzzFallback:
            @staticmethod
            def ratio(s1: str, s2: str) -> int:
                return int(difflib.SequenceMatcher(None, s1, s2).ratio() * 100)
            @staticmethod
            def token_sort_ratio(s1: str, s2: str) -> int:
                w1 = " ".join(sorted(s1.split()))
                w2 = " ".join(sorted(s2.split()))
                return int(difflib.SequenceMatcher(None, w1, w2).ratio() * 100)
        fuzz = _FuzzFallback()

logger = logging.getLogger(__name__)

# ── Thai name prefix patterns to strip during cleaning ──
_THAI_PREFIXES = [
    "ด.ช.", "ด.ญ.", "นาย", "นางสาว", "นาง", "เด็กชาย", "เด็กหญิง",
    "Mr.", "Mrs.", "Ms.", "Miss", "Master",
]
_PREFIX_RE = re.compile("|".join(re.escape(p) for p in _THAI_PREFIXES), re.IGNORECASE)


def clean_name(name: str) -> str:
    """Remove Thai/English honorific prefixes and normalize whitespace."""
    if not name:
        return ""
    cleaned = _PREFIX_RE.sub("", str(name).strip())
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


# ── Heuristic column detection keywords ──
_NO_KEYWORDS = ["เลขที่", "เลขที่นักเรียน", "no", "number", "id", "ลำดับ", "เลข", "รหัส"]
_NAME_KEYWORDS = ["ชื่อ-สกุล", "ชื่อนักเรียน", "ชื่อ", "name", "student name", "full name", "ชื่อและนามสกุล"]
# Columns that should NOT be treated as scores
_NON_SCORE_KEYWORDS = set(_NO_KEYWORDS + _NAME_KEYWORDS + [
    "เพศ", "gender", "ห้อง", "class", "classroom", "room",
    "วันที่", "date", "หมายเหตุ", "remark", "note", "comment",
    "เกรด", "grade", "ระดับ", "level", "status", "สถานะ",
])


def _match_column(headers: List[str], keywords: List[str]) -> Optional[str]:
    """Find the first header that contains any of the keywords (case-insensitive)."""
    for h in headers:
        hl = h.lower().strip()
        for kw in keywords:
            if kw.lower() in hl:
                return h
    return None


def detect_columns(df: pd.DataFrame) -> Dict[str, Any]:
    """Heuristically detect student_no, student_name, and score columns from a DataFrame."""
    headers = [str(h) for h in df.columns]

    student_no_col = _match_column(headers, _NO_KEYWORDS)
    student_name_col = _match_column(headers, _NAME_KEYWORDS)

    # Score columns: numeric columns that aren't name/no/other metadata
    score_cols: List[str] = []
    for h in headers:
        hl = h.lower().strip()
        # Skip detected name/no columns
        if h == student_no_col or h == student_name_col:
            continue
        # Skip known non-score metadata
        if any(kw in hl for kw in _NON_SCORE_KEYWORDS):
            continue
        # Check if column has mostly numeric values
        col_data = df[h]
        numeric_ratio = pd.to_numeric(col_data, errors="coerce").notna().sum() / max(len(col_data), 1)
        if numeric_ratio > 0.5:
            score_cols.append(h)

    # If no name column found, try first non-numeric column
    if not student_name_col:
        for h in headers:
            if h == student_no_col:
                continue
            col_data = df[h]
            numeric_ratio = pd.to_numeric(col_data, errors="coerce").notna().sum() / max(len(col_data), 1)
            if numeric_ratio < 0.3:
                student_name_col = h
                break

    return {
        "student_no": student_no_col,
        "student_name": student_name_col,
        "scores": score_cols,
        "all_columns": headers,
    }


def sanitize_name_for_matching(name: str) -> str:
    """Aggressive name normalization for fuzzy matching.

    Strips honorific prefixes, removes ALL whitespace, and lowercases.
    Use this when comparing names — use clean_name() for display.
    """
    cleaned = clean_name(name)
    return re.sub(r"\s+", "", cleaned).lower()


def _flatten_merged_headers(df: pd.DataFrame) -> pd.DataFrame:
    """Flatten multi-row or merged-cell headers into a single row of column names.

    Handles Excel files where headers span multiple rows (merged cells) by:
    1. Detecting 'Unnamed:' columns (from merged cells read by pandas)
    2. Using .ffill(axis=0) to forward-fill parent headers vertically into child columns
    3. Combining parent + child into a single flat header string
    """
    headers = [str(h) for h in df.columns]
    has_unnamed = any(h.startswith("Unnamed:") or h == "nan" or h.strip() == "" for h in headers)

    if not has_unnamed:
        return df

    try:
        # Build a 2-row header frame and ffill vertically to propagate parent headers
        header_df = pd.DataFrame([headers])
        # Replace unnamed/empty placeholders with NaN so ffill skips them
        header_df = header_df.replace(
            to_replace=r"^(Unnamed:|nan|$)",
            value=pd.NA,
            regex=True
        )
        # Forward-fill vertically (axis=0) to propagate parent headers down
        header_df = header_df.ffill(axis=0)

        # After ffill, read the single flattened row
        flat_headers = [str(h) if pd.notna(h) else f"col_{i}" for i, h in enumerate(header_df.iloc[0])]

        # Deduplicate headers that became identical after ffill
        seen: Dict[str, int] = {}
        final_headers: List[str] = []
        for h in flat_headers:
            h_str = str(h).strip()
            if h_str in seen:
                seen[h_str] += 1
                final_headers.append(f"{h_str}_{seen[h_str]}")
            else:
                seen[h_str] = 0
                final_headers.append(h_str)

        df.columns = final_headers
    except Exception as e:
        logger.warning("Failed to flatten merged headers: %s", e)

    return df


def parse_score_file(file_bytes: bytes, filename: str) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Parse an Excel/CSV file into a DataFrame and detect columns.

    Handles merged-cell headers by flattening multi-row headers.
    Returns (DataFrame, column_mapping).
    """
    lower_name = (filename or "").lower()

    if lower_name.endswith(".csv"):
        for enc in ["utf-8", "utf-8-sig", "cp874", "tis-620", "iso-8859-11"]:
            try:
                df = pd.read_csv(io.BytesIO(file_bytes), encoding=enc)
                break
            except (UnicodeDecodeError, Exception):
                continue
        else:
            df = pd.read_csv(io.BytesIO(file_bytes))
    elif lower_name.endswith((".xlsx", ".xls")):
        # Try multi-row header read first (header=[0,1])
        try:
            raw = pd.read_excel(io.BytesIO(file_bytes), engine="openpyxl" if lower_name.endswith(".xlsx") else None, header=[0, 1])
            # Flatten MultiIndex columns: join parent + child with space
            flat_cols = []
            for col in raw.columns:
                parent = str(col[0]).strip() if not str(col[0]).startswith("Unnamed") else ""
                child = str(col[1]).strip() if not str(col[1]).startswith("Unnamed") else ""
                if parent and child:
                    flat_cols.append(f"{parent} {child}")
                elif parent:
                    flat_cols.append(parent)
                elif child:
                    flat_cols.append(child)
                else:
                    flat_cols.append(str(col[0]))
            raw.columns = flat_cols
            df = raw
        except Exception:
            df = pd.read_excel(io.BytesIO(file_bytes), engine="openpyxl" if lower_name.endswith(".xlsx") else None)
            df = _flatten_merged_headers(df)
    else:
        try:
            df = pd.read_excel(io.BytesIO(file_bytes), engine="openpyxl")
            df = _flatten_merged_headers(df)
        except Exception:
            df = pd.read_csv(io.BytesIO(file_bytes))

    df = df.dropna(how="all").reset_index(drop=True)

    columns = detect_columns(df)
    return df, columns


def decrypt_student_name(encrypted_name: str, encryption_key_b64: str) -> str:
    """Decrypt a student name using AES-256-GCM.

    Handles both formats:
    - JSON string: { ct: base64, nonce: base64 } (deprecated)
    - JSON string: { ciphertext: base64, nonce: base64 } (new)
    """
    if not encrypted_name or not encryption_key_b64:
        return ""

    try:
        import json
        import base64
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM

        payload = json.loads(encrypted_name)
        ct_b64 = payload.get("ct") or payload.get("ciphertext")
        nonce_b64 = payload.get("nonce") or payload.get("iv")
        if not ct_b64 or not nonce_b64:
            return ""

        # Decode the base64 key
        key = base64.b64decode(encryption_key_b64)
        # Ensure key is 32 bytes for AES-256
        if len(key) != 32:
            # Derive 32-byte key using SHA-256
            import hashlib
            key = hashlib.sha256(key).digest()

        aesgcm = AESGCM(key)
        ciphertext = base64.b64decode(ct_b64)
        nonce = base64.b64decode(nonce_b64)
        plaintext = aesgcm.decrypt(nonce, ciphertext, None)
        return plaintext.decode("utf-8")
    except Exception as e:
        logger.warning("Failed to decrypt student name: %s", e)
        return ""


def match_students(
    df: pd.DataFrame,
    columns: Dict[str, Any],
    classroom_students: List[Dict[str, Any]],
    encryption_key_b64: str,
) -> Dict[str, Any]:
    """Match Excel rows against classroom students using fuzzy name matching.

    Args:
        df: Parsed DataFrame from the score file.
        columns: Column mapping from detect_columns().
        classroom_students: List of student dicts with keys: id, anonymized_id, encrypted_name, classroom, grade_level.
        encryption_key_b64: Base64-encoded AES key for decrypting names.

    Returns:
        Dict with matches, unmatched, match_rate, and warning.
    """
    name_col = columns.get("student_name")
    no_col = columns.get("student_no")
    score_cols = columns.get("scores", [])

    # Decrypt and clean classroom student names
    db_students: List[Dict[str, Any]] = []
    for s in classroom_students:
        raw_name = decrypt_student_name(s.get("encrypted_name", ""), encryption_key_b64)
        clean = clean_name(raw_name)
        sanitized = sanitize_name_for_matching(raw_name)
        db_students.append({
            "id": s.get("id"),
            "anonymized_id": s.get("anonymized_id", ""),
            "raw_name": raw_name,
            "clean_name": clean,
            "sanitized_name": sanitized,
            "classroom": s.get("classroom", ""),
            "grade_level": s.get("grade_level", 0),
        })

    matches: List[Dict[str, Any]] = []
    unmatched: List[Dict[str, Any]] = []
    used_db_ids: set = set()

    for idx, row in df.iterrows():
        excel_name = ""
        if name_col:
            excel_name = str(row.get(name_col, "")).strip()
        excel_no = ""
        if no_col:
            excel_no = str(row.get(no_col, "")).strip()

        excel_clean = clean_name(excel_name)
        excel_sanitized = sanitize_name_for_matching(excel_name)
        scores = []
        for sc in score_cols:
            val = row.get(sc)
            try:
                scores.append(float(val) if pd.notna(val) else 0.0)
            except (ValueError, TypeError):
                scores.append(0.0)

        # Find best match
        best_match = None
        best_score = 0

        for db_s in db_students:
            if db_s["id"] in used_db_ids:
                continue

            # Use sanitized names (no whitespace, lowercase) for more aggressive matching
            name_sim = fuzz.token_sort_ratio(excel_sanitized, db_s["sanitized_name"]) if excel_sanitized and db_s["sanitized_name"] else 0

            # Cross-reference with student_no if both available
            no_bonus = 0
            if excel_no and db_s["anonymized_id"]:
                if excel_no == db_s["anonymized_id"]:
                    no_bonus = 30
                elif excel_no in db_s["anonymized_id"] or db_s["anonymized_id"] in excel_no:
                    no_bonus = 15

            combined = name_sim + no_bonus
            if combined > best_score:
                best_score = combined
                best_match = db_s

        # Threshold: at least 60 combined score to consider a match
        if best_match and best_score >= 60:
            used_db_ids.add(best_match["id"])
            confidence = min(int(best_score), 100)
            matches.append({
                "row": int(idx),
                "excel_name": excel_name,
                "excel_no": excel_no,
                "matched_student_id": best_match["id"],
                "matched_name": best_match["raw_name"] or best_match["clean_name"],
                "anonymized_id": best_match["anonymized_id"],
                "confidence": confidence,
                "scores": scores,
            })
        else:
            unmatched.append({
                "row": int(idx),
                "excel_name": excel_name,
                "excel_no": excel_no,
                "scores": scores,
            })

    total = len(matches) + len(unmatched)
    match_rate = round((len(matches) / total * 100), 1) if total > 0 else 0.0
    warning = None
    if total > 0 and match_rate < 80:
        warning = f"อัตราการจับคู่ต่ำ ({match_rate}%) กรุณาตรวจสอบการจับคู่ในตาราง"
    if total == 0:
        warning = "ไม่พบข้อมูลในไฟล์"

    return {
        "matches": matches,
        "unmatched": unmatched,
        "match_rate": match_rate,
        "warning": warning,
        "db_students": db_students,
    }


def extract_scores_with_overrides(
    df: pd.DataFrame,
    columns: Dict[str, Any],
    overrides: Dict[str, str],
    classroom_students: List[Dict[str, Any]],
    encryption_key_b64: str,
    item_column_mappings: Optional[Dict[str, str]] = None,
    assessment_items: Optional[List[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """Re-extract scores applying manual mapping overrides and item column mappings.

    Args:
        overrides: Dict mapping excel_row_index (as string) → student_id.
        item_column_mappings: Dict mapping assessment_item_id → excel_column_name.
            If provided, scores are read from the specified columns instead of by index.
        assessment_items: List of assessment item dicts with 'id' and 'max_points'.
            Used to calculate accurate max_score.

    Returns:
        List of performance records ready for DB insertion.
    """
    name_col = columns.get("student_name")
    no_col = columns.get("student_no")
    score_cols = columns.get("scores", [])

    # Build item mapping: ordered list of (assessment_item_id, excel_column, max_points)
    item_map: List[Tuple[str, str, float]] = []
    if item_column_mappings and assessment_items:
        max_points_by_id = {str(ai.get("id")): float(ai.get("max_points", 1.0)) for ai in assessment_items}
        for ai_id, col_name in item_column_mappings.items():
            mp = max_points_by_id.get(str(ai_id), 1.0)
            item_map.append((str(ai_id), col_name, mp))
    else:
        # Fallback: use score_cols by index, default max_points=1
        for i, sc in enumerate(score_cols):
            item_map.append(("", sc, 1.0))

    # Calculate total max_score from assessment items
    total_max_score = sum(mp for _, _, mp in item_map) if item_map else 100.0

    # Decrypt classroom students
    db_map: Dict[str, Dict[str, Any]] = {}
    for s in classroom_students:
        raw_name = decrypt_student_name(s.get("encrypted_name", ""), encryption_key_b64)
        db_map[s["id"]] = {
            "id": s["id"],
            "anonymized_id": s.get("anonymized_id", ""),
            "raw_name": raw_name,
            "clean_name": clean_name(raw_name),
            "classroom": s.get("classroom", ""),
            "grade_level": s.get("grade_level", 0),
        }

    # First, do automatic matching
    match_result = match_students(df, columns, classroom_students, encryption_key_b64)
    match_by_row: Dict[int, Dict[str, Any]] = {m["row"]: m for m in match_result["matches"]}

    records: List[Dict[str, Any]] = []
    for idx, row in df.iterrows():
        # Check for override
        override_student_id = overrides.get(str(idx))
        if override_student_id and override_student_id in db_map:
            student = db_map[override_student_id]
        elif idx in match_by_row:
            m = match_by_row[idx]
            student = db_map.get(m["matched_student_id"])
            if not student:
                continue
        else:
            continue

        # Read scores using item_column_mappings if available
        scores = []
        item_scores: List[Dict[str, Any]] = []
        for ai_id, col_name, mp in item_map:
            val = row.get(col_name)
            try:
                score_val = float(val) if pd.notna(val) else 0.0
            except (ValueError, TypeError):
                score_val = 0.0
            scores.append(score_val)
            item_scores.append({
                "assessment_item_id": ai_id,
                "score": score_val,
                "max_points": mp,
            })

        total_score = sum(scores)
        max_score = total_max_score if total_max_score > 0 else (float(len(scores)) if scores else 100.0)

        records.append({
            "student_id": student["id"],
            "student_name": student["raw_name"] or student["clean_name"],
            "anonymized_id": student["anonymized_id"],
            "classroom": student["classroom"],
            "grade_level": student["grade_level"],
            "scores": scores,
            "item_scores": item_scores,
            "total_score": total_score,
            "max_score": max_score,
            "row_index": int(idx),
        })

    return records
