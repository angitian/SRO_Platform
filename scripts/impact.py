#!/usr/bin/env python3
"""impact.py — compact caller/impact lookup (AGENTS.md rule 18).

Usage:
    python scripts/impact.py <symbol_or_file> [symbol_or_file ...]

If the arg is a path to a source file, first converts it to its Python module
name / TS import path and greps for imports of it. Otherwise treats the arg as
a symbol and greps word-boundary occurrences across backend + frontend.

Output is intentionally tiny: `file:line` hits, capped at 30 lines, plus a
one-line total. Use this BEFORE reading files to trace callers.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_HITS = 30

# dir -> glob, relative to ROOT
SEARCH = [
    (ROOT / "backend", ["app", "plugins", "core_system", "workers", "tests"], ["*.py"]),
    (ROOT / "frontend", ["app", "components", "lib", "types", "e2e", "__tests__"], ["*.ts", "*.tsx"]),
]

EXCLUDE_DIRS = {"venv", "node_modules", ".next", "__pycache__", "test-results", "playwright-report"}


def as_patterns(arg: str) -> list[str]:
    """Return regex alternatives for the arg (file path -> module name, else literal)."""
    p = (ROOT / arg).resolve() if not Path(arg).is_absolute() else Path(arg)
    if p.suffix in {".py", ".ts", ".tsx"} and p.exists():
        r = p.relative_to(ROOT)
        if p.suffix == ".py":
            mod = ".".join(r.with_suffix("").parts[1:] if r.parts[0] == "backend" else r.with_suffix("").parts)
            return [rf"\b(?:from|import)\s+{re.escape(mod)}\b", rf"\b{re.escape(p.stem)}\b"]
        stem = "/".join(r.with_suffix("").parts[1:])
        return [rf"['\"]@/{re.escape(stem)}['\"]", rf"\b{re.escape(p.stem)}\b"]
    return [rf"\b{re.escape(arg)}\b"]


def grep(pattern: str) -> list[str]:
    hits: list[str] = []
    for base, subdirs, globs in SEARCH:
        dirs = [base / d for d in subdirs if (base / d).exists()]
        for d in dirs:
            for g in globs:
                for f in d.rglob(g):
                    if EXCLUDE_DIRS & set(f.parts):
                        continue
                    try:
                        text = f.read_text(encoding="utf-8", errors="ignore")
                    except OSError:
                        continue
                    for i, line in enumerate(text.splitlines(), 1):
                        if re.search(pattern, line):
                            hits.append(f"{f.relative_to(ROOT).as_posix()}:{i}")
    return hits


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__.strip())
        return 1
    for arg in sys.argv[1:]:
        print(f"## {arg}")
        all_hits: list[str] = []
        for pat in as_patterns(arg):
            for h in grep(pat):
                if h not in all_hits:
                    all_hits.append(h)
        for h in all_hits[:MAX_HITS]:
            print(f"  {h}")
        if len(all_hits) > MAX_HITS:
            print(f"  … +{len(all_hits) - MAX_HITS} more — narrow the symbol or grep a subdir")
        print(f"  ({len(all_hits)} hits)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
