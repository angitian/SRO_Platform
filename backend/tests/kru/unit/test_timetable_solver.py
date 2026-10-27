"""
Timetable solver unit tests (M5/M6 — PLAN_V2_MVP_BUILD.md).

Engineering checkpoint #1: N-teacher grade_group blocks lock ALL bound
teachers into the same single slot with workload 1 period/week each.
"""
import pytest

from plugins.kru.timetable.preflight import run_preflight
from plugins.kru.timetable.solver import (
    DAYS,
    PERIODS,
    BlockSpec,
    SolverConfig,
    TimetableSolver,
    solve_day_timetable,
)


def test_small_set_solves_optimal():
    blocks = [
        BlockSpec(id="b1", teacher_ids=["t1"], classroom_id="c1", subject_area="math", periods_per_week=4),
        BlockSpec(id="b2", teacher_ids=["t2"], classroom_id="c1", subject_area="eng", periods_per_week=3),
        BlockSpec(id="b3", teacher_ids=["t1"], classroom_id="c2", subject_area="math", periods_per_week=3),
        BlockSpec(id="b4", teacher_ids=["t3"], classroom_id="c2", subject_area="sci", periods_per_week=4),
        BlockSpec(id="b5", teacher_ids=["t3"], classroom_id="c1", subject_area="pe", periods_per_week=2),
    ]
    result = TimetableSolver(blocks, time_limit_seconds=10).solve()
    assert result.status in ("OPTIMAL", "FEASIBLE")
    assert len(result.assignments) == 16  # 4+3+3+4+2
    _assert_no_double_booking(blocks, result.assignments)


def test_grade_group_n_teacher_locked_to_single_slot():
    """Checkpoint #1: 2 teachers share a homeroom block → 1 slot only."""
    blocks = [
        BlockSpec(id="a", teacher_ids=["t1"], classroom_id="c1", subject_area="math", periods_per_week=4),
        BlockSpec(id="b", teacher_ids=["t1"], classroom_id="c2", subject_area="math", periods_per_week=4),
        BlockSpec(id="g", teacher_ids=["t2", "t3"], classroom_id="c3", subject_area="homeroom",
                  periods_per_week=1, is_homeroom=True, grade_group="lower_secondary"),
    ]
    result = TimetableSolver(blocks, time_limit_seconds=10).solve()
    assert result.status in ("OPTIMAL", "FEASIBLE")
    g_slots = [(a.day, a.period) for a in result.assignments if a.block_id == "g"]
    assert len(g_slots) == 1, f"grade_group block must occupy exactly 1 slot: {g_slots}"
    _assert_no_double_booking(blocks, result.assignments)


def test_grade_group_all_blocks_same_slot():
    """All blocks of the same band share the anchor slot."""
    blocks = [
        BlockSpec(id="g1", teacher_ids=["t1"], classroom_id="c1", subject_area="scout",
                  periods_per_week=1, grade_group="lower_secondary"),
        BlockSpec(id="g2", teacher_ids=["t2"], classroom_id="c2", subject_area="scout",
                  periods_per_week=1, grade_group="lower_secondary"),
        BlockSpec(id="g3", teacher_ids=["t3"], classroom_id="c3", subject_area="club",
                  periods_per_week=1, grade_group="lower_secondary"),
        BlockSpec(id="x", teacher_ids=["t4"], classroom_id="c4", subject_area="math", periods_per_week=4),
    ]
    result = TimetableSolver(blocks, time_limit_seconds=10).solve()
    assert result.status in ("OPTIMAL", "FEASIBLE")
    slots = {a.block_id: (a.day, a.period) for a in result.assignments}
    assert slots["g1"] == slots["g2"] == slots["g3"], f"band must share one slot: {slots}"
    _assert_no_double_booking(blocks, result.assignments)


def test_teacher_double_booking_reports_partial():
    """One teacher, 45 periods → capacity 40 → P3 two-phase: PARTIAL + missing."""
    blocks = [
        BlockSpec(id=f"b{i}", teacher_ids=["t1"], classroom_id=f"c{i % 5}", subject_area="x",
                  periods_per_week=9)
        for i in range(5)
    ]
    result = TimetableSolver(blocks, time_limit_seconds=5).solve()
    assert result.status == "PARTIAL"
    assert sum(m.periods_missing for m in result.missing) == 5
    assert len(result.assignments) == 40


def test_fixed_slot_respected():
    blocks = [
        BlockSpec(id="b1", teacher_ids=["t1"], classroom_id="c1", subject_area="math",
                  periods_per_week=3, fixed_day=1, fixed_period=1),
    ]
    result = TimetableSolver(blocks, time_limit_seconds=10).solve()
    assert result.status in ("OPTIMAL", "FEASIBLE")
    assert (1, 1) in [(a.day, a.period) for a in result.assignments]


def test_preflight_catches_grade_group_overflow():
    """grade_group blocks must be exactly 1 period/week."""
    report = run_preflight([
        BlockSpec(id="g", teacher_ids=["t1"], classroom_id="c1", subject_area="scout",
                  periods_per_week=2, grade_group="lower_secondary"),
    ])
    assert not report.ok
    assert any("1 คาบต่อบล็อก" in e for e in report.errors)


def test_preflight_catches_fixed_collision():
    report = run_preflight([
        BlockSpec(id="a", teacher_ids=["t1"], classroom_id="c1", subject_area="x",
                  periods_per_week=2, fixed_day=3, fixed_period=4),
        BlockSpec(id="b", teacher_ids=["t1"], classroom_id="c2", subject_area="y",
                  periods_per_week=2, fixed_day=3, fixed_period=4),
    ])
    assert not report.ok
    assert any("คาบตรึงชนกัน" in e for e in report.errors)


def _assert_no_double_booking(blocks, assignments):
    from collections import defaultdict

    teacher_slots = defaultdict(int)
    class_slots = defaultdict(int)
    by_id = {b.id: b for b in blocks}
    for a in assignments:
        b = by_id[a.block_id]
        key = (a.day, a.period)
        for t in b.teacher_ids:
            assert teacher_slots[(t, key)] == 0, f"teacher {t} double-booked at {key}"
            teacher_slots[(t, key)] += 1
        assert class_slots[(b.classroom_id, key)] == 0, f"class {b.classroom_id} double-booked at {key}"
        class_slots[(b.classroom_id, key)] += 1


# ── SRO_Timetable/logic.md constraints ───────────────────────────────────────

def test_outdoor_pe_never_in_periods_4_6():
    """logic.md §2.3 — พละกลางแจ้ง ห้ามคาบ 4–6 (แดดร้อน 11:00–13:30)."""
    blocks = [
        BlockSpec(id="pe1", teacher_ids=["t1"], classroom_id="c1", subject_area="pe",
                  periods_per_week=5, is_outdoor_pe=True),
        BlockSpec(id="pe2", teacher_ids=["t2"], classroom_id="c2", subject_area="pe",
                  periods_per_week=5, is_outdoor_pe=True),
    ]
    result = TimetableSolver(blocks, time_limit_seconds=10).solve()
    assert result.status in ("OPTIMAL", "FEASIBLE")
    for a in result.assignments:
        assert a.period not in (4, 5, 6), f"outdoor PE placed in heat window: {a}"


def test_room_uniqueness():
    """Two blocks sharing a lab never land on the same (day, period)."""
    blocks = [
        BlockSpec(id="b1", teacher_ids=["t1"], classroom_id="c1", subject_area="chem",
                  periods_per_week=4, room_id="lab1"),
        BlockSpec(id="b2", teacher_ids=["t2"], classroom_id="c2", subject_area="bio",
                  periods_per_week=4, room_id="lab1"),
    ]
    result = TimetableSolver(blocks, time_limit_seconds=10).solve()
    assert result.status in ("OPTIMAL", "FEASIBLE")
    by_id = {b.id: b for b in blocks}
    seen = {}
    for a in result.assignments:
        b = by_id[a.block_id]
        key = (a.day, a.period)
        assert seen.get(key, b.room_id) == b.room_id, f"room lab1 double-booked at {key}"
        seen[key] = b.room_id


def test_preflight_catches_outdoor_pe_overflow():
    """25 usable slots max (คาบ 4–6 banned on 5 days)."""
    report = run_preflight([
        BlockSpec(id="pe", teacher_ids=["t1"], classroom_id="c1", subject_area="pe",
                  periods_per_week=26, is_outdoor_pe=True),
    ])
    assert not report.ok
    assert any("พละกลางแจ้ง" in e for e in report.errors)


def test_preflight_catches_room_fixed_collision():
    report = run_preflight([
        BlockSpec(id="a", teacher_ids=["t1"], classroom_id="c1", subject_area="x",
                  periods_per_week=2, fixed_day=2, fixed_period=3, room_id="r1"),
        BlockSpec(id="b", teacher_ids=["t2"], classroom_id="c2", subject_area="y",
                  periods_per_week=2, fixed_day=2, fixed_period=3, room_id="r1"),
    ])
    assert not report.ok
    assert any("r1" in e for e in report.errors)


# ── day solver (variant schedules) ───────────────────────────────────────────

def _day_blocks():
    return [
        BlockSpec(id="m", teacher_ids=["t1"], classroom_id="c1", subject_area="math",
                  periods_per_week=5, is_heavy_subject=True),
        BlockSpec(id="e", teacher_ids=["t2"], classroom_id="c1", subject_area="eng",
                  periods_per_week=5, is_heavy_subject=True),
        BlockSpec(id="s", teacher_ids=["t3"], classroom_id="c2", subject_area="sci",
                  periods_per_week=4),
    ]


def test_day_solver_pins_and_excludes():
    """PINNED keeps its slot; CUT blocks are dropped; the rest is placed."""
    result = solve_day_timetable(
        day=2,
        blocks=_day_blocks(),
        pinned={"m": 1},
        excluded=["s"],
        occurrences={"m": 1, "e": 1, "s": 1},
    )
    assert result.status in ("OPTIMAL", "FEASIBLE")
    slots = {a.block_id: a.period for a in result.assignments}
    assert slots["m"] == 1, "pinned block must stay at period 1"
    assert "s" not in slots, "excluded (CUT) block must not be placed"
    assert "e" in slots


def test_day_solver_double_period_pin():
    result = solve_day_timetable(
        day=1,
        blocks=[BlockSpec(id="lab", teacher_ids=["t1"], classroom_id="c1", subject_area="lab",
                          periods_per_week=4, is_double_period=True, room_id="lab1")],
        pinned={"lab": 3},
        occurrences={"lab": 1},  # one double slot that day
    )
    assert result.status in ("OPTIMAL", "FEASIBLE")
    periods = sorted(a.period for a in result.assignments)
    assert periods == [3, 4], f"double block pinned at 3 must occupy 3–4: {periods}"


def test_day_solver_infeasible_pinned_clash():
    """Two blocks pinned to the same teacher+period → INFEASIBLE with message."""
    result = solve_day_timetable(
        day=1,
        blocks=[
            BlockSpec(id="a", teacher_ids=["t1"], classroom_id="c1", subject_area="x",
                      periods_per_week=5),
            BlockSpec(id="b", teacher_ids=["t1"], classroom_id="c2", subject_area="y",
                      periods_per_week=5),
        ],
        pinned={"a": 1, "b": 1},
        occurrences={"a": 1, "b": 1},
    )
    assert result.status == "INFEASIBLE"
    assert result.conflicts


def test_day_solver_room_clash_prevented():
    result = solve_day_timetable(
        day=3,
        blocks=[
            BlockSpec(id="a", teacher_ids=["t1"], classroom_id="c1", subject_area="x",
                      periods_per_week=5, room_id="lab1"),
            BlockSpec(id="b", teacher_ids=["t2"], classroom_id="c2", subject_area="y",
                      periods_per_week=5, room_id="lab1"),
        ],
        occurrences={"a": 1, "b": 1},
    )
    assert result.status in ("OPTIMAL", "FEASIBLE")
    slots = {a.block_id: a.period for a in result.assignments}
    assert slots["a"] != slots["b"], "room lab1 must host one block per period"


# ── SolverConfig: configurable periods + off/soft/hard constraints ────────

def test_custom_periods_per_day():
    """periods_per_day=6 → assignments stay within 1..6."""
    cfg = SolverConfig(periods=6)
    blocks = [BlockSpec(id="m", teacher_ids=["t1"], classroom_id="c1",
                        subject_area="math", periods_per_week=10)]
    result = TimetableSolver(blocks, time_limit_seconds=10, config=cfg).solve()
    assert result.status in ("OPTIMAL", "FEASIBLE")
    assert all(1 <= a.period <= 6 for a in result.assignments)
    assert len(result.assignments) == 10


def _max_run(assignments):
    per_day: dict = {}
    for a in assignments:
        per_day.setdefault(a.day, []).append(a.period)
    best = 0
    for ps in per_day.values():
        ps.sort()
        run = 1
        for i in range(1, len(ps)):
            run = run + 1 if ps[i] == ps[i - 1] + 1 else 1
            best = max(best, run)
        best = max(best, run)
    return best


def test_max_consecutive_hard_never_exceeds_limit():
    """hard mode: no teacher may teach >= limit consecutive periods."""
    cfg = SolverConfig(periods=8, max_consecutive_mode="hard", max_consecutive_limit=4)
    blocks = [BlockSpec(id="m", teacher_ids=["t1"], classroom_id="c1",
                        subject_area="math", periods_per_week=20)]
    result = TimetableSolver(blocks, time_limit_seconds=10, config=cfg).solve()
    assert result.status in ("OPTIMAL", "FEASIBLE")
    assert _max_run(result.assignments) <= 3


def test_max_consecutive_off_vs_hard_infeasible_case():
    """A teacher teaching every slot (8 consecutive/day) is unplaceable under
    hard mode (P3 → PARTIAL with missing) but solvable when off."""
    blocks = [BlockSpec(id="m", teacher_ids=["t1"], classroom_id="c1",
                        subject_area="math", periods_per_week=40)]
    hard = TimetableSolver(
        blocks, time_limit_seconds=10,
        config=SolverConfig(periods=8, max_consecutive_mode="hard", max_consecutive_limit=4),
    ).solve()
    assert hard.status == "PARTIAL"
    assert sum(m.periods_missing for m in hard.missing) > 0
    off = TimetableSolver(
        blocks, time_limit_seconds=10,
        config=SolverConfig(periods=8, max_consecutive_mode="off"),
    ).solve()
    assert off.status in ("OPTIMAL", "FEASIBLE")


def test_heavy_morning_hard_bans_afternoon():
    """hard mode: heavy subjects never land in afternoon periods."""
    cfg = SolverConfig(periods=8, heavy_morning_mode="hard", afternoon_start=4)
    blocks = [BlockSpec(id="h", teacher_ids=["t1"], classroom_id="c1",
                        subject_area="physics", periods_per_week=5,
                        is_heavy_subject=True)]
    result = TimetableSolver(blocks, time_limit_seconds=10, config=cfg).solve()
    assert result.status in ("OPTIMAL", "FEASIBLE")
    assert all(a.period <= 4 for a in result.assignments)


def test_heavy_morning_off_allows_afternoon():
    """off mode: heavy subjects are not constrained (all 10 placed, no error)."""
    cfg = SolverConfig(periods=8, heavy_morning_mode="off", afternoon_start=4)
    blocks = [BlockSpec(id="h", teacher_ids=["t1"], classroom_id="c1",
                        subject_area="physics", periods_per_week=10,
                        is_heavy_subject=True)]
    result = TimetableSolver(blocks, time_limit_seconds=10, config=cfg).solve()
    assert result.status in ("OPTIMAL", "FEASIBLE")
    assert len(result.assignments) == 10  # afternoon allowed but not forced


def test_solver_config_from_schedule():
    """from_schedule maps ORM fields → solver numbers (1-based → 0-based)."""
    class _S:
        days_per_week = 5
        periods_per_day = 10
        pe_hot_periods = [5, 6]
        lunch_periods = [6]
        max_consecutive_mode = "hard"
        max_consecutive_limit = 3
        heavy_morning_mode = "off"
    cfg = SolverConfig.from_schedule(_S())
    assert cfg.periods == 10
    assert cfg.pe_ban_start == 4 and cfg.pe_ban_end == 6
    assert cfg.afternoon_start == 6
    assert cfg.max_consecutive_mode == "hard" and cfg.max_consecutive_limit == 3
    assert cfg.heavy_morning_mode == "off"


def test_day_solver_respects_custom_periods():
    """Day solver uses the schedule's periods_per_day."""
    cfg = SolverConfig(periods=6)
    result = solve_day_timetable(
        day=1,
        blocks=[BlockSpec(id="a", teacher_ids=["t1"], classroom_id="c1",
                          subject_area="x", periods_per_week=5)],
        occurrences={"a": 2},
        config=cfg,
    )
    assert result.status in ("OPTIMAL", "FEASIBLE")
    assert all(1 <= a.period <= 6 for a in result.assignments)


def test_preflight_uses_config_periods():
    """fixed_period must be validated against the configured period count."""
    cfg = SolverConfig(periods=5)
    report = run_preflight([
        BlockSpec(id="b", teacher_ids=["t1"], classroom_id="c1",
                  subject_area="x", periods_per_week=3,
                  fixed_day=1, fixed_period=6),
    ], config=cfg)
    assert not report.ok
    assert any("นอกตาราง" in e for e in report.errors)


# ── P2: activity-group slot synchronization (คาบ.xlsx partial bands) ─────────

def test_activity_group_share_identical_slots():
    """Blocks expanded from one activity (ม.1,ม.2) lock to identical slots —
    shared supervisors are counted once, not double-booked."""
    blocks = [
        BlockSpec(id="a1", teacher_ids=["sup1", "sup2"], classroom_id="m1_1",
                  subject_area="ลูกเสือ", periods_per_week=2,
                  fixed_slots=[{"day": 3, "period": 6}, {"day": 3, "period": 7}],
                  activity_group="act:ลูกเสือ"),
        BlockSpec(id="a2", teacher_ids=["sup1", "sup2"], classroom_id="m1_2",
                  subject_area="ลูกเสือ", periods_per_week=2,
                  fixed_slots=[{"day": 3, "period": 6}, {"day": 3, "period": 7}],
                  activity_group="act:ลูกเสือ"),
        BlockSpec(id="a3", teacher_ids=["sup1", "sup2"], classroom_id="m2_1",
                  subject_area="ลูกเสือ", periods_per_week=2,
                  fixed_slots=[{"day": 3, "period": 6}, {"day": 3, "period": 7}],
                  activity_group="act:ลูกเสือ"),
    ]
    report = run_preflight(blocks)
    assert report.ok, report.errors
    result = TimetableSolver(blocks, time_limit_seconds=10).solve()
    assert result.status in ("OPTIMAL", "FEASIBLE")
    slots = {}
    for a in result.assignments:
        slots.setdefault(a.block_id, set()).add((a.day, a.period))
    assert slots["a1"] == slots["a2"] == slots["a3"] == {(3, 6), (3, 7)}


def test_activity_group_unpinned_members_share_slot():
    """Unpinned group members land on the SAME slot automatically."""
    blocks = [
        BlockSpec(id="u1", teacher_ids=["sup1"], classroom_id="c1",
                  subject_area="club", periods_per_week=1,
                  activity_group="act:club"),
        BlockSpec(id="u2", teacher_ids=["sup1"], classroom_id="c2",
                  subject_area="club", periods_per_week=1,
                  activity_group="act:club"),
    ]
    result = TimetableSolver(blocks, time_limit_seconds=10).solve()
    assert result.status in ("OPTIMAL", "FEASIBLE")
    s = {a.block_id: (a.day, a.period) for a in result.assignments}
    assert s["u1"] == s["u2"]


def test_preflight_activity_group_mismatched_pins():
    """P2 safety net — members of one activity with different pins = error."""
    report = run_preflight([
        BlockSpec(id="a1", teacher_ids=["sup1"], classroom_id="c1",
                  subject_area="ลูกเสือ", periods_per_week=1,
                  fixed_slots=[{"day": 3, "period": 6}], activity_group="act:x"),
        BlockSpec(id="a2", teacher_ids=["sup1"], classroom_id="c2",
                  subject_area="ลูกเสือ", periods_per_week=1,
                  fixed_slots=[{"day": 3, "period": 7}], activity_group="act:x"),
    ])
    assert not report.ok
    assert any("ไม่ตรงกัน" in e for e in report.errors)


def test_multi_slot_fixed_block_pinned_all_slots():
    """fixed_slots ['6','7'] pins every listed period (คาบ.xlsx multi-period)."""
    blocks = [
        BlockSpec(id="fx", teacher_ids=["t1"], classroom_id="c1",
                  subject_area="บูรณาการ", periods_per_week=2,
                  fixed_slots=[{"day": 5, "period": 6}, {"day": 5, "period": 7}]),
        BlockSpec(id="other", teacher_ids=["t2"], classroom_id="c1",
                  subject_area="math", periods_per_week=3),
    ]
    result = TimetableSolver(blocks, time_limit_seconds=10).solve()
    assert result.status in ("OPTIMAL", "FEASIBLE")
    fx = {(a.day, a.period) for a in result.assignments if a.block_id == "fx"}
    assert fx == {(5, 6), (5, 7)}


# ── P3: two-phase fallback ────────────────────────────────────────────────────

def test_partial_result_names_missing_blocks():
    """Over-constrained term → PARTIAL with per-block missing periods (P3)."""
    blocks = [
        # teacher t1 oversubscribed: 45 > 40 slots
        *[BlockSpec(id=f"t1_{i}", teacher_ids=["t1"], classroom_id=f"c{i}",
                    subject_area="math", periods_per_week=9) for i in range(5)],
        BlockSpec(id="ok", teacher_ids=["t2"], classroom_id="c9",
                  subject_area="eng", periods_per_week=3),
    ]
    result = TimetableSolver(blocks, time_limit_seconds=10).solve()
    assert result.status == "PARTIAL"
    missing = {m.block_id: m.periods_missing for m in result.missing}
    assert "ok" not in missing
    assert sum(missing.values()) == 5
    assert result.note and "จัดได้" in result.note


def test_teacher_constraints_unavailable_slots():
    """H7 — unavailable_slots keep the teacher out of those periods."""
    cfg = SolverConfig(
        teacher_constraints={
            "t1": {"unavailable_slots": [{"day": 1, "period": 1}, {"day": 1, "period": 2}]},
        }
    )
    blocks = [BlockSpec(id="m", teacher_ids=["t1"], classroom_id="c1",
                        subject_area="math", periods_per_week=6)]
    result = TimetableSolver(blocks, time_limit_seconds=10, config=cfg).solve()
    assert result.status in ("OPTIMAL", "FEASIBLE")
    for a in result.assignments:
        assert (a.day, a.period) not in ((1, 1), (1, 2))


def test_day_solver_skips_zero_occurrence_blocks():
    """Blocks absent from the occurrence map must not be forced into the day
    (full-week block list into one day would overflow → INFEASIBLE)."""
    blocks = [
        BlockSpec(id="a", teacher_ids=["t1"], classroom_id="c1",
                  subject_area="x", periods_per_week=5),
        # 'b' exists in the week but has no slot on this weekday
        BlockSpec(id="b", teacher_ids=["t2"], classroom_id="c2",
                  subject_area="y", periods_per_week=5),
    ]
    result = solve_day_timetable(day=1, blocks=blocks, occurrences={"a": 2})
    assert result.status in ("OPTIMAL", "FEASIBLE")
    assert {a.block_id for a in result.assignments} == {"a"}


def test_day_solver_shared_supervision_counts_once():
    """Activity-group members co-locate and a shared supervisor occupies the
    slot once — matching the week solver's merge semantics."""
    sup = ["sup1", "sup2"]
    blocks = [
        BlockSpec(id=f"act{i}", teacher_ids=sup, classroom_id=f"c{i}",
                  subject_area="ลูกเสือ", periods_per_week=2,
                  activity_group="act:scout:3:6")
        for i in range(6)
    ] + [
        BlockSpec(id="other", teacher_ids=["sup1"], classroom_id="cX",
                  subject_area="math", periods_per_week=5),
    ]
    occ = {f"act{i}": 2 for i in range(6)}
    occ["other"] = 4
    result = solve_day_timetable(day=3, blocks=blocks, occurrences=occ)
    assert result.status in ("OPTIMAL", "FEASIBLE")
    slots = {a.block_id: [] for a in result.assignments}
    for a in result.assignments:
        slots.setdefault(a.block_id, []).append(a.period)
    act_slots = {tuple(sorted(slots[f"act{i}"])) for i in range(6)}
    assert len(act_slots) == 1  # all members co-located
    # 'other' (same supervisor) must land outside the activity slots
    used = set(act_slots.pop())
    assert used.isdisjoint(set(slots["other"]))


def test_preflight_flags_pin_vs_unavailable_slot():
    """A teacher banned from their own pinned slot is a hard error — the
    solver would otherwise return a bare INFEASIBLE with no explanation."""
    from plugins.kru.timetable.preflight import run_preflight
    blocks = [
        BlockSpec(id="act1", teacher_ids=["t1"], classroom_id="c1",
                  subject_area="ลูกเสือ", periods_per_week=1,
                  fixed_slots=[{"day": 3, "period": 1}]),
        BlockSpec(id="reg1", teacher_ids=["t1"], classroom_id="c1",
                  subject_area="math", periods_per_week=5),
    ]
    cfg = SolverConfig(
        teacher_constraints={
            "t1": {"unavailable_slots": [{"day": d, "period": p}
                                         for d in range(1, 6) for p in range(1, 9)
                                         if not (d == 1 and p <= 4)]}
        }
    )
    rep = run_preflight(blocks, config=cfg)
    assert not rep.ok
    assert any("บล็อกตรึง" in e and "วัน 3 คาบ 1" in e for e in rep.errors)


def test_preflight_ok_when_ban_avoids_pins():
    from plugins.kru.timetable.preflight import run_preflight
    blocks = [
        BlockSpec(id="act1", teacher_ids=["t1"], classroom_id="c1",
                  subject_area="ลูกเสือ", periods_per_week=1,
                  fixed_slots=[{"day": 3, "period": 1}]),
        BlockSpec(id="reg1", teacher_ids=["t2"], classroom_id="c1",
                  subject_area="math", periods_per_week=5),
    ]
    cfg = SolverConfig(
        teacher_constraints={
            "t1": {"unavailable_slots": [{"day": 4, "period": p} for p in range(1, 9)]}
        }
    )
    rep = run_preflight(blocks, config=cfg)
    assert rep.ok, rep.errors
