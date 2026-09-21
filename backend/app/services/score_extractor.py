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


def clean_thai_name(name: str) -> str:
    """Strip Thai/English honorific prefixes and trim all whitespace."""
    if not name:
        return ""
    cleaned = _PREFIX_RE.sub("", str(name).strip())
    cleaned = re.sub(r"\s+", "", cleaned).strip()
    return cleaned


def extract_student_number(val: str) -> str:
    """Extract digits from a student_no or anonymized_id string."""
    if not val:
        return ""
    m = re.search(r"\d+", str(val))
    return m.group(0) if m else ""


def _numeric_sort_key(value: str) -> tuple:
    """Sort key that orders numeric prefixes naturally (1, 2, ..., 10, 11).

    Returns (has_number, number, raw_string) so pure-numeric values sort
    numerically while non-numeric values fall back to lexicographic order
    after numeric ones. Used to keep roster/template/grid ordering aligned
    across backend exports and frontend displays.
    """
    if not value:
        return (False, 0, "")
    m = re.search(r"\d+", str(value))
    if m:
        return (True, int(m.group(0)), str(value))
    return (False, 0, str(value))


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
    df, columns, _metadata = parse_score_file_with_metadata(file_bytes, filename)
    return df, columns


def _read_template_metadata(file_bytes: bytes) -> Dict[str, Any]:
    """Read the "ข้อมูลแบบฟอร์ม" info sheet from a template-generated Excel.

    Returns an empty dict when the sheet is absent (e.g. plain CSV uploads
    or hand-built Excel files). The template endpoint writes classroom_id,
    exam_batch_id, and editable metadata cells (ชื่อชุดคะแนน /
    ประเภทการสอบ / วันที่สอบ) into this sheet so re-upload can recover
    them without the teacher re-entering them in the upload form.
    """
    metadata: Dict[str, Any] = {}
    try:
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(file_bytes), read_only=True, data_only=True)
        if "ข้อมูลแบบฟอร์ม" not in wb.sheetnames:
            return metadata
        ws = wb["ข้อมูลแบบฟอร์ม"]
        # The info sheet is a two-column key/value table (หัวข้อ | ค่า).
        for row in ws.iter_rows(values_only=True):
            if not row or len(row) < 2:
                continue
            key = str(row[0]).strip() if row[0] is not None else ""
            val = row[1]
            if not key:
                continue
            # Normalize empties to "" so callers can `if metadata.get(...)`
            # without distinguishing None vs missing.
            metadata[key] = "" if val is None else str(val) if not isinstance(val, (int, float)) else val
        wb.close()
    except Exception as e:
        logger.debug("Failed to read template metadata sheet: %s", e)
    return metadata


def parse_score_file_with_metadata(
    file_bytes: bytes,
    filename: str,
) -> Tuple[pd.DataFrame, Dict[str, Any], Dict[str, Any]]:
    """Parse an Excel/CSV file into a DataFrame, detect columns, and read
    template metadata from the "ข้อมูลแบบฟอร์ม" info sheet when present.

    Returns (DataFrame, column_mapping, template_metadata).

    For Excel files generated by ``/scores/template``, the score data lives
    on the "คะแนน" sheet and metadata on "ข้อมูลแบบฟอร์ม". Reading the
    first sheet blindly would parse the info sheet as scores (round-trip
    bug) — this function reads "คะแนน" explicitly when it exists.
    """
    lower_name = (filename or "").lower()
    metadata: Dict[str, Any] = {}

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
        # Read template metadata first (also tells us if this is a template
        # file by detecting the "ข้อมูลแบบฟอร์ม" sheet).
        metadata = _read_template_metadata(file_bytes)
        engine = "openpyxl" if lower_name.endswith(".xlsx") else None
        # If the template info sheet exists, read the "คะแนน" sheet
        # explicitly so we don't parse the info sheet as scores.
        target_sheet = "คะแนน" if metadata else None
        try:
            if target_sheet:
                # Try multi-row header read first (header=[0,1]) — the
                # template emits a two-row header for per-item columns.
                try:
                    raw = pd.read_excel(
                        io.BytesIO(file_bytes), engine=engine,
                        sheet_name=target_sheet, header=[0, 1],
                    )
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
                    df = pd.read_excel(
                        io.BytesIO(file_bytes), engine=engine,
                        sheet_name=target_sheet,
                    )
                    df = _flatten_merged_headers(df)
            else:
                # Non-template Excel: try multi-row header read first.
                try:
                    raw = pd.read_excel(io.BytesIO(file_bytes), engine=engine, header=[0, 1])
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
                    df = pd.read_excel(io.BytesIO(file_bytes), engine=engine)
                    df = _flatten_merged_headers(df)
        except Exception:
            df = pd.read_excel(io.BytesIO(file_bytes), engine="openpyxl")
            df = _flatten_merged_headers(df)
    else:
        try:
            df = pd.read_excel(io.BytesIO(file_bytes), engine="openpyxl")
            df = _flatten_merged_headers(df)
        except Exception:
            df = pd.read_csv(io.BytesIO(file_bytes))

    df = df.dropna(how="all").reset_index(drop=True)

    columns = detect_columns(df)
    return df, columns, metadata


def decrypt_student_name(encrypted_name: str, encryption_key_b64: str) -> str:
    """Decrypt a student name using AES-256-GCM.

    Handles three formats:
    - v1 prefix: v1:{ciphertext_b64}:{nonce_b64} (canonical) or the older
      swapped v1:{nonce_b64}:{ciphertext_b64} — GCM auth selects the order
    - JSON string: { ct: base64, nonce: base64 } (deprecated)
    - JSON string: { ciphertext: base64, nonce: base64 } (new)
    """
    if not encrypted_name or not encryption_key_b64:
        return ""

    try:
        import json
        import base64
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM

        candidate_pairs: list = []

        if encrypted_name.startswith("v1:"):
            parts = encrypted_name[3:].split(":")
            if len(parts) >= 2:
                # Two conventions exist in the wild:
                #   canonical  v1:{ciphertext}:{nonce}  (EncryptionService.encrypt_versioned)
                #   legacy     v1:{nonce}:{ciphertext}  (older writers / frontend unwrap)
                # GCM authentication distinguishes them — try both orders.
                candidate_pairs = [(parts[0], parts[1]), (parts[1], parts[0])]
        else:
            payload = json.loads(encrypted_name)
            ct_b64 = payload.get("ct") or payload.get("ciphertext")
            nonce_b64 = payload.get("nonce") or payload.get("iv")
            if ct_b64 and nonce_b64:
                candidate_pairs = [(ct_b64, nonce_b64)]

        if not candidate_pairs:
            return ""

        # Decode the base64 key — must be exactly 32 bytes for AES-256
        key = base64.b64decode(encryption_key_b64)
        if len(key) != 32:
            logger.warning("Encryption key is %d bytes, expected 32", len(key))
            return ""

        aesgcm = AESGCM(key)
        for ct_b64, nonce_b64 in candidate_pairs:
            try:
                ciphertext = base64.b64decode(ct_b64)
                nonce = base64.b64decode(nonce_b64)
                plaintext = aesgcm.decrypt(nonce, ciphertext, None)
                return plaintext.decode("utf-8")
            except Exception:
                continue  # wrong order / bad key — try next candidate
        logger.warning("Failed to decrypt student name: no candidate matched")
        return ""
    except Exception as e:
        logger.warning("Failed to decrypt student name: %s", e)
        return ""


def _resolve_key_for_student(
    student: Dict[str, Any],
    keyring: Dict[int, str],
) -> str:
    """Resolve the correct encryption key for a student based on their key version."""
    version = student.get("encryption_key_version") or 1
    key = keyring.get(version)
    if not key and keyring:
        key = next(iter(keyring.values()))
    return key or ""


def match_students(
    df: pd.DataFrame,
    columns: Dict[str, Any],
    classroom_students: List[Dict[str, Any]],
    keyring: Dict[int, str],
) -> Dict[str, Any]:
    """Match Excel/PDF rows against classroom students using 4-tier priority matching.

    1. Exact Number Match (Priority 1)
    2. Exact Clean Name Match (Priority 2)
    3. Partial Substring Match (Priority 3)
    4. Fuzzy String Similarity >= 80% (Priority 4)

    Args:
        keyring: Dict mapping key version (int) → base64 key string.
    """
    name_col = columns.get("student_name")
    no_col = columns.get("student_no")
    score_cols = columns.get("scores", [])

    # Decrypt and clean classroom student names + real student numbers
    db_students: List[Dict[str, Any]] = []
    for s in classroom_students:
        key_b64 = _resolve_key_for_student(s, keyring)
        raw_name = decrypt_student_name(s.get("encrypted_name", ""), key_b64)
        # encrypted_student_id uses the same AES-GCM envelope as encrypted_name;
        # decrypt it so we can match against the teacher's real roster number
        # (e.g. "10001") in addition to the internal anonymized_id (STD-xxx).
        raw_student_no = decrypt_student_name(s.get("encrypted_student_id", ""), key_b64)
        clean = clean_name(raw_name)
        clean_no_prefix = clean_thai_name(raw_name or clean)
        anon_id = s.get("anonymized_id", "")
        num_str = extract_student_number(anon_id)
        student_no_str = extract_student_number(raw_student_no)
        db_students.append({
            "id": s.get("id"),
            "anonymized_id": anon_id,
            "student_no": raw_student_no or "",
            "student_no_str": student_no_str,
            "raw_name": raw_name,
            "clean_name": clean,
            "clean_no_prefix": clean_no_prefix,
            "num_str": num_str,
            "classroom": s.get("classroom", ""),
            "grade_level": s.get("grade_level", 0),
        })

    matches: List[Dict[str, Any]] = []
    unmatched: List[Dict[str, Any]] = []
    used_db_ids: set = set()

    for idx, row in df.iterrows():
        excel_name = str(row.get(name_col, "")).strip() if name_col else ""
        excel_no = str(row.get(no_col, "")).strip() if no_col else ""
        excel_clean = clean_thai_name(excel_name)
        excel_num = extract_student_number(excel_no)

        scores = []
        for sc in score_cols:
            val = row.get(sc)
            try:
                scores.append(float(val) if pd.notna(val) else 0.0)
            except (ValueError, TypeError):
                scores.append(0.0)

        best_match = None
        best_score = 0

        for db_s in db_students:
            if db_s["id"] in used_db_ids:
                continue

            score = 0
            db_clean = db_s["clean_no_prefix"]
            db_anon = db_s["anonymized_id"]
            db_num = db_s["num_str"]
            db_student_no = db_s.get("student_no", "")
            db_student_no_str = db_s.get("student_no_str", "")

            # Priority 1: Exact Number Match (anonymized_id OR real student_no)
            if excel_num and (
                excel_no == db_anon
                or (db_num and excel_num == db_num)
                or (len(excel_no) >= 2 and (excel_no in db_anon or db_anon in excel_no))
                # P14-followup: also match the real student number (e.g. "10001")
                # that the new template xlsx writes into the "เลขที่" column.
                or (db_student_no and excel_no == db_student_no)
                or (db_student_no_str and excel_num == db_student_no_str)
            ):
                score = 100

            # Priority 2: Exact Clean Name Match
            elif excel_clean and db_clean and excel_clean == db_clean:
                score = 98

            # Priority 3: Partial Substring Match (min 3 chars)
            elif (
                excel_clean
                and db_clean
                and len(excel_clean) >= 3
                and (excel_clean in db_clean or db_clean in excel_clean)
            ):
                score = 90

            # Priority 4: Fuzzy String Similarity >= 80%
            else:
                sim = fuzz.token_sort_ratio(excel_clean.lower(), db_clean.lower()) if excel_clean and db_clean else 0
                if sim >= 80:
                    score = sim
                else:
                    score = 0

            if score > best_score:
                best_score = score
                best_match = db_s

        if best_match and best_score >= 60:
            used_db_ids.add(best_match["id"])
            matches.append({
                "row": int(idx),
                "excel_name": excel_name,
                "excel_no": excel_no,
                "matched_student_id": best_match["id"],
                "matched_name": best_match["raw_name"] or best_match["clean_name"],
                "anonymized_id": best_match["anonymized_id"],
                "confidence": min(int(best_score), 100),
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

    db_students_for_ui = [
        {
            "id": s["id"],
            "anonymized_id": s["anonymized_id"],
            "student_no": s.get("student_no", ""),
            "name": s["raw_name"] or s["clean_name"] or s["anonymized_id"],
            "_sort_key": _numeric_sort_key(s.get("student_no", "") or s["anonymized_id"] or ""),
        }
        for s in db_students
    ]
    db_students_for_ui.sort(key=lambda r: r["_sort_key"])
    for r in db_students_for_ui:
        r.pop("_sort_key", None)

    return {
        "matches": matches,
        "unmatched": unmatched,
        "match_rate": match_rate,
        "warning": warning,
        "db_students": db_students_for_ui,
    }


def extract_scores_with_overrides(
    df: pd.DataFrame,
    columns: Dict[str, Any],
    overrides: Dict[str, str],
    classroom_students: List[Dict[str, Any]],
    keyring: Dict[int, str],
    item_column_mappings: Optional[Dict[str, str]] = None,
    assessment_items: Optional[List[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """Re-extract scores applying manual mapping overrides and item column mappings.

    Args:
        overrides: Dict mapping excel_row_index (as string) → student_id.
        keyring: Dict mapping key version (int) → base64 key string.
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
        key_b64 = _resolve_key_for_student(s, keyring)
        raw_name = decrypt_student_name(s.get("encrypted_name", ""), key_b64)
        db_map[s["id"]] = {
            "id": s["id"],
            "anonymized_id": s.get("anonymized_id", ""),
            "raw_name": raw_name,
            "clean_name": clean_name(raw_name),
            "classroom": s.get("classroom", ""),
            "grade_level": s.get("grade_level", 0),
        }

    # First, do automatic matching
    match_result = match_students(df, columns, classroom_students, keyring)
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


def build_records_from_scores_json(
    scores_json: str,
    classroom_students: List[Dict[str, Any]],
    keyring: Dict[int, str],
    assessment_items: Optional[List[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """Build performance records from a JSON payload sent by the web
    paste-grid (an alternative to uploading an Excel file).

    The JSON format is a list of objects:
        [{"student_id": "<uuid>", "scores": [2.0, 3.0, ...]}, ...]

    When ``assessment_items`` is provided, each score in the list is
    mapped to the corresponding item (by index) and ``item_scores`` is
    populated with ``assessment_item_id`` / ``score`` / ``max_points``.

    This reuses the same record structure as
    ``extract_scores_with_overrides`` so the downstream upsert +
    analytics + report pipeline doesn't need to change.
    """
    import json as _json

    try:
        payload = _json.loads(scores_json)
    except _json.JSONDecodeError as e:
        raise ValueError(f"Invalid scores_json: {e}")

    if not isinstance(payload, list):
        raise ValueError("scores_json must be a list of student score objects")

    # Build student lookup
    db_map: Dict[str, Dict[str, Any]] = {}
    for s in classroom_students:
        key_b64 = _resolve_key_for_student(s, keyring)
        raw_name = decrypt_student_name(s.get("encrypted_name", ""), key_b64)
        db_map[s["id"]] = {
            "id": s["id"],
            "anonymized_id": s.get("anonymized_id", ""),
            "raw_name": raw_name,
            "clean_name": clean_name(raw_name),
            "classroom": s.get("classroom", ""),
            "grade_level": s.get("grade_level", 0),
        }

    # Build item max_points list (by index)
    item_max_points: List[float] = []
    item_ids: List[str] = []
    if assessment_items:
        for ai in assessment_items:
            item_ids.append(str(ai.get("id", "")))
            item_max_points.append(float(ai.get("max_points", 1.0)))

    total_max_score = sum(item_max_points) if item_max_points else 100.0

    records: List[Dict[str, Any]] = []
    for entry in payload:
        if not isinstance(entry, dict):
            continue
        student_id = str(entry.get("student_id", ""))
        if not student_id or student_id not in db_map:
            continue
        student = db_map[student_id]

        raw_scores = entry.get("scores", [])
        if not isinstance(raw_scores, list):
            continue

        scores: List[float] = []
        item_scores: List[Dict[str, Any]] = []
        for i, val in enumerate(raw_scores):
            try:
                score_val = float(val) if val is not None else 0.0
            except (ValueError, TypeError):
                score_val = 0.0
            scores.append(score_val)

            if i < len(item_ids):
                item_scores.append({
                    "assessment_item_id": item_ids[i],
                    "score": score_val,
                    "max_points": item_max_points[i] if i < len(item_max_points) else 1.0,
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
            "row_index": len(records),
        })

    return records
