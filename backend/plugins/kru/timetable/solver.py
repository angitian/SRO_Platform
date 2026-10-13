"""
OR-Tools CP-SAT timetable solver (deterministic — no LLM).

Written fresh from the constraint spec in docs/v2/features/timetable.md §2/§3/§9.2
(decision: "Write fresh from spec", no POC port available).

Constraints implemented
------------------------
HARD
  * A classroom has at most one lesson per (day, period).
  * Every teacher bound to a block (teacher_id + secondary_teacher_id +
    class_teachers) has at most one lesson per (day, period).
  * fixed_day / fixed_period blocks are pinned to that slot.
  * grade_group blocks (ลูกเสือ/ชุมนุม/โฮมรูม): ALL blocks of the same
    grade_group in the school occupy the SAME single slot (constraint
    masking per band). Each bound teacher's workload = 1 period/week
    constant regardless of how many teachers share the block
    (engineering checkpoint #1).

SOFT (weighted in the objective)
  * teacher_fatigue: ≤5 periods/day, no 4+ consecutive periods.
  * compact_schedule: penalize isolated free periods (gaps) per teacher/day.

The model is deliberately DB-agnostic: the API layer builds
:class:`BlockSpec` from the database and passes plain objects here, which
keeps the solver unit-testable with hand-built fixtures.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import List, Optional

from ortools.sat.python import cp_model

DAYS = 5          # จ–ศ (Mon–Fri)
PERIODS = 8       # คาบ 1–8


@dataclass
class BlockSpec:
    """One weekly teaching block (already teacher-expanded)."""
    id: str
    teacher_ids: List[str]          # primary + secondary + class_teachers
    classroom_id: str
    subject_area: str
    periods_per_week: int
    is_double_period: bool = False
    fixed_day: Optional[int] = None  # 1-based day 1..5
    fixed_period: Optional[int] = None  # 1-based period 1..8
    is_homeroom: bool = False
    grade_group: Optional[str] = None  # GradeGroup value


@dataclass
class SlotAssignment:
    block_id: str
    day: int          # 1-based
    period: int       # 1-based


@dataclass
class SolverResult:
    status: str                 # OPTIMAL | FEASIBLE | INFEASIBLE
    assignments: List[SlotAssignment] = field(default_factory=list)
    conflicts: List[str] = field(default_factory=list)
    objective: float = 0.0


class TimetableSolver:
    """CP-SAT wrapper: build + solve a weekly master timetable."""

    def __init__(self, blocks: List[BlockSpec], time_limit_seconds: float = 30.0):
        self.blocks = blocks
        self.time_limit = time_limit_seconds

    # ── model construction ────────────────────────────────────────────────
    def _build(self, model: cp_model.CpModel, x: dict):
        """Add hard + soft constraints over x[block_idx][day][period]."""
        blocks = self.blocks
        penalty_vars = []

        def _add_penalty(var, w=1):
            penalty_vars.append((var, w))

        # ── HARD: slot occupancy counts per block ──────────────────────────
        for bi, block in enumerate(blocks):
            if block.is_double_period:
                # y[(d, p)] = double block starts at (d, p), occupies p & p+1.
                y: dict = {}
                for d in range(DAYS):
                    for p in range(PERIODS - 1):
                        y[(d, p)] = model.NewBoolVar(f"dbl_{bi}_{d}_{p}")
                        model.AddImplication(y[(d, p)], x[bi][d][p])
                        model.AddImplication(y[(d, p)], x[bi][d][p + 1])
                model.Add(sum(y.values()) == (block.periods_per_week + 1) // 2)
                # Any occupied slot must be covered by a start here or before.
                for d in range(DAYS):
                    for p in range(PERIODS):
                        starts = []
                        if p < PERIODS - 1:
                            starts.append(y[(d, p)])
                        if p > 0:
                            starts.append(y[(d, p - 1)])
                        model.AddBoolOr(starts).OnlyEnforceIf(x[bi][d][p])
            else:
                model.Add(
                    sum(x[bi][d][p] for d in range(DAYS) for p in range(PERIODS))
                    == block.periods_per_week
                )

        # ── HARD: fixed slots ──────────────────────────────────────────────
        for bi, block in enumerate(blocks):
            if block.fixed_day is not None and block.fixed_period is not None:
                model.Add(x[bi][block.fixed_day - 1][block.fixed_period - 1] == 1)

        # ── HARD: classroom at most one lesson per slot ────────────────────
        classroom_blocks: dict = {}
        for bi, block in enumerate(blocks):
            classroom_blocks.setdefault(block.classroom_id, []).append(bi)
        for cid, bis in classroom_blocks.items():
            for d in range(DAYS):
                for p in range(PERIODS):
                    model.Add(sum(x[bi][d][p] for bi in bis) <= 1)

        # ── HARD: teacher at most one lesson per slot (expanded set) ───────
        teacher_blocks: dict = {}
        for bi, block in enumerate(blocks):
            for tid in block.teacher_ids:
                teacher_blocks.setdefault(tid, []).append(bi)
        for tid, bis in teacher_blocks.items():
            for d in range(DAYS):
                for p in range(PERIODS):
                    model.Add(sum(x[bi][d][p] for bi in bis) <= 1)

        # ── HARD: grade_group masking — one shared slot per band ───────────
        group_blocks: dict = {}
        for bi, block in enumerate(blocks):
            if block.grade_group:
                group_blocks.setdefault(block.grade_group, []).append(bi)
        for g, bis in group_blocks.items():
            anchor: dict = {}
            for d in range(DAYS):
                for p in range(PERIODS):
                    anchor[(d, p)] = model.NewBoolVar(f"grp_{g}_{d}_{p}")
            model.Add(sum(anchor.values()) == 1)
            for bi in bis:
                for d in range(DAYS):
                    for p in range(PERIODS):
                        model.AddImplication(x[bi][d][p], anchor[(d, p)])

        # ── SOFT constraints ───────────────────────────────────────────────
        for tid, bis in teacher_blocks.items():
            for d in range(DAYS):
                busy_vars = []
                for p in range(PERIODS):
                    bv = model.NewBoolVar(f"busy_{tid}_{d}_{p}")
                    model.Add(bv == sum(x[bi][d][p] for bi in bis))
                    busy_vars.append(bv)

                # fatigue: daily load ≤ 5
                load = model.NewIntVar(0, PERIODS, f"load_{tid}_{d}")
                model.Add(load == sum(busy_vars))
                over = model.NewIntVar(0, PERIODS, f"over_{tid}_{d}")
                model.Add(over >= load - 5)
                _add_penalty(over, w=2)

                # fatigue: no 4+ consecutive periods
                for p in range(PERIODS - 3):
                    run = model.NewBoolVar(f"run_{tid}_{d}_{p}")
                    model.Add(sum(busy_vars[p:p + 4]) <= 3 + run)
                    _add_penalty(run, w=2)

                # compact: isolated free period between two busy ones
                for p in range(1, PERIODS - 1):
                    gap = model.NewBoolVar(f"gap_{tid}_{d}_{p}")
                    model.Add(gap <= busy_vars[p - 1])
                    model.Add(gap <= busy_vars[p + 1])
                    model.Add(
                        gap >= busy_vars[p - 1] + busy_vars[p + 1] - busy_vars[p] - 1
                    )
                    _add_penalty(gap, w=1)

        model.Minimize(sum(w * v for v, w in penalty_vars))
        return penalty_vars

    # ── public API ─────────────────────────────────────────────────────────
    def solve(self) -> SolverResult:
        model = cp_model.CpModel()
        x: dict = {}
        for bi, block in enumerate(self.blocks):
            x[bi] = {
                d: [model.NewBoolVar(f"x_{bi}_{d}_{p}") for p in range(PERIODS)]
                for d in range(DAYS)
            }
        self._build(model, x)

        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = self.time_limit
        solver.parameters.num_search_workers = 8
        status = solver.Solve(model)

        result = SolverResult(status="INFEASIBLE")
        if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            result.status = "OPTIMAL" if status == cp_model.OPTIMAL else "FEASIBLE"
            result.objective = solver.ObjectiveValue()
            for bi, block in enumerate(self.blocks):
                for d in range(DAYS):
                    for p in range(PERIODS):
                        if solver.Value(x[bi][d][p]) == 1:
                            result.assignments.append(
                                SlotAssignment(block_id=block.id, day=d + 1, period=p + 1)
                            )
        else:
            result.conflicts = self._describe_infeasible()
        return result

    def _describe_infeasible(self) -> List[str]:
        """Readable conflict summary when the solver cannot place all blocks."""
        total = sum(b.periods_per_week for b in self.blocks)
        capacity = DAYS * PERIODS
        msgs = [
            f"Solver could not place all {len(self.blocks)} blocks "
            f"({total} periods/week) into {capacity} weekly slots."
        ]
        load = Counter()
        for b in self.blocks:
            for tid in b.teacher_ids:
                load[tid] += b.periods_per_week
        for tid, n in load.items():
            if n > capacity:
                msgs.append(f"Teacher {tid} has {n} periods/week (> {capacity} available).")
        cload = Counter()
        for b in self.blocks:
            cload[b.classroom_id] += b.periods_per_week
        for cid, n in cload.items():
            if n > capacity:
                msgs.append(f"Classroom {cid} has {n} periods/week (> {capacity} available).")
        return msgs
