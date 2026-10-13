"""
Timetable sub-package (M5/M6 — PLAN_V2_MVP_BUILD.md).

Ownership: weekly master timetable generation + auto-assign + substitute
ledger. See docs/v2/features/timetable.md.
"""
from .solver import BlockSpec, SlotAssignment, SolverResult, TimetableSolver
from .preflight import PreflightReport, run_preflight
from .excel_parser import BlockParseResult, ParsedBlock, parse_blocks_file
from .auto_assign import apply_auto_assign

__all__ = [
    "BlockSpec",
    "SlotAssignment",
    "SolverResult",
    "TimetableSolver",
    "PreflightReport",
    "run_preflight",
    "BlockParseResult",
    "ParsedBlock",
    "parse_blocks_file",
    "apply_auto_assign",
]
