"""
Preflight feasibility checks — deterministic validator run BEFORE CP-SAT
(POC parity: blocking issues surfaced in Thai before the solver is invoked).

Checks
------
structure        block ids / teacher sets / classroom refs complete
periods          periods_per_week fits the grid (doubles need pairs)
grade_group      band activities must be single-period anchored blocks
capacity-teacher teacher's total periods ≤ grid slots
capacity-class   classroom's total periods ≤ grid slots
capacity-room    room's total periods ≤ grid slots
fixed-ranges     every pinned slot inside the grid
fixed-collisions two blocks can't both be pinned to (day, period) unless they
                 share a grade band or activity group (same activity, once)
activity-group   P2 — same-group blocks must pin identical slots; a pin on one
                 member is a pin on all; colliding pins inside a group = error
pe-window        outdoor PE can't be forced into the heat window
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from .solver import BlockSpec, SolverConfig


@dataclass
class PreflightReport:
    ok: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


def _pinned_slots(b: BlockSpec) -> List[Tuple[int, int]]:
    """All (day, period) pins for a block — fixed_slots ∪ legacy pair."""
    pins = [
        (int(s.get("day", 0)), int(s.get("period", 0)))
        for s in (b.fixed_slots or [])
        if s.get("day") and s.get("period")
    ]
    if not pins and b.fixed_day and b.fixed_period:
        pins.append((b.fixed_day, b.fixed_period))
    return pins


def run_preflight(
    blocks: List[BlockSpec],
    config: Optional[SolverConfig] = None,
) -> PreflightReport:
    cfg = config or SolverConfig()
    days, periods = cfg.days, cfg.periods
    report = PreflightReport(ok=True)
    grid = days * periods

    # ── structure ────────────────────────────────────────────────────────────
    for b in blocks:
        if not b.id:
            report.errors.append("มีบล็อกที่ไม่มี id")
        if not b.teacher_ids:
            report.errors.append(f"บล็อก '{b.subject_area}' ไม่มีครูผู้สอน")
        if not b.classroom_id:
            report.errors.append(f"บล็อก '{b.subject_area}' ไม่มีห้องเรียน")

    # ── per-block periods fit ────────────────────────────────────────────────
    for b in blocks:
        if b.periods_per_week < 1:
            report.errors.append(
                f"วิชา '{b.subject_area}' ({b.classroom_id}): "
                f"จำนวนคาบ/สัปดาห์ต้องมากกว่า 0"
            )
        if b.periods_per_week > grid:
            report.errors.append(
                f"วิชา '{b.subject_area}' ({b.classroom_id}): "
                f"{b.periods_per_week} คาบ เกินตาราง {days} วัน × {periods} คาบ"
            )
        if b.is_double_period and b.periods_per_week % 2:
            report.warnings.append(
                f"วิชา '{b.subject_area}' ({b.classroom_id}): คาบคู่กับจำนวนคาบ "
                f"คี่ ({b.periods_per_week}) — จะใช้ {b.periods_per_week // 2} คู่"
            )
        if b.grade_group and b.periods_per_week != 1:
            report.errors.append(
                f"กิจกรรม '{b.subject_area}' กลุ่มชั้น '{b.grade_group}': "
                f"ต้องมี 1 คาบต่อบล็อก (พบ {b.periods_per_week})"
            )

    # ── capacity: teachers / classrooms / rooms ──────────────────────────────
    def _cap(items: Dict[str, Tuple[int, str]], label: str):
        for key, (total, name) in items.items():
            if total > grid:
                report.errors.append(
                    f"{label} '{name}': ภาระงานรวม {total} คาบ เกินตาราง "
                    f"{days}×{periods} = {grid} คาบ"
                )

    teachers: Dict[str, Tuple[int, str]] = {}
    for b in blocks:
        for t in b.teacher_ids:
            total, _ = teachers.get(t, (0, t))
            teachers[t] = (total + b.periods_per_week, t)
    # POC semantics: a supervisor overseeing N expanded classroom copies of the
    # same activity_group at the same pinned slots teaches each slot ONCE —
    # replace the per-block sum with the union of that group's pinned slots.
    group_raw: Dict[Tuple[str, str], int] = {}
    group_slots: Dict[Tuple[str, str], set] = {}
    for b in blocks:
        if not b.activity_group:
            continue
        for t in b.teacher_ids:
            key = (b.activity_group, t)
            group_raw[key] = group_raw.get(key, 0) + b.periods_per_week
            group_slots.setdefault(key, set()).update(_pinned_slots(b))
    for (group, t), slots in group_slots.items():
        raw = group_raw.get((group, t), 0)
        deduped = len(slots) or raw  # unpinned copies keep per-block count
        if deduped < raw:
            total, name = teachers.get(t, (0, t))
            teachers[t] = (total - raw + deduped, name)
    _cap(teachers, "ครู")

    classes: Dict[str, Tuple[int, str]] = {}
    for b in blocks:
        total, _ = classes.get(b.classroom_id, (0, b.classroom_id))
        classes[b.classroom_id] = (total + b.periods_per_week, b.classroom_id)
    _cap(classes, "ห้องเรียน")

    rooms: Dict[str, Tuple[int, str]] = {}
    for b in blocks:
        if b.room_id:
            total, _ = rooms.get(b.room_id, (0, b.room_id))
            rooms[b.room_id] = (total + b.periods_per_week, b.room_id)
    _cap(rooms, "ห้องพิเศษ")

    # ── fixed slots: ranges ─────────────────────────────────────────────────
    banned = {
        (int(s.get("day", 0)), int(s.get("period", 0)))
        for s in (cfg.assembly_slots or [])
    }
    warned_banned = set()
    for b in blocks:
        for day, period in _pinned_slots(b):
            if not (1 <= day <= days and 1 <= period <= periods):
                report.errors.append(
                    f"บล็อก '{b.subject_area}' ({b.classroom_id}): "
                    f"คาบตรึง วัน {day} คาบ {period} อยู่นอกตาราง "
                    f"({days} วัน × {periods} คาบ)"
                )
            elif (day, period) in banned or period in (cfg.lunch_periods or []):
                kind = "พักเที่ยง" if period in (cfg.lunch_periods or []) else "กิจกรรมหน้าเสาธง"
                key = (day, period, b.subject_area)
                if key not in warned_banned:
                    warned_banned.add(key)
                    report.warnings.append(
                        f"บล็อก '{b.subject_area}': คาบตรึง วัน {day} คาบ {period} "
                        f"ตรงช่วง{kind} — solver ให้สิทธิคาบตรึง "
                        f"(ตรวจสอบ lunch/assembly ใน config ว่าตรงโรงเรียน)"
                    )

    # ── fixed slots: collisions (P2 — activity groups pin together) ─────────
    pins_at: Dict[Tuple[int, int], List[BlockSpec]] = {}
    for b in blocks:
        for slot in _pinned_slots(b):
            pins_at.setdefault(slot, []).append(b)
    for (day, period), blks in pins_at.items():
        # group by (grade_group or activity_group) — same activity = one pin
        clusters: Dict[str, List[BlockSpec]] = {}
        for b in blks:
            key = b.activity_group or b.grade_group or f"__{b.id}"
            clusters.setdefault(key, []).append(b)
        real = list(clusters.values())
        # a classroom can only host one pinned lesson at a slot
        per_class = {}
        for b in blks:
            if b.classroom_id in per_class:
                report.errors.append(
                    f"คาบตรึงชนกัน: วัน {day} คาบ {period} — ห้อง "
                    f"{b.classroom_id} มีทั้ง '{per_class[b.classroom_id]}' "
                    f"และ '{b.subject_area}'"
                )
            per_class[b.classroom_id] = b.subject_area
        # a room can only host one pinned lesson at a slot
        per_room: Dict[str, BlockSpec] = {}
        for cluster in real:
            for b in cluster:
                if b.room_id and b.room_id in per_room:
                    report.errors.append(
                        f"คาบตรึงชนกัน: วัน {day} คาบ {period} — ห้องพิเศษ "
                        f"'{b.room_id}' ถูกใช้ซ้ำโดย '{per_room[b.room_id].subject_area}' "
                        f"และ '{b.subject_area}'"
                    )
                elif b.room_id:
                    per_room[b.room_id] = b
        # distinct activities sharing a supervisor — POC tolerates this
        # (advisory supervision counts once); the solver emits a warning too.
        # A collision that involves a REGULAR class block is a real
        # double-booking and stays a blocking error.
        for i in range(len(real)):
            for j in range(i + 1, len(real)):
                shared = set(real[i][0].teacher_ids) & set(real[j][0].teacher_ids)
                if not shared:
                    continue
                advisory = all(
                    b.activity_group or b.grade_group
                    for b in real[i] + real[j]
                )
                if advisory:
                    report.warnings.append(
                        f"คาบตรึงคุมซ้อน: วัน {day} คาบ {period} — "
                        f"กิจกรรม '{real[i][0].subject_area}' กับ "
                        f"'{real[j][0].subject_area}' ใช้ครูคนเดียวกัน "
                        f"(นับภาระครั้งเดียว — ตรวจสอบไฟล์คาบพิเศษ)"
                    )
                else:
                    report.errors.append(
                        f"คาบตรึงชนกัน: วัน {day} คาบ {period} — "
                        f"บล็อก '{real[i][0].subject_area}' กับ "
                        f"'{real[j][0].subject_area}' ใช้ครูคนเดียวกัน"
                    )

    # ── P2: activity-group slot synchronization ─────────────────────────────
    groups: Dict[str, List[BlockSpec]] = {}
    for b in blocks:
        if b.activity_group:
            groups.setdefault(b.activity_group, []).append(b)
    for gkey, members in groups.items():
        pinned = [set(_pinned_slots(m)) for m in members]
        non_empty = [p for p in pinned if p]
        if non_empty and any(p != non_empty[0] for p in pinned):
            report.errors.append(
                f"กิจกรรม '{members[0].subject_area}' (กลุ่ม {gkey}): "
                f"คาบตรึงของแต่ละห้องไม่ตรงกัน — ครูผู้สอนร่วมจะชนกัน"
            )
        if len(members) > 1 and not non_empty:
            report.warnings.append(
                f"กิจกรรม '{members[0].subject_area}': ขยาย {len(members)} ห้อง "
                f"แต่ไม่มีคาบตรึง — solver จะจัดให้ตรงกันอัตโนมัติ"
            )

    # ── outdoor PE vs heat window / pins ────────────────────────────────────
    pe_usable = days * (periods - max(0, cfg.pe_ban_end - cfg.pe_ban_start))
    for b in blocks:
        if not b.is_outdoor_pe:
            continue
        if b.periods_per_week > pe_usable:
            report.errors.append(
                f"พละกลางแจ้ง '{b.subject_area}' ({b.classroom_id}): "
                f"{b.periods_per_week} คาบ แต่ช่วงแดดร้อนเหลือใช้ได้ "
                f"{pe_usable} คาบ"
            )
        for day, period in _pinned_slots(b):
            if cfg.pe_ban_start <= period - 1 < cfg.pe_ban_end:
                report.errors.append(
                    f"พละกลางแจ้ง '{b.subject_area}': คาบตรึง คาบ {period} "
                    f"อยู่ในช่วงแดดร้อน (คาบ {cfg.pe_ban_start + 1}–{cfg.pe_ban_end})"
                )

    # ── per-teacher constraint sanity (Teacher_Constraints) ─────────────────
    pinned_by_teacher: Dict[str, List[Tuple[BlockSpec, int, int]]] = {}
    for b in blocks:
        for day, period in _pinned_slots(b):
            for t in b.teacher_ids:
                pinned_by_teacher.setdefault(t, []).append((b, day, period))
    for tid, tc in (cfg.teacher_constraints or {}).items():
        unavail = tc.get("unavailable_slots") or []
        if len(unavail) >= grid:
            report.errors.append(
                f"ครู {tid}: ไม่ว่างทุกคาบในตาราง — ปรับ unavailable_slots"
            )
        mn, mx = tc.get("min_periods_per_week"), tc.get("max_periods_per_week")
        if mn and mx and int(mn) > int(mx):
            report.errors.append(
                f"ครู {tid}: คาบขั้นต่ำ ({mn}) มากกว่าคาบสูงสุด ({mx})"
            )
        # Pin vs ban — a teacher marked unavailable on their own pinned slot
        # is a structural contradiction (hard INFEASIBLE, not a partial).
        banned = {
            (int(s.get("day", 0)), int(s.get("period", 0)))
            for s in unavail
            if isinstance(s, dict)
        }
        if banned:
            for b, day, period in pinned_by_teacher.get(tid, []):
                if (day, period) in banned:
                    report.errors.append(
                        f"ครู {tid}: ไม่ว่าง วัน {day} คาบ {period} แต่มีบล็อกตรึง "
                        f"'{b.subject_area}' ในคาบเดียวกัน — ปรับคาบตรึงหรือ unavailable_slots"
                    )
                    break

    report.ok = not report.errors
    return report
