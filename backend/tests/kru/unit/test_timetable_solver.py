"""
Timetable solver unit tests (M5/M6 — PLAN_V2_MVP_BUILD.md).

Engineering checkpoint #1: N-teacher grade_group blocks lock ALL bound
teachers into the same single slot with workload 1 period/week each.
"""
import pytest

from plugins.kru.timetable.preflight import run_preflight
from plugins.kru.timetable.solver import DAYS, PERIODS, BlockSpec, TimetableSolver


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


def test_teacher_double_booking_reports_infeasible():
    """One teacher, 41 periods → capacity 40 → INFEASIBLE with readable conflict."""
    blocks = [
        BlockSpec(id=f"b{i}", teacher_ids=["t1"], classroom_id=f"c{i % 5}", subject_area="x",
                  periods_per_week=9)
        for i in range(5)
    ]
    result = TimetableSolver(blocks, time_limit_seconds=5).solve()
    assert result.status == "INFEASIBLE"
    assert any("45 periods" in c for c in result.conflicts)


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
    assert any("exactly 1" in e for e in report.errors)


def test_preflight_catches_fixed_collision():
    report = run_preflight([
        BlockSpec(id="a", teacher_ids=["t1"], classroom_id="c1", subject_area="x",
                  periods_per_week=2, fixed_day=3, fixed_period=4),
        BlockSpec(id="b", teacher_ids=["t1"], classroom_id="c2", subject_area="y",
                  periods_per_week=2, fixed_day=3, fixed_period=4),
    ])
    assert not report.ok
    assert any("Fixed-slot collision" in e for e in report.errors)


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
