"""
Feature Permission Registry service (ADR-0021 — หน้าจัดการสิทธิ์ฟีเจอร์รายระดับ).

Single source of truth for "which roles may use which feature":
  school override → global row → built-in default matrix (safety floor).

The built-in default matrix mirrors the previous hardcoded
``frontend/lib/constants/app-directory.ts`` (APP_ACCESS) + backend
``require_role`` lists, so an empty registry behaves exactly like the old
code — the registry only *changes* behavior when an admin writes rows.

``admin`` (superuser) is always allowed (mirrors resolveAppAccess bypass);
the matrix UI shows the admin column as informational/locked.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import app.models  # noqa: F401 — circular-import guard (see plugins/kru/timetable/excel_parser.py)
from app.models.feature_permission import FeaturePermission, SchoolFeatureOverride

ALL_ROLES = ["admin", "school_admin", "teacher", "viewer", "mep_head", "academic_head", "director"]
ROLE_SET = set(ALL_ROLES)

_TEACHER_PLUS = ["teacher", "mep_head", "school_admin", "academic_head", "admin"]
_ACADEMIC_MANAGER = ["academic_head", "school_admin", "admin"]
_SCHOOL_ADMIN_ONLY = ["school_admin", "admin"]
_MANAGER = ["school_admin", "academic_head", "director", "admin"]

# feature_key → {name, tier, category, roles} — mirror of APP_CATALOG/APP_ACCESS.
DEFAULT_FEATURE_MATRIX: Dict[str, Dict] = {
    "kru-home":          {"name": "คลังวิชาเรียน", "tier": "FREE", "category": "TEACHING", "roles": ALL_ROLES},
    "lesson-plans":      {"name": "แผนการสอน & ตัวชี้วัด", "tier": "FREE", "category": "TEACHING", "roles": ALL_ROLES},
    "exam-analyzer":     {"name": "สแกนตรวจข้อสอบ", "tier": "FREE", "category": "TEACHING", "roles": ALL_ROLES},
    "gradebook":         {"name": "สมุดคะแนน & ปพ.5", "tier": "PRO", "category": "TEACHING", "roles": _TEACHER_PLUS},
    "analytics":         {"name": "วิเคราะห์ผลการเรียนรู้", "tier": "PRO", "category": "TEACHING", "roles": _TEACHER_PLUS},
    "timetable":         {"name": "ตารางสอนฉัน", "tier": "FREE", "category": "TIMETABLE", "roles": ALL_ROLES},
    "mission-calendar":  {"name": "ปฏิทินกิจกรรม & งาน", "tier": "FREE", "category": "TIMETABLE", "roles": ALL_ROLES},
    "mission-control":   {"name": "Mission Control วิชาการ", "tier": "SCHOOL_LICENSE", "category": "TIMETABLE", "roles": _TEACHER_PLUS},
    "timetable-admin":   {"name": "จัดตารางสอนกลาง", "tier": "SCHOOL_LICENSE", "category": "TIMETABLE", "roles": _SCHOOL_ADMIN_ONLY},
    "pacing":            {"name": "Pacing Telemetry", "tier": "SCHOOL_LICENSE", "category": "ADMIN", "roles": _ACADEMIC_MANAGER},
    "executive":         {"name": "Executive Dashboard", "tier": "SCHOOL_LICENSE", "category": "ADMIN", "roles": _MANAGER},
    "govdoc":            {"name": "เอกสาร & คำสั่งราชการ", "tier": "SCHOOL_LICENSE", "category": "COMPLIANCE", "roles": _TEACHER_PLUS},
    "staff-directory":   {"name": "ทะเบียนบุคลากร & บทบาท", "tier": "SCHOOL_LICENSE", "category": "ADMIN", "roles": _ACADEMIC_MANAGER},
    "settings":          {"name": "ตั้งค่าบัญชี", "tier": "FREE", "category": "ADMIN", "roles": ALL_ROLES},
}

# Roles shown as editable columns in the matrix UI (admin column is locked-on).
EDITABLE_ROLES = ["school_admin", "teacher", "viewer", "mep_head", "academic_head", "director"]


def _validate(feature_key: str, rules: List[dict]) -> None:
    """Validate feature_key + roles — raise ValueError with a Thai message."""
    if feature_key not in DEFAULT_FEATURE_MATRIX:
        raise ValueError(f"ไม่รู้จักฟีเจอร์ '{feature_key}' — ตรวจสอบ feature registry")
    for r in rules:
        if r.get("role") not in ROLE_SET:
            raise ValueError(f"บทบาท '{r.get('role')}' ไม่ถูกต้อง (ต้องเป็นหนึ่งใน {ALL_ROLES})")


# ── resolver ─────────────────────────────────────────────────────────────────
async def resolve_feature(
    db: AsyncSession,
    feature_key: str,
    role: str,
    school_id=None,
) -> bool:
    """Effective permission for (feature_key, role, school)."""
    if role == "admin":
        return True  # superuser bypass (mirrors resolveAppAccess)
    meta = DEFAULT_FEATURE_MATRIX.get(feature_key)
    if meta is None:
        return False

    if school_id is not None:
        row = (
            await db.execute(
                select(SchoolFeatureOverride).where(
                    SchoolFeatureOverride.school_id == school_id,
                    SchoolFeatureOverride.feature_key == feature_key,
                    SchoolFeatureOverride.role == role,
                )
            )
        ).scalar_one_or_none()
        if row is not None:
            return bool(row.allowed)

    row = (
        await db.execute(
            select(FeaturePermission).where(
                FeaturePermission.feature_key == feature_key,
                FeaturePermission.role == role,
            )
        )
    ).scalar_one_or_none()
    if row is not None:
        return bool(row.allowed)

    return role in meta["roles"]


# ── read views ───────────────────────────────────────────────────────────────
async def get_matrix(db: AsyncSession, school_id=None) -> dict:
    """Full matrix: per feature → {defaults, global rows, school rows, effective}."""
    global_rows = (await db.execute(select(FeaturePermission))).scalars().all()
    global_map: Dict[Tuple[str, str], bool] = {}
    for r in global_rows:
        global_map[(r.feature_key, r.role)] = r.allowed

    school_map: Dict[Tuple[str, str], bool] = {}
    if school_id is not None:
        rows = (
            await db.execute(
                select(SchoolFeatureOverride).where(SchoolFeatureOverride.school_id == school_id)
            )
        ).scalars().all()
        for r in rows:
            school_map[(r.feature_key, r.role)] = r.allowed

    features = []
    for key, meta in DEFAULT_FEATURE_MATRIX.items():
        default_roles = list(meta["roles"])
        cells = []
        for role in EDITABLE_ROLES:
            default_allowed = role in meta["roles"]
            global_allowed = global_map.get((key, role))
            school_allowed = school_map.get((key, role))
            effective = school_allowed if school_allowed is not None else (
                global_allowed if global_allowed is not None else default_allowed
            )
            cells.append({
                "role": role,
                "default": default_allowed,
                "global": global_allowed,   # None = inherit default
                "school": school_allowed,   # None = inherit global/default
                "effective": effective,
            })
        features.append({
            "feature_key": key,
            "name": meta["name"],
            "tier": meta["tier"],
            "category": meta["category"],
            "default_roles": default_roles,
            "admin_allowed": True,
            "cells": cells,
        })
    return {"roles": EDITABLE_ROLES, "features": features, "school_id": str(school_id) if school_id else None}


async def get_effective(db: AsyncSession, role: str, school_id=None) -> dict:
    """Effective allowed set for one (role, school) — drives the FE app gate."""
    items = []
    for key in DEFAULT_FEATURE_MATRIX:
        items.append({
            "feature_key": key,
            "allowed": await resolve_feature(db, key, role, school_id),
        })
    return {"role": role, "items": items}


# ── writes ───────────────────────────────────────────────────────────────────
async def set_global(
    db: AsyncSession,
    feature_key: str,
    rules: List[dict],
    updated_by=None,
) -> dict:
    """Upsert global rows for a feature. rule.allowed None = reset to default."""
    _validate(feature_key, rules)
    for rule in rules:
        role = rule["role"]
        allowed = rule.get("allowed")
        row = (
            await db.execute(
                select(FeaturePermission).where(
                    FeaturePermission.feature_key == feature_key,
                    FeaturePermission.role == role,
                )
            )
        ).scalar_one_or_none()
        if allowed is None:
            if row is not None:
                await db.delete(row)
            continue
        if row is None:
            db.add(FeaturePermission(feature_key=feature_key, role=role, allowed=bool(allowed), updated_by=updated_by))
        else:
            row.allowed = bool(allowed)
            row.updated_by = updated_by
    await db.commit()
    return {"feature_key": feature_key, "updated": len(rules)}


async def set_school(
    db: AsyncSession,
    school_id,
    feature_key: str,
    rules: List[dict],
    updated_by=None,
) -> dict:
    """Upsert per-school override rows. rule.allowed None = inherit global/default."""
    _validate(feature_key, rules)
    for rule in rules:
        role = rule["role"]
        allowed = rule.get("allowed")
        row = (
            await db.execute(
                select(SchoolFeatureOverride).where(
                    SchoolFeatureOverride.school_id == school_id,
                    SchoolFeatureOverride.feature_key == feature_key,
                    SchoolFeatureOverride.role == role,
                )
            )
        ).scalar_one_or_none()
        if allowed is None:
            if row is not None:
                await db.delete(row)
            continue
        if row is None:
            db.add(SchoolFeatureOverride(
                school_id=school_id, feature_key=feature_key,
                role=role, allowed=bool(allowed), updated_by=updated_by,
            ))
        else:
            row.allowed = bool(allowed)
            row.updated_by = updated_by
    await db.commit()
    return {"school_id": str(school_id), "feature_key": feature_key, "updated": len(rules)}
