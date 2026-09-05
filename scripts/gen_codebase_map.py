"""Regenerate the measured statistics inside docs/CODEBASE_MAP.md.

Usage:
    python scripts/gen_codebase_map.py            # update the doc in place
    python scripts/gen_codebase_map.py --check    # exit 1 if doc is stale (for future CI)

What it updates (regions delimited by GEN markers):
  - Section 1  stats table      (<!-- GEN:STATS --> ... <!-- /GEN:STATS -->)
  - Section 1  date             (<!-- GEN:DATE --> ... <!-- /GEN:DATE -->)
  - Section 6  giant-file list  (<!-- GEN:WATCHLIST --> ... <!-- /GEN:WATCHLIST -->)

Notes:
  - LOC = total lines (including blank), same as `wc -l` — the doc's
    authoritative numbers come from THIS script, not manual counting.
  - "Backend รวม / Frontend รวม" rows include everything under the folder
    except venv / node_modules / build caches; per-module rows are the
    primary code dirs only.
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAP_DOC = ROOT / "docs" / "CODEBASE_MAP.md"

BACKEND_EXCLUDE = {
    "venv", "__pycache__", ".pytest_cache", "site-packages", ".benchmarks",
    "backups", "data", "uploads", "logs", "reports",
}
FRONTEND_EXCLUDE = {"node_modules", ".next", "coverage", "playwright-report", ".swc"}

BACKEND_CODE_DIRS = ["app", "core_system", "plugins"]
FRONTEND_CODE_DIRS = ["app", "components", "lib"]


def iter_files(root: Path, suffixes: set[str], exclude: set[str]) -> list[Path]:
    """Return files under root matching suffixes, skipping excluded dir names."""
    files: list[Path] = []
    for p in root.rglob("*"):
        if p.is_dir() or p.name in exclude or any(part in exclude for part in p.parts):
            continue
        if p.suffix in suffixes:
            files.append(p)
    return files


def count_lines(path: Path) -> int:
    try:
        return len(path.read_text(encoding="utf-8", errors="ignore").splitlines())
    except OSError:
        return 0


def fmt(n: int) -> str:
    return f"{n:,}"


def collect() -> dict:
    backend_files = iter_files(ROOT / "backend", {".py"}, BACKEND_EXCLUDE)
    frontend_files = iter_files(ROOT / "frontend", {".ts", ".tsx"}, FRONTEND_EXCLUDE)

    def subset(files: list[Path], rel: str) -> list[Path]:
        base = ROOT / rel
        return [f for f in files if str(f).startswith(str(base))]

    stats: list[tuple[str, list[Path]]] = []
    for d in BACKEND_CODE_DIRS:
        stats.append((f"Backend `{d}/`", subset(backend_files, f"backend/{d}")))
    stats.append(("Backend tests", subset(backend_files, "backend/tests")))
    stats.append(("**Backend รวม**", backend_files))
    for d in FRONTEND_CODE_DIRS:
        stats.append((f"Frontend `{d}/`", subset(frontend_files, f"frontend/{d}")))
    stats.append(("**Frontend รวม**", frontend_files))

    # API endpoint count (decorators on routers in backend/app/api)
    api_files = iter_files(ROOT / "backend/app/api", {".py"}, BACKEND_EXCLUDE)
    endpoint_re = re.compile(r"@router\.(get|post|put|patch|delete|websocket)")
    api_endpoints = sum(len(endpoint_re.findall(f.read_text(encoding="utf-8", errors="ignore"))) for f in api_files)

    # DB table count (__tablename__ in models)
    model_files = iter_files(ROOT / "backend/app/models", {".py"}, BACKEND_EXCLUDE)
    model_files += iter_files(ROOT / "backend/plugins", {".py"}, BACKEND_EXCLUDE)
    tablename_re = re.compile(r"__tablename__\s*=")
    db_tables = sum(len(tablename_re.findall(f.read_text(encoding="utf-8", errors="ignore"))) for f in model_files)

    # Giant files (>600 lines) per side, top 15
    def giant(files: list[Path], prefix: str, top: int = 15) -> list[tuple[int, str]]:
        rows = sorted(((count_lines(f), f) for f in files if f.suffix in {".py", ".ts", ".tsx"}), reverse=True)
        return [(n, str(p.relative_to(ROOT)).replace("\\", "/")) for n, p in rows if n > 600][:top]

    return {
        "stats": stats,
        "api_endpoints": api_endpoints,
        "db_tables": db_tables,
        "giant_backend": giant(backend_files, "backend"),
        "giant_frontend": giant(frontend_files, "frontend"),
    }


def render_stats(data: dict) -> str:
    lines = ["| ส่วน | ไฟล์ | บรรทัด | หมายเหตุ |", "|---|---|---|---|"]
    notes = {
        "Backend `app/`": "API + services + models + schemas",
        "Backend `core_system/`": "pipeline, agent_core, sro_core, cache, resources",
        "Backend `plugins/`": "base (framework) + kru (teacher plugin)",
        "Backend tests": "pytest (test_api/, test_services/, ฯลฯ)",
        "**Backend รวม**": "รวม alembic/scripts (ไม่รวม venv)",
        "Frontend `app/`": "Next.js pages (43 routes)",
        "Frontend `components/`": "UI components",
        "Frontend `lib/`": "API client, encryption, store, realtime",
        "**Frontend รวม**": "TS/TSX (ไม่รวม node_modules/.next)",
    }
    for label, files in data["stats"]:
        if files:
            n_lines = sum(count_lines(f) for f in files)
        else:
            n_lines = 0
        note = notes.get(label, "")
        if label == "**Backend รวม**":
            # total backend = everything found (already excludes venv); ~ approx to nearest thousand
            approx = f"~{round(n_lines / 1000) * 1000:,}"
            lines.append(f"| {label} | **{len(files):,}** | **{approx}** | {note} |")
        elif label == "**Frontend รวม**":
            lines.append(f"| {label} | **{len(files):,}** | **{fmt(n_lines)}** | {note} |")
        else:
            lines.append(f"| {label} | {len(files):,} | {fmt(n_lines)} | {note} |")
    lines.append(f"| API endpoints | — | {data['api_endpoints']} | `@router.*` ใน `backend/app/api/` |")
    lines.append(f"| DB tables | — | {data['db_tables']} | จาก __tablename__ ใน models |")
    return "\n".join(lines)


def render_watchlist(data: dict) -> str:
    out = ["### Backend (เกิน 600 บรรทัด)", "| ไฟล์ | LOC |", "|---|---|"]
    for n, path in data["giant_backend"]:
        out.append(f"| `{path}` | {n:,} |")
    out.append("")
    out.append("### Frontend (เกิน 600 บรรทัด)")
    out.append("| ไฟล์ | LOC |")
    out.append("|---|---|")
    for n, path in data["giant_frontend"]:
        out.append(f"| `{path}` | {n:,} |")
    return "\n".join(out)


def replace_between(text: str, marker: str, new_content: str, inline: bool = False) -> str:
    start, end = f"<!-- GEN:{marker} -->", f"<!-- /GEN:{marker} -->"
    pattern = re.compile(re.escape(start) + r".*?" + re.escape(end), re.S)
    if not pattern.search(text):
        raise RuntimeError(f"marker {start!r} not found in {MAP_DOC}")
    if inline:
        return pattern.sub(start + new_content + end, text)
    return pattern.sub(start + "\n" + new_content + "\n" + end, text)


def main() -> int:
    ap = argparse.ArgumentParser(description="Regenerate measured stats in docs/CODEBASE_MAP.md")
    ap.add_argument("--check", action="store_true", help="exit 1 if the doc is stale")
    args = ap.parse_args()

    data = collect()
    new_stats = render_stats(data)
    new_watchlist = render_watchlist(data)
    new_date = date.today().isoformat()

    text = MAP_DOC.read_text(encoding="utf-8")
    updated = text
    updated = replace_between(updated, "STATS", new_stats)
    updated = replace_between(updated, "WATCHLIST", new_watchlist)
    updated = replace_between(updated, "DATE", new_date, inline=True)

    if updated == text:
        print("CODEBASE_MAP.md is up to date.")
        return 0
    if args.check:
        print("CODEBASE_MAP.md is STALE — run `python scripts/gen_codebase_map.py`")
        return 1
    MAP_DOC.write_text(updated, encoding="utf-8")
    print(f"Updated {MAP_DOC.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
