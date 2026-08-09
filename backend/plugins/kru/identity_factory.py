"""Centralized Identity & Token Factory for SRO Platform V2.

Provides single-source-of-truth token generation and normalization rules across
extractors, APIs, seeding scripts, and data importers.
"""

import re
import hashlib
from typing import Optional


def normalize_classroom_token(raw_cls: Optional[str]) -> str:
    """Normalize classroom token string (e.g. 'ป.2/1 ', 'CU.2/1', '2/1' -> 'ป.2/1')."""
    if not raw_cls:
        return "DEFAULT"
    cls = raw_cls.strip()
    # Normalize common representations
    if cls.startswith("CU."):
        cls = "ป." + cls[3:]
    return cls


def extract_canonical_hash(token: str) -> str:
    """Extract upper-case hexadecimal student hash from any token or anonymized_id.

    Handles tokens like:
    - STD-0cde1df3291159e-G5-C1-Y69-UNK -> 0CDE1DF3291159E
    - STD-STD-b8df-G5-Cป.2/1-Y2569 -> B8DF
    - STD-b8dfacf6-G5-Cป.2/1-Y2569 -> B8DFACF6
    """
    if not token:
        return ""
    # Strip any leading STD prefixes
    s = re.sub(r"^(STD-V2-|STD-STD-|STD-)", "", token, flags=re.IGNORECASE)
    # Match hexadecimal hash before the first delimiter (e.g., -G or _ or -C)
    m = re.match(r"^([0-9a-fA-F]+)", s)
    return m.group(1).upper() if m else ""


def generate_canonical_composite_token(
    master_hash_or_id: str,
    grade_level: int,
    classroom: str,
    academic_year: str,
    subject_code: str = "MATH",
) -> str:
    """Generate standardized composite token string.

    Format: STD-<8char_hash>-G<grade>-C<classroom>-Y<year>-<subject>
    Example: STD-B8DFACF6-G5-Cป.2/1-Y2569-MATH
    """
    raw_hash = extract_canonical_hash(master_hash_or_id)
    if not raw_hash:
        # Fallback SHA256 hash if raw input is a plain text name or ID
        raw_hash = hashlib.sha256(master_hash_or_id.encode("utf-8")).hexdigest()[:8].upper()
    else:
        raw_hash = raw_hash[:8].upper()

    cls = normalize_classroom_token(classroom)
    grade = grade_level if grade_level is not None else 0
    year = str(academic_year).strip() if academic_year else "2569"
    subj = (subject_code or "MATH").strip().upper()

    return f"STD-{raw_hash}-G{grade}-C{cls}-Y{year}-{subj}"
