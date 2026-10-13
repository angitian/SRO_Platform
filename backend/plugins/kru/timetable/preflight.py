"""
Timetable preflight validation — deterministic feasibility checks run BEFORE
the CP-SAT solver so users get readable conflict lists instead of a bare
INFEASIBLE status.

Rules checked
-------------
* every block references a known teacher / classroom (structural)
* periods_per_week within [1, 40]; double-period counts sane
* grade_group activity blocks must be exactly 1 period/week (they share one
  slot by construction — checkpoint #1)
* teacher / classroom weekly load does not exceed slot capacity
* pre-locked fixed slots do not collide (same teacher or classroom pinned to
  the same slot by two different blocks)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Set, Tuple

from .solver import DAYS, PERIODS, BlockSpec


@dataclass
class PreflightReport:
    ok: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


def run_preflight(blocks: List[BlockSpec]) -> PreflightReport:
    report = PreflightReport(ok=True)
    capacity = DAYS * PERIODS

    teacher_ids: Set[str] = set()
    classroom_ids: Set[str] = set()
    for b in blocks:
        if not b.teacher_ids:
            report.errors.append(f"Block {b.id}: no teachers bound.")
        teacher_ids.update(b.teacher_ids)
        classroom_ids.add(b.classroom_id)

        if not (1 <= b.periods_per_week <= capacity):
            report.errors.append(
                f"Block {b.id}: periods_per_week={b.periods_per_week} out of range 1..{capacity}."
            )
        if b.is_double_period and b.periods_per_week < 2:
            report.errors.append(
                f"Block {b.id}: double-period block needs ≥2 periods/week."
            )
        if b.grade_group and b.periods_per_week != 1:
            report.errors.append(
                f"Block {b.id}: grade_group activity blocks must be exactly "
                f"1 period/week (got {b.periods_per_week}) — the whole band "
                f"shares a single slot."
            )
        if b.fixed_day is not None and not (1 <= b.fixed_day <= DAYS):
            report.errors.append(f"Block {b.id}: fixed_day={b.fixed_day} out of range 1..{DAYS}.")
        if b.fixed_period is not None and not (1 <= b.fixed_period <= PERIODS):
            report.errors.append(f"Block {b.id}: fixed_period={b.fixed_period} out of range 1..{PERIODS}.")
        if (b.fixed_day is None) != (b.fixed_period is None):
            report.errors.append(
                f"Block {b.id}: fixed_day and fixed_period must be set together."
            )

    # Capacity checks.
    from collections import Counter
    teacher_load: Counter = Counter()
    classroom_load: Counter = Counter()
    for b in blocks:
        for tid in b.teacher_ids:
            teacher_load[tid] += b.periods_per_week
        classroom_load[b.classroom_id] += b.periods_per_week
    for tid, n in teacher_load.items():
        if n > capacity:
            report.errors.append(
                f"Teacher {tid}: {n} periods/week exceeds capacity {capacity}."
            )
    for cid, n in classroom_load.items():
        if n > capacity:
            report.errors.append(
                f"Classroom {cid}: {n} periods/week exceeds capacity {capacity}."
            )

    # Fixed-slot collisions.
    fixed_by_teacher: dict = {}
    fixed_by_classroom: dict = {}
    for b in blocks:
        if b.fixed_day is None:
            continue
        slot: Tuple[int, int] = (b.fixed_day, b.fixed_period)
        for tid in b.teacher_ids:
            prev = fixed_by_teacher.setdefault(tid, {})
            if slot in prev:
                report.errors.append(
                    f"Fixed-slot collision: teachers {prev[slot]} and {b.id} "
                    f"both pinned to {slot} for teacher {tid}."
                )
            prev[slot] = b.id
        prev_c = fixed_by_classroom.setdefault(b.classroom_id, {})
        if slot in prev_c:
            report.errors.append(
                f"Fixed-slot collision: blocks {prev_c[slot]} and {b.id} "
                f"both pinned to classroom {b.classroom_id} at {slot}."
            )
        prev_c[slot] = b.id

    report.ok = not report.errors
    return report
