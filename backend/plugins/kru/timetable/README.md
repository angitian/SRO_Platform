# Timetable (M5/M6)

Solver + preflight + Excel/CSV importer + auto-assign for the weekly master
timetable (`timetable_lesson_blocks` → OR-Tools CP-SAT → `timetable_entries`
→ `TeacherClassroomAssignment`).

## Why it exists

Generating a collision-free weekly timetable deterministically (no LLM — the
solver is CP-SAT, ADR-0002). Teachers/classrooms must never double-book; MEP
co-teaching pairs must share slots; ลูกเสือ/ชุมนุม/โฮมรูม bands are masked to a
single slot per band.

## Contract

* `TimetableSolver.solve()` — pure, DB-agnostic; input is `BlockSpec` list,
  output is `SolverResult` (OPTIMAL/FEASIBLE/INFEASIBLE + `SlotAssignment`s).
* `run_preflight(blocks)` — readable conflict list BEFORE solving.
* `parse_blocks_file(db, school_id, filename, content)` — Excel/CSV → resolved
  `ParsedBlock`s with per-row errors (never guesses).
* `apply_auto_assign(db, school_id, year, semester, blocks)` — upsert
  `TeacherClassroomAssignment` (union with manual, ADR-0011).

## Rules enforced here

* Engineering checkpoint #1: N-teacher activity blocks (`class_teachers`)
  lock ALL bound teachers into one slot; workload = 1 period/week each.
* UUID both-format (AGENTS 9) + soft-delete `is_active` scope (AGENTS 4).
* All solver input comes from DB rows scoped by `school_id`; the API layer
  (app/api/v1/kru/timetable.py) adds RBAC.
