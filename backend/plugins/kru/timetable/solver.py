"""
CP-SAT timetable solver (POC parity — SRO_Timetable/logic.md).

Model
-----
One BoolVar ``x[block, day, period]`` per (block, slot) — "lesson placed at
that slot" (for double-period blocks: first-period occupancy). Double blocks
place consecutive pairs via a second var ``y[block, day, start]``.

Hard constraints
----------------
H1 teacher uniqueness    at most one UNIT (block or activity group) per
                         (teacher, day, period) — the union of teacher_ids =
                         primary + secondary + class_teachers. Activity groups
                         (blocks expanded from one multi-class activity, e.g.
                         ลูกเสือ over ม.1,ม.2) occupy the SAME slot and count
                         their shared supervisors ONCE.
H2 classroom uniqueness  at most one block per (classroom, day, period)
                         (second half of a double pair counts too).
H3 room uniqueness       at most one block per (room, day, period)
H4 completion            every block gets periods_per_week placements —
                         relaxed in Phase B (two-phase fallback, P3)
H5 grade_group anchor    band activities lock to one shared slot
                         (checkpoint #1 — kept; new blocks use activity_group)
H6 fixed slots           fixed_slots lists pin EVERY listed (day, period);
                         legacy fixed_day/fixed_period pin a pair-start
H7 unavailable           per-teacher unavailable_slots (Teacher_Constraints)
T4/T5 admin free slots   admin_role "discipline" → free at period 1 & last;
                         other admin roles → free at the last period
Lunch                    every teacher gets ≥1 free period inside the
                         configured lunch window each day (S1)
Load bounds              min_periods_per_week hard (soft in Phase B);
                         max_periods_per_week hard; max_periods_per_day hard;
                         no_first_period / no_last_period hard;
                         max_consecutive_teaching per-teacher cap
Assembly                 assembly_slots block every lesson at (day, period)
Day/time rules           subject_time_rules forbidden/allowed days +
                         morning/afternoon preference (soft|hard)

Soft constraints (off | soft | hard per schedule)
-------------------------------------------------
S1 workload balance   teacher daily load deviates from weekly mean (elastic)
S2 subject spacing    same subject ≤ once/day per classroom
S3 heavy morning      heavy subjects prefer pre-afternoon periods
Fatigue               no >max_consecutive_limit consecutive teaching
                      + isolated-gap penalty per teacher-day
Gap clustering        (deep/soft) minimize busy↔free fragmentation
AM/PM free            (mode) penalize thinly-used half-days

Two-phase solve (P3)
--------------------
Phase A solves with hard H4. On INFEASIBLE/timeout the model is rebuilt with
H4 relaxed (unplaced slots allowed) plus a lexicographic UNDER_WEIGHT penalty
that maximizes placed periods — the result is status ``PARTIAL`` with
``missing`` blocks instead of a bare INFEASIBLE.

``solve_day_timetable`` is a smaller single-day variant used by Variant Days.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from ortools.sat.python import cp_model

DAYS = 5        # จันทร์–ศุกร์ (config: SolverConfig.days supports 1–7)
PERIODS = 8     # periods per day (config: SolverConfig.periods, max 12)

# Objective weights — the early-slot tie-breaker uses weight 1 × (day·period
# index, max ~80), so every real rule weight stays ≥10 to dominate it.
W_HEAVY_MORNING = 10     # heavy subject in afternoon period
W_FATIGUE = 20           # exceeding consecutive-teaching limit
W_COMPACT = 30           # isolated mid-day teacher gaps
W_SUBJECT_SPACING = 30   # same subject twice in a day (classroom)
W_WORKLOAD_BALANCE = 10  # daily-load deviation from mean (S1)
W_GAP_CLUSTERING = 10    # busy↔free transitions (DEEP)
W_AMPM_FREE = 10         # thin half-day usage
W_SUBJECT_TIME = 20      # subject day/time-rule violations
W_MAX_WEEKLY = 10        # over max_periods_per_week
UNDER_WEIGHT = 100000    # Phase-B lexicographic: maximize placed slots first

CONSEC_LIMIT = 4         # no teacher should teach >4 consecutive periods


@dataclass
class BlockSpec:
    id: str
    teacher_ids: List[str]           # expanded: primary + secondary + class_teachers
    classroom_id: str
    subject_area: str
    periods_per_week: int
    is_double_period: bool = False
    fixed_day: Optional[int] = None   # 1..7, optional pre-lock (legacy single slot)
    fixed_period: Optional[int] = None
    # Multi-slot pins — [{"day": d, "period": p}] — every listed slot occupied.
    fixed_slots: List[dict] = field(default_factory=list)
    # Shared-activity lock: expanded per-classroom blocks of one activity
    # carry the same key → identical slots, supervisors counted once.
    activity_group: Optional[str] = None
    lab_periods: Optional[int] = None  # คาบแล็บ (metadata — room_id enforces usage)
    is_homeroom: bool = False
    grade_group: Optional[str] = None  # e.g. "lower_secondary" — activity lock band
    room_id: Optional[str] = None      # facility constraint (lab/computer_room)
    is_outdoor_pe: bool = False        # พละกลางแจ้ง — ห้ามคาบ 4–6 (แดดร้อน)
    is_heavy_subject: bool = False     # วิชาหนัก — ชอบช่วงเช้า


@dataclass
class SlotAssignment:
    block_id: str
    day: int    # 1..7
    period: int  # 1..12


@dataclass
class MissingBlock:
    """A block the solver could not fully place (Phase-B PARTIAL result)."""
    block_id: str
    subject_area: str
    periods_missing: int


@dataclass
class SolverResult:
    status: str  # OPTIMAL | FEASIBLE | PARTIAL | INFEASIBLE
    objective: float
    assignments: List[SlotAssignment]
    conflicts: List[str]
    missing: List[MissingBlock] = field(default_factory=list)
    note: Optional[str] = None


@dataclass
class SolverConfig:
    """Solver tunables — defaults keep the original M5/M6 behaviour."""
    days: int = DAYS
    periods: int = PERIODS
    # พละกลางแจ้ง heat window (0-based): pe_ban_start=3, pe_ban_end=6 → คาบ 4–6
    pe_ban_start: int = 3
    pe_ban_end: int = 6
    # วิชาหนัก morning cutoff (0-based): afternoon_start=4 → afternoon = คาบ 5+
    afternoon_start: int = 4
    max_consecutive_mode: str = "soft"    # off | soft | hard
    max_consecutive_limit: int = CONSEC_LIMIT
    heavy_morning_mode: str = "soft"
    # ── POC parity rule packs ──
    optimization_mode: str = "balanced"        # fast | balanced | deep
    workload_balance_mode: str = "soft"        # off | soft | hard (S1)
    subject_day_spacing_mode: str = "soft"     # off | soft | hard (S2)
    gap_clustering_mode: str = "off"           # off | soft | hard
    am_pm_free_mode: str = "off"               # off | soft | hard
    lunch_periods: List[int] = field(default_factory=list)   # 1-based
    assembly_slots: List[dict] = field(default_factory=list) # [{"day":1,"period":1}]
    subject_time_rules: List[dict] = field(default_factory=list)
    # {teacher_id: {unavailable_slots, admin_role, min/max_periods_per_week,
    #   max_periods_per_day, no_first_period, no_last_period,
    #   max_consecutive_teaching, spread_free_periods}}
    teacher_constraints: Dict[str, dict] = field(default_factory=dict)

    @classmethod
    def from_schedule(cls, schedule) -> "SolverConfig":
        """Map a TimetableSchedule ORM row → solver numbers.

        ``None`` (legacy mode) → defaults. pe_hot_periods is a 1-based list —
        converted to the 0-based half-open window. ``afternoon_start`` uses the
        lunch period when defined (afternoon = first period after lunch).
        getattr defaults keep older rows / test stubs working.
        """
        if schedule is None:
            return cls()
        periods = int(getattr(schedule, "periods_per_day", None) or PERIODS)
        pe_hot = getattr(schedule, "pe_hot_periods", None) or []
        lunch = [int(p) for p in (getattr(schedule, "lunch_periods", None) or [])]
        cfg = cls(
            days=int(getattr(schedule, "days_per_week", None) or DAYS),
            periods=periods,
            afternoon_start=min(lunch) if lunch else (periods // 2),
            max_consecutive_mode=getattr(schedule, "max_consecutive_mode", "soft") or "soft",
            max_consecutive_limit=int(getattr(schedule, "max_consecutive_limit", CONSEC_LIMIT) or CONSEC_LIMIT),
            heavy_morning_mode=getattr(schedule, "heavy_morning_mode", "soft") or "soft",
            optimization_mode=getattr(schedule, "optimization_mode", "balanced") or "balanced",
            workload_balance_mode=getattr(schedule, "workload_balance_mode", "soft") or "soft",
            subject_day_spacing_mode=getattr(schedule, "subject_day_spacing_mode", "soft") or "soft",
            gap_clustering_mode=getattr(schedule, "gap_clustering_mode", "off") or "off",
            am_pm_free_mode=getattr(schedule, "am_pm_free_mode", "off") or "off",
            lunch_periods=lunch,
            assembly_slots=list(getattr(schedule, "assembly_slots", None) or []),
            subject_time_rules=list(getattr(schedule, "subject_time_rules", None) or []),
            teacher_constraints=dict(getattr(schedule, "teacher_constraints", None) or {}),
        )
        if pe_hot:
            cfg.pe_ban_start = min(pe_hot) - 1
            cfg.pe_ban_end = max(pe_hot)
        return cfg


class TimetableSolver:
    """CP-SAT weekly timetable solver — two-phase (P3) + POC constraint packs."""

    def __init__(
        self,
        blocks: List[BlockSpec],
        time_limit_seconds: float = 30.0,
        config: Optional[SolverConfig] = None,
    ):
        self.blocks = blocks
        self.cfg = config or SolverConfig()
        self.days = self.cfg.days
        self.periods = self.cfg.periods
        self.time_limit = time_limit_seconds

    # ── model build ─────────────────────────────────────────────────────────
    def _build(self, relax: bool):
        """Build the CP-SAT model. ``relax=True`` = Phase B (H4 softened)."""
        model = cp_model.CpModel()
        days, periods = self.days, self.periods
        cfg = self.cfg

        x: Dict[Tuple[str, int, int], cp_model.IntVar] = {}
        y: Dict[Tuple[str, int, int], cp_model.IntVar] = {}
        for b in self.blocks:
            for d in range(days):
                for p in range(periods):
                    x[(b.id, d, p)] = model.NewBoolVar(f"x_{b.id}_{d}_{p}")
                    if b.is_double_period and p + 1 < periods:
                        y[(b.id, d, p)] = model.NewBoolVar(f"y_{b.id}_{d}_{p}")

        # y ↔ x linking — for doubles, x == y (x means "pair starts here").
        # x can never be 1 without a real pair start, and the last period of a
        # day can never start a pair.
        for b in self.blocks:
            if not b.is_double_period:
                continue
            for d in range(days):
                for p in range(periods - 1):
                    model.Add(x[(b.id, d, p)] == y[(b.id, d, p)])
                model.Add(x[(b.id, d, periods - 1)] == 0)

        # ── activity groups (P2 shared activities) ─────────────────────────
        groups: Dict[str, List[BlockSpec]] = {}
        for b in self.blocks:
            if b.activity_group:
                groups.setdefault(b.activity_group, []).append(b)
        grouped_ids = {b.id for members in groups.values() for b in members}

        # Same-slot equality for group members — identical placements.
        for members in groups.values():
            if len(members) < 2:
                continue
            first = members[0]
            for m in members[1:]:
                for d in range(days):
                    for p in range(periods):
                        model.Add(x[(m.id, d, p)] == x[(first.id, d, p)])
                        if (m.id, d, p) in y and (first.id, d, p) in y:
                            model.Add(y[(m.id, d, p)] == y[(first.id, d, p)])

        # ── grade_group anchor (legacy checkpoint #1) ───────────────────────
        anchors: Dict[str, Dict[Tuple[int, int], cp_model.IntVar]] = {}
        for b in self.blocks:
            if not b.grade_group:
                continue
            anchors.setdefault(b.grade_group, {})
            for d in range(days):
                for p in range(periods):
                    avar = anchors[b.grade_group].setdefault(
                        (d, p), model.NewBoolVar(f"anchor_{b.grade_group}_{d}_{p}")
                    )
                    model.Add(x[(b.id, d, p)] <= avar)
        anchor_under: Dict[str, cp_model.IntVar] = {}
        for g, slots in anchors.items():
            if relax:
                u = model.NewIntVar(0, 1, f"anchor_under_{g}")
                model.Add(sum(slots.values()) + u == 1)
                anchor_under[g] = u
            else:
                model.Add(sum(slots.values()) == 1)

        # ── H4 completion (relaxed in Phase B) ──────────────────────────────
        under: Dict[str, cp_model.IntVar] = {}
        for b in self.blocks:
            if b.is_double_period:
                pairs = b.periods_per_week // 2
                expr = sum(y[(b.id, d, p)] for d in range(days) for p in range(periods - 1))
                if relax:
                    u = model.NewIntVar(0, pairs, f"under_{b.id}")
                    model.Add(expr + u == pairs)
                    under[b.id] = u
                else:
                    model.Add(expr == pairs)
            else:
                expr = sum(x[(b.id, d, p)] for d in range(days) for p in range(periods))
                if relax:
                    u = model.NewIntVar(0, b.periods_per_week, f"under_{b.id}")
                    model.Add(expr + u == b.periods_per_week)
                    under[b.id] = u
                else:
                    model.Add(expr == b.periods_per_week)

        # ── occupancy helpers (second half of a double pair counts) ────────
        by_id = {b.id: b for b in self.blocks}

        def block_occupies(b: BlockSpec, d: int, p: int) -> List[cp_model.IntVar]:
            """Vars that mean block b occupies slot (d,p) — start or second half."""
            if not b.is_double_period:
                return [x[(b.id, d, p)]]
            occ = []
            if (b.id, d, p) in y:
                occ.append(x[(b.id, d, p)])  # pair starting here (x == y)
            if p - 1 >= 0 and (b.id, d, p - 1) in y:
                occ.append(y[(b.id, d, p - 1)])  # second half of a pair
            return occ

        # ── H1 teacher uniqueness on UNITS (block or activity group) ───────
        teachers: Dict[str, List[Tuple[str, Optional[str]]]] = {}
        for b in self.blocks:
            for t in b.teacher_ids:
                teachers.setdefault(t, []).append((b.id, b.activity_group))

        # Occupied pins per block — a double-period start covers the next slot.
        pinned_occ: Dict[str, set] = {}
        for b in self.blocks:
            pins = {
                (int(s.get("day", 0)), int(s.get("period", 0)))
                for s in (b.fixed_slots or [])
            }
            if not pins and b.fixed_day is not None and b.fixed_period is not None:
                pins.add((int(b.fixed_day), int(b.fixed_period)))
            if b.is_double_period:
                pins = pins | {(d1, p1 + 1) for d1, p1 in pins}
            pinned_occ[b.id] = pins

        # Real-file case: one teacher may be listed as supervisor of several
        # activity groups pinned to the SAME slot (e.g. บูรณาการ + อาชีพ).
        # They are physically shared supervision — count busy once and report
        # a warning instead of hard-failing the whole timetable.
        shared_supervision: List[str] = []

        busy: Dict[Tuple[str, int, int], cp_model.IntVar] = {}
        for t, pairs in teachers.items():
            # group → representative member bound to this teacher
            rep_for_group: Dict[str, str] = {}
            unit_blocks: List[str] = []
            for bid, gkey in pairs:
                if gkey:
                    rep_for_group.setdefault(gkey, bid)
                else:
                    unit_blocks.append(bid)
            units = unit_blocks + list(rep_for_group.values())
            group_reps = set(rep_for_group.values())
            for d in range(days):
                for p in range(periods):
                    slot = (d + 1, p + 1)
                    pinned_units = [u for u in units if slot in pinned_occ[u]]
                    # Only advisory group blocks merge — colliding pins on
                    # regular class blocks stay a real conflict (sum <= 1).
                    if len(pinned_units) > 1 and all(
                        u in group_reps for u in pinned_units
                    ):
                        shared_supervision.append(
                            f"ครู {t} ถูกระบุคุมกิจกรรมพร้อมกัน "
                            f"{len(pinned_units)} กลุ่ม วันที่ {d + 1} คาบ {p + 1} "
                            f"(นับภาระครั้งเดียว — ตรวจสอบไฟล์คาบพิเศษ)"
                        )
                        use_units = [u for u in units if u not in pinned_units]
                        use_units.append(pinned_units[0])
                    else:
                        use_units = units
                    terms = []
                    for bid in use_units:
                        terms.extend(block_occupies(by_id[bid], d, p))
                    bv = model.NewBoolVar(f"busy_{t}_{d}_{p}")
                    model.Add(sum(terms) <= 1)
                    model.Add(bv == sum(terms))
                    busy[(t, d, p)] = bv

        # ── H2 classroom uniqueness (pairs count on both slots) ────────────
        classes: Dict[str, List[BlockSpec]] = {}
        for b in self.blocks:
            classes.setdefault(b.classroom_id, []).append(b)
        class_busy: Dict[Tuple[str, int, int], cp_model.IntVar] = {}
        for c, blks in classes.items():
            for d in range(days):
                for p in range(periods):
                    terms = []
                    for bb in blks:
                        terms.extend(block_occupies(bb, d, p))
                    cv = model.NewBoolVar(f"cuse_{c}_{d}_{p}")
                    model.Add(sum(terms) <= 1)
                    model.Add(cv == sum(terms))
                    class_busy[(c, d, p)] = cv

        # ── H3 room uniqueness ──────────────────────────────────────────────
        rooms: Dict[str, List[BlockSpec]] = {}
        for b in self.blocks:
            if b.room_id:
                rooms.setdefault(b.room_id, []).append(b)
        for r, blks in rooms.items():
            for d in range(days):
                for p in range(periods):
                    terms = []
                    for bb in blks:
                        terms.extend(block_occupies(bb, d, p))
                    model.Add(sum(terms) <= 1)

        # ── H6 fixed slots ─────────────────────────────────────────────────
        for b in self.blocks:
            pinned: List[Tuple[int, int]] = []
            for s in (b.fixed_slots or []):
                pinned.append((int(s.get("day", 0)), int(s.get("period", 0))))
            if not pinned and b.fixed_day is not None and b.fixed_period is not None:
                pinned.append((b.fixed_day, b.fixed_period))
            for day1, period1 in pinned:
                if not (1 <= day1 <= days and 1 <= period1 <= periods):
                    continue
                d0, p0 = day1 - 1, period1 - 1
                occ = block_occupies(b, d0, p0)
                if len(occ) == 1:
                    model.Add(occ[0] == 1)
                else:
                    model.Add(sum(occ) == 1)  # pinned slot covered by the pair

        # ── assembly slots — no lessons at all ──────────────────────────────
        # An explicit pin wins the ban: a fixed slot is authoritative user data
        # (real file pins activities over template lunch/assembly windows).
        for s in cfg.assembly_slots:
            day1, period1 = int(s.get("day", 0)), int(s.get("period", 0))
            if not (1 <= day1 <= days and 1 <= period1 <= periods):
                continue
            d0, p0 = day1 - 1, period1 - 1
            for b in self.blocks:
                if (day1, period1) in pinned_occ.get(b.id, ()):
                    continue
                for var in block_occupies(b, d0, p0):
                    model.Add(var == 0)

        # ── พละกลางแจ้ง heat window (a pair covering a banned slot counts) ──
        for b in self.blocks:
            if b.is_outdoor_pe:
                for d in range(days):
                    for p in range(cfg.pe_ban_start, min(cfg.pe_ban_end, periods)):
                        for var in block_occupies(b, d, p):
                            model.Add(var == 0)

        # ── H7 + teacher_constraints (POC Teacher_Constraints) ──────────────
        def _tcons(tid: str) -> dict:
            return cfg.teacher_constraints.get(tid, {}) or {}

        for t in teachers:
            tc = _tcons(t)
            for s in (tc.get("unavailable_slots") or []):
                day1, period1 = int(s.get("day", 0)), int(s.get("period", 0))
                if 1 <= day1 <= days and 1 <= period1 <= periods:
                    model.Add(busy[(t, day1 - 1, period1 - 1)] == 0)
            role = str(tc.get("admin_role") or "").lower()
            if role == "discipline":
                for d in range(days):
                    model.Add(busy[(t, d, 0)] == 0)
                    model.Add(busy[(t, d, periods - 1)] == 0)
            elif role in ("finance", "admin", "administrative", "management"):
                for d in range(days):
                    model.Add(busy[(t, d, periods - 1)] == 0)
            if tc.get("no_first_period"):
                for d in range(days):
                    model.Add(busy[(t, d, 0)] == 0)
            if tc.get("no_last_period"):
                for d in range(days):
                    model.Add(busy[(t, d, periods - 1)] == 0)
            mpd = tc.get("max_periods_per_day")
            if mpd:
                for d in range(days):
                    model.Add(sum(busy[(t, d, p)] for p in range(periods)) <= int(mpd))
            mxw = tc.get("max_periods_per_week")
            if mxw:
                model.Add(
                    sum(busy[(t, d, p)] for d in range(days) for p in range(periods))
                    <= int(mxw)
                )
            tcl = tc.get("max_consecutive_teaching")
            if tcl and int(tcl) <= periods:
                tcl = int(tcl)
                for d in range(days):
                    for p in range(periods - tcl + 1):
                        model.Add(
                            sum(busy[(t, d, p + k)] for k in range(tcl)) <= tcl - 1
                        )

        # ── S1 lunch guarantee — ≥1 free period in the window per day ───────
        lunch_idx = [p - 1 for p in cfg.lunch_periods if 1 <= p <= periods]
        if lunch_idx and len(lunch_idx) > 1:
            for t in teachers:
                for d in range(days):
                    model.Add(sum(busy[(t, d, p)] for p in lunch_idx) <= len(lunch_idx) - 1)
        elif len(lunch_idx) == 1:
            # single lunch slot → nobody teaches then. Ban per-block occupancy
            # (equivalent) so an explicit pin can still override the window.
            p0 = lunch_idx[0]
            for b in self.blocks:
                for d in range(days):
                    if (d + 1, p0 + 1) in pinned_occ.get(b.id, ()):
                        continue
                    for var in block_occupies(b, d, p0):
                        model.Add(var == 0)

        # ── penalties ───────────────────────────────────────────────────────
        penalties = []

        # early-slot tie-breaker: among equal-quality solutions prefer filling
        # Monday period 1 onward (weight 1 ≪ every real rule weight)
        for b in self.blocks:
            for d in range(days):
                for p in range(periods):
                    penalties.append((d * periods + p) * x[(b.id, d, p)])

        # heavy-subject morning preference
        if cfg.heavy_morning_mode != "off":
            for b in self.blocks:
                if not b.is_heavy_subject:
                    continue
                for d in range(days):
                    for p in range(cfg.afternoon_start, periods):
                        if cfg.heavy_morning_mode == "hard":
                            model.Add(x[(b.id, d, p)] == 0)
                        else:
                            penalties.append(W_HEAVY_MORNING * x[(b.id, d, p)])

        # consecutive-teaching fatigue + isolated-gap compactness
        # (limit = "never N periods in a row" → any window of `limit` slots
        # holds at most limit-1 busy periods)
        if cfg.max_consecutive_mode != "off":
            limit = cfg.max_consecutive_limit
            for t in teachers:
                for d in range(days):
                    for p in range(periods - limit + 1):
                        window = [busy[(t, d, p + k)] for k in range(limit)]
                        if cfg.max_consecutive_mode == "hard":
                            model.Add(sum(window) <= limit - 1)
                        else:
                            over = model.NewBoolVar(f"over_{t}_{d}_{p}")
                            model.Add(sum(window) <= limit - 1 + over)
                            penalties.append(W_FATIGUE * over)
                    # isolated-gap penalty (midday)
                    for p in range(1, periods - 1):
                        gap = model.NewBoolVar(f"gap_{t}_{d}_{p}")
                        model.AddBoolAnd(
                            [busy[(t, d, p - 1)], busy[(t, d, p + 1)],
                             busy[(t, d, p)].Not()]
                        ).OnlyEnforceIf(gap)
                        model.AddBoolOr(
                            [busy[(t, d, p - 1)].Not(), busy[(t, d, p + 1)].Not(),
                             busy[(t, d, p)]]
                        ).OnlyEnforceIf(gap.Not())
                        penalties.append(W_COMPACT * gap)

        # same-subject day spacing (S2)
        if cfg.subject_day_spacing_mode != "off":
            subject_pairs: Dict[Tuple[str, str, int], List[cp_model.IntVar]] = {}
            for b in self.blocks:
                for d in range(days):
                    for p in range(periods):
                        subject_pairs.setdefault(
                            (b.classroom_id, b.subject_area, d), []
                        ).append(x[(b.id, d, p)])
            for key, vars_ in subject_pairs.items():
                if len(vars_) <= periods:
                    if cfg.subject_day_spacing_mode == "hard":
                        model.Add(sum(vars_) <= 1)
                    else:
                        over = model.NewIntVar(0, periods, f"subj_{key[0]}_{key[1]}_{key[2]}")
                        model.Add(over >= sum(vars_) - 1)
                        penalties.append(W_SUBJECT_SPACING * over)

        # workload balance — |daily_load - weekly_mean| per teacher-day (S1)
        balance_teachers = set()
        if cfg.workload_balance_mode != "off":
            balance_teachers = set(teachers.keys())
        for t in teachers:
            if _tcons(t).get("spread_free_periods"):
                balance_teachers.add(t)
        if balance_teachers:
            for t in balance_teachers:
                weekly = sum(
                    busy[(t, d, p)] for d in range(days) for p in range(periods)
                )
                for d in range(days):
                    daily = sum(busy[(t, d, p)] for p in range(periods))
                    dev = model.NewIntVar(0, periods * days, f"wdev_{t}_{d}")
                    model.Add(dev >= daily * days - weekly)
                    model.Add(dev >= weekly - daily * days)
                    if cfg.workload_balance_mode == "hard":
                        model.Add(dev <= 0)
                    else:
                        penalties.append(W_WORKLOAD_BALANCE * dev)

        # gap clustering — busy↔free transitions (DEEP / soft)
        if cfg.gap_clustering_mode != "off" or cfg.optimization_mode == "deep":
            for t in teachers:
                for d in range(days):
                    for p in range(periods - 1):
                        diff = model.NewBoolVar(f"trans_{t}_{d}_{p}")
                        model.Add(diff >= busy[(t, d, p)] - busy[(t, d, p + 1)])
                        model.Add(diff >= busy[(t, d, p + 1)] - busy[(t, d, p)])
                        if cfg.gap_clustering_mode == "hard":
                            model.Add(diff == 0)
                        else:
                            penalties.append(W_GAP_CLUSTERING * diff)

        # AM/PM free — penalize thin half-days
        if cfg.am_pm_free_mode != "off":
            mid = max(1, periods // 2)
            for t in teachers:
                for d in range(days):
                    halves = (
                        sum(busy[(t, d, p)] for p in range(mid)),
                        sum(busy[(t, d, p)] for p in range(mid, periods)),
                    )
                    for hi, half in enumerate(halves):
                        has = model.NewBoolVar(f"has_{t}_{d}_{hi}")
                        thin = model.NewBoolVar(f"thin_{t}_{d}_{hi}")
                        sparse = model.NewBoolVar(f"sparse_{t}_{d}_{hi}")
                        model.Add(half >= 1).OnlyEnforceIf(has)
                        model.Add(half == 0).OnlyEnforceIf(has.Not())
                        model.Add(half <= 2).OnlyEnforceIf(thin)
                        model.Add(half >= 3).OnlyEnforceIf(thin.Not())
                        model.AddMultiplicationEquality(sparse, [has, thin])
                        if cfg.am_pm_free_mode == "hard":
                            model.Add(sparse == 0)
                        else:
                            penalties.append(W_AMPM_FREE * sparse)

        # subject day/time rules
        for rule in cfg.subject_time_rules:
            if not isinstance(rule, dict):
                continue
            subj = str(rule.get("subject_area") or "").strip().lower()
            if not subj:
                continue
            mode = str(rule.get("mode") or "soft")
            matched = [b for b in self.blocks if b.subject_area.strip().lower() == subj]
            if not matched:
                continue
            for b in matched:
                for d in range(days):
                    day1 = d + 1
                    if day1 in (rule.get("forbidden_days") or []):
                        for p in range(periods):
                            for var in block_occupies(b, d, p):
                                model.Add(var == 0)
                    elif rule.get("allowed_days") and day1 not in rule["allowed_days"]:
                        for p in range(periods):
                            if mode == "hard":
                                for var in block_occupies(b, d, p):
                                    model.Add(var == 0)
                            else:
                                penalties.append(W_SUBJECT_TIME * x[(b.id, d, p)])
                pref = str(rule.get("preferred_time") or "").lower()
                if pref in ("morning", "afternoon"):
                    for d in range(days):
                        rng = (
                            range(cfg.afternoon_start, periods)
                            if pref == "morning"
                            else range(0, min(cfg.afternoon_start, periods))
                        )
                        for p in rng:
                            if mode == "hard":
                                model.Add(x[(b.id, d, p)] == 0)
                            else:
                                penalties.append(W_SUBJECT_TIME * x[(b.id, d, p)])

        # min weekly load — hard in Phase A, soft in Phase B (P3 safety)
        for t in teachers:
            tc = _tcons(t)
            mn = tc.get("min_periods_per_week")
            if mn:
                weekly = sum(
                    busy[(t, d, p)] for d in range(days) for p in range(periods)
                )
                if relax:
                    short = model.NewIntVar(0, int(mn), f"minshort_{t}")
                    model.Add(weekly + short >= int(mn))
                    penalties.append(UNDER_WEIGHT // 10 * short)
                else:
                    model.Add(weekly >= int(mn))

        # Phase-B lexicographic: place as many periods as possible first.
        if relax:
            for u in under.values():
                penalties.append(UNDER_WEIGHT * u)
            for u in anchor_under.values():
                penalties.append(UNDER_WEIGHT * u)

        model.Minimize(sum(penalties) if penalties else 0)
        return model, x, y, under, shared_supervision

    # ── solve ────────────────────────────────────────────────────────────────
    def _solve_model(self, model, x, y, under) -> Tuple[cp_model.CpSolver, str]:
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = self.time_limit
        solver.parameters.num_search_workers = 8
        if self.cfg.optimization_mode == "fast":
            # FAST mode — stop at the first feasible solution.
            class _StopAfterFirst(cp_model.CpSolverSolutionCallback):
                def on_solution_callback(self):
                    self.StopSearch()
            cb = _StopAfterFirst()
            status = solver.Solve(model, cb)
        else:
            status = solver.Solve(model)
        return solver, status

    def _collect(
        self, solver: cp_model.CpSolver, x, y, under, relax: bool
    ) -> Tuple[List[SlotAssignment], List[MissingBlock]]:
        assignments: List[SlotAssignment] = []
        by_id = {b.id: b for b in self.blocks}
        for b in self.blocks:
            for d in range(self.days):
                for p in range(self.periods):
                    if solver.Value(x[(b.id, d, p)]) == 1:
                        assignments.append(SlotAssignment(b.id, d + 1, p + 1))
                        if b.is_double_period and solver.Value(y[(b.id, d, p)]) == 1:
                            assignments.append(SlotAssignment(b.id, d + 1, p + 2))
        missing: List[MissingBlock] = []
        if relax:
            placed: Dict[str, int] = {}
            for a in assignments:
                placed[a.block_id] = placed.get(a.block_id, 0) + 1
            for b in self.blocks:
                gap = b.periods_per_week - placed.get(b.id, 0)
                if gap > 0:
                    missing.append(MissingBlock(b.id, b.subject_area, gap))
        return assignments, missing

    def solve(self) -> SolverResult:
        """Phase A (hard H4) → Phase B (relaxed H4 + UNDER_WEIGHT) — P3."""
        model, x, y, under, warnings = self._build(relax=False)
        solver, status = self._solve_model(model, x, y, under)
        name = solver.StatusName(status)

        if name in ("OPTIMAL", "FEASIBLE"):
            assignments, _ = self._collect(solver, x, y, under, relax=False)
            return SolverResult(
                status=name,
                objective=solver.ObjectiveValue(),
                assignments=assignments,
                conflicts=warnings,
            )

        # ── Phase B — soften H4, return a useful partial timetable ──────────
        model2, x2, y2, under2, _ = self._build(relax=True)
        solver2, status2 = self._solve_model(model2, x2, y2, under2)
        name2 = solver2.StatusName(status2)
        if name2 in ("OPTIMAL", "FEASIBLE"):
            assignments, missing = self._collect(solver2, x2, y2, under2, relax=True)
            placed = len(assignments)
            required = sum(b.periods_per_week for b in self.blocks)
            if missing:
                return SolverResult(
                    status="PARTIAL",
                    objective=solver2.ObjectiveValue(),
                    assignments=assignments,
                    conflicts=warnings + [
                        f"จัดได้ {placed}/{required} คาบ — มี {len(missing)} บล็อกที่จัดไม่ครบ"
                    ],
                    missing=missing,
                    note=f"จัดได้ {placed}/{required} คาบ — ดูรายการที่ขาดใน missing_blocks",
                )
            return SolverResult(
                status=name2,
                objective=solver2.ObjectiveValue(),
                assignments=assignments,
                conflicts=warnings,
            )

        return SolverResult(
            status="INFEASIBLE",
            objective=0.0,
            assignments=[],
            conflicts=[
                f"จัดตารางไม่สำเร็จ ({name}): ตรวจสอบคาบตรึง/ข้อจำกัดครู "
                f"หรือลดภาระงานแล้วลองใหม่"
            ],
        )


# ── single-day solver (Variant Days) ─────────────────────────────────────────

def solve_day_timetable(
    day: int,
    blocks: List[BlockSpec],
    pinned: Optional[Dict[str, int]] = None,
    excluded: Optional[List[str]] = None,
    occurrences: Optional[Dict[str, int]] = None,
    config: Optional[SolverConfig] = None,
    time_limit_seconds: float = 10.0,
) -> SolverResult:
    """Solve a single variant day — pins keep their slot, CUT blocks drop out,
    remaining occurrences are placed in free periods (master untouched)."""
    cfg = config or SolverConfig()
    periods = cfg.periods
    model = cp_model.CpModel()
    pinned = pinned or {}
    excluded = excluded or []
    occurrences = occurrences or {}
    # When an occurrence map is supplied, blocks absent from it have zero
    # slots on this weekday — they must not be forced into the day grid
    # (otherwise a full-week block list overflows one day → INFEASIBLE).
    included = [
        b for b in blocks
        if b.id not in excluded and (not occurrences or occurrences.get(b.id, 0) > 0)
    ]

    x: Dict[Tuple[str, int], cp_model.IntVar] = {}
    yv: Dict[Tuple[str, int], cp_model.IntVar] = {}
    for b in included:
        for p in range(periods):
            x[(b.id, p)] = model.NewBoolVar(f"dx_{b.id}_{p}")
            if b.is_double_period and p + 1 < periods:
                yv[(b.id, p)] = model.NewBoolVar(f"dy_{b.id}_{p}")
        n = occurrences.get(b.id, 1)
        if b.is_double_period:
            # occurrences is already pair-counted by variant_blocks_for_day
            model.Add(sum(yv[(b.id, p)] for p in range(periods - 1)) == n)
        else:
            model.Add(sum(x[(b.id, p)] for p in range(periods)) == n)

    # pin
    for bid, period1 in pinned.items():
        if bid not in {b.id for b in included}:
            continue
        p0 = period1 - 1
        if not (0 <= p0 < periods):
            continue
        model.Add(x[(bid, p0)] == 1)

    # y ↔ x — for doubles x == y (pair starts here); last period never starts.
    for b in included:
        if not b.is_double_period:
            continue
        for p in range(periods - 1):
            model.Add(x[(b.id, p)] == yv[(b.id, p)])
        model.Add(x[(b.id, periods - 1)] == 0)

    # teacher + classroom + room uniqueness (double pairs count both slots)
    def _occ(b: BlockSpec, p: int):
        if not b.is_double_period:
            return [x[(b.id, p)]]
        occ = []
        if (b.id, p) in yv:
            occ.append(x[(b.id, p)])  # x == y for doubles
        if p - 1 >= 0 and (b.id, p - 1) in yv:
            occ.append(yv[(b.id, p - 1)])
        return occ

    # Activity-group members co-locate: a joint band activity (ลูกเสือ/…)
    # expanded across N classrooms must occupy the SAME slots, supervised
    # once — mirror the week solver's rep merge. Pick the first member as
    # rep and bind every other member's slot vars to it.
    groups: Dict[str, List[BlockSpec]] = {}
    for b in included:
        if b.activity_group:
            groups.setdefault(b.activity_group, []).append(b)
    rep_of: Dict[str, str] = {}
    for key, members in groups.items():
        if len(members) < 2:
            continue
        rep = members[0]
        for m in members[1:]:
            rep_of[m.id] = rep.id
            for p in range(periods):
                model.Add(x[(m.id, p)] == x[(rep.id, p)])
            if m.is_double_period and rep.is_double_period:
                for p in range(periods - 1):
                    model.Add(yv[(m.id, p)] == yv[(rep.id, p)])

    by_id = {b.id: b for b in included}
    teachers: Dict[str, List[BlockSpec]] = {}
    classes: Dict[str, List[BlockSpec]] = {}
    rooms: Dict[str, List[BlockSpec]] = {}
    for b in included:
        # Teacher/room uniqueness counts a group once (shared supervision);
        # classroom uniqueness stays per-member (each class occupies its room).
        eff_b = by_id[rep_of.get(b.id, b.id)]
        for t in b.teacher_ids:
            teachers.setdefault(t, [])
            if eff_b not in teachers[t]:
                teachers[t].append(eff_b)
        classes.setdefault(b.classroom_id, []).append(b)
        if b.room_id:
            rooms.setdefault(b.room_id, []).append(eff_b)
    for t, blks in teachers.items():
        for p in range(periods):
            terms = []
            for bb in blks:
                terms.extend(_occ(bb, p))
            model.Add(sum(terms) <= 1)
    for c, blks in classes.items():
        for p in range(periods):
            terms = []
            for bb in blks:
                terms.extend(_occ(bb, p))
            model.Add(sum(terms) <= 1)
    for r, blks in rooms.items():
        for p in range(periods):
            terms = []
            for bb in blks:
                terms.extend(_occ(bb, p))
            model.Add(sum(terms) <= 1)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit_seconds
    status = solver.Solve(model)
    name = solver.StatusName(status)
    if name not in ("OPTIMAL", "FEASIBLE"):
        return SolverResult(
            status="INFEASIBLE",
            objective=0.0,
            assignments=[],
            conflicts=[f"Day solver could not place blocks ({name})."],
        )

    assignments: List[SlotAssignment] = []
    for b in included:
        for p in range(periods):
            if solver.Value(x[(b.id, p)]) == 1:
                assignments.append(SlotAssignment(b.id, day, p + 1))
                if b.is_double_period and solver.Value(yv[(b.id, p)]) == 1:
                    assignments.append(SlotAssignment(b.id, day, p + 2))
    return SolverResult(
        status=name,
        objective=solver.ObjectiveValue(),
        assignments=assignments,
        conflicts=[],
    )
