#!/usr/bin/env python3
"""Generate docs/TEST_MAP.md — module/feature -> test files index.

Purpose (AGENTS.md rule 17): pick which tests to run for a changed file by
reading ONE table row instead of grepping test dirs / reading code.

Sources scanned:
- backend/tests/**/test_*.py   -> imports of app.*/plugins.*/core_system.*/workers.*
- frontend/__tests__/**/*.{ts,tsx} -> imports of @/lib/*, @/components/*
- frontend/e2e/*.spec.ts        -> literal routes (page.goto) + /api/v1/* calls

Output rows are grouped by shared path prefix (2 levels for backend,
1 level for frontend lib/components, route root for e2e).

Regenerate when test files are added/removed:
    python scripts/gen_test_map.py
"""

from __future__ import annotations

import re
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
OUT = ROOT / "docs" / "TEST_MAP.md"

PY_IMPORT = re.compile(r"^\s*(?:from|import)\s+((?:app|plugins|core_system|workers)\.[A-Za-z0-9_.]+|(?:app|plugins|core_system|workers)\b)", re.M)
TS_IMPORT = re.compile(r"from\s+['\"]@/((?:lib|components|types|app)/[A-Za-z0-9_./-]+)", re.M)
E2E_ROUTE = re.compile(r"(?:page\.goto|visit|request\.[a-z]+)\s*\(\s*[`'\"]([^`'\"]+)", re.M)
E2E_API = re.compile(r"[`'\"](/api/v1/[A-Za-z0-9_./-]+)")


def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def module_prefix(mod: str) -> str:
    """app.api.v1.kru.timetable -> app/api/v1/kru ; plugins.kru.staff.service -> plugins/kru/staff"""
    parts = mod.split(".")
    if parts[0] == "app" and len(parts) >= 4:
        return "/".join(parts[:4]) if parts[1] == "api" else "/".join(parts[:3])
    return "/".join(parts[:3]) if len(parts) >= 3 else "/".join(parts)


def scan_backend() -> dict[str, set[str]]:
    mapping: dict[str, set[str]] = defaultdict(set)
    for t in sorted(BACKEND.glob("tests/**/test_*.py")):
        try:
            mods = set(PY_IMPORT.findall(t.read_text(encoding="utf-8", errors="ignore")))
        except OSError:
            continue
        for m in mods:
            mapping[module_prefix(m)].add(rel(t))
    return mapping


def scan_jest() -> dict[str, set[str]]:
    mapping: dict[str, set[str]] = defaultdict(set)
    tests = list(FRONTEND.glob("__tests__/**/*")) + list(FRONTEND.glob("**/*.test.tsx")) + list(FRONTEND.glob("**/*.test.ts"))
    for t in sorted(set(tests)):
        if "node_modules" in t.parts or not t.is_file():
            continue
        try:
            imports = set(TS_IMPORT.findall(t.read_text(encoding="utf-8", errors="ignore")))
        except OSError:
            continue
        for imp in imports:
            # lib/aes-gcm/keyring -> lib/aes-gcm ; components/timetable/X -> components/timetable
            parts = imp.split("/")
            key = "/".join(parts[:2]) if parts[0] in ("components", "app") else "/".join(parts[:2])
            mapping[key].add(rel(t))
    return mapping


def scan_e2e() -> dict[str, set[str]]:
    """route-root -> spec files, plus api-prefix -> spec files."""
    routes: dict[str, set[str]] = defaultdict(set)
    apis: dict[str, set[str]] = defaultdict(set)
    for spec in sorted(FRONTEND.glob("e2e/*.spec.ts")):
        try:
            text = spec.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for url in E2E_ROUTE.findall(text):
            if url.startswith("http") or url.startswith("about"):
                continue
            root = "/" + "/".join(url.strip("/").split("/")[:2])
            routes[root].add(rel(spec))
        for api in E2E_API.findall(text):
            apis["/".join(api.split("/")[:4])].add(rel(spec))
    return {"routes": routes, "apis": apis}


def fmt_files(files: set[str]) -> str:
    names = sorted(files)
    out = ", ".join(n.split("/")[-1] for n in names)
    if len(out) <= 90 or len(names) <= 8:
        return out
    return ", ".join(n.split("/")[-1] for n in names[:8]) + f", … +{len(names) - 8}"


def main() -> None:
    backend_map = scan_backend()
    jest_map = scan_jest()
    e2e = scan_e2e()

    lines: list[str] = []
    lines.append("# TEST_MAP — ดัชนีโมดูล → เทสไฟล์ (ใช้กับ AGENTS.md ข้อ 17)")
    lines.append("")
    lines.append("> สร้างอัตโนมัติ: `python scripts/gen_test_map.py` — รันใหม่ทุกครั้งที่เพิ่ม/ลบเทสไฟล์")
    lines.append(f"> Generated: {date.today().isoformat()}")
    lines.append("")
    lines.append("วิธีใช้: แก้ไฟล์ในโมดูลไหน → หาแถว prefix ที่ตรง → รันเฉพาะเทสในแถวนั้น (`pytest <file> -q` / `npx jest <file>` / `npx playwright test e2e/<spec>.spec.ts --project=chromium --reporter=line`)")
    lines.append("")

    lines.append("## 1. Backend — โมดูลที่แก้ → pytest files")
    lines.append("")
    lines.append("| โมดูล (prefix) | pytest ที่ครอบคลุม |")
    lines.append("|---|---|")
    for mod in sorted(backend_map):
        lines.append(f"| `backend/{mod}/` | {fmt_files(backend_map[mod])} |")
    lines.append("")

    lines.append("## 2. Frontend — path ที่แก้ → Jest files")
    lines.append("")
    lines.append("| Path (prefix) | Jest ที่ครอบคลุม |")
    lines.append("|---|---|")
    for path in sorted(jest_map):
        lines.append(f"| `frontend/{path}/` | {fmt_files(jest_map[path])} |")
    lines.append("")

    lines.append("## 3. E2E — route ที่แก้ → Playwright specs")
    lines.append("")
    lines.append("| Route root | spec ที่ไปถึง |")
    lines.append("|---|---|")
    for route in sorted(e2e["routes"]):
        lines.append(f"| `{route}` | {fmt_files(e2e['routes'][route])} |")
    lines.append("")
    lines.append("## 4. E2E — API prefix ที่แตะ → Playwright specs")
    lines.append("")
    lines.append("| API prefix | spec ที่เรียก |")
    lines.append("|---|---|")
    for api in sorted(e2e["apis"]):
        lines.append(f"| `{api}` | {fmt_files(e2e['apis'][api])} |")
    lines.append("")

    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {rel(OUT)} ({len(lines)} lines)")


if __name__ == "__main__":
    main()
