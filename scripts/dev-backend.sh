#!/usr/bin/env bash
# ============================================================
# SRO App V2 — Start backend dev server (bash)
# ============================================================
# Runs uvicorn with hot-reload on http://localhost:8000
# Reads config from backend/.env (PostgreSQL dev + COOKIE_SECURE=false)
#
# Prerequisites:
#   1. bash scripts/dev-db.sh  (PostgreSQL dev container running)
#   2. Python 3.11+ with requirements installed
#      (pip install -r requirements.txt from project root)
#
# Usage:  bash scripts/dev-backend.sh
# Stop:   Ctrl+C
# ============================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
BACKEND_DIR="${PROJECT_ROOT}/backend"

if [ ! -f "${BACKEND_DIR}/.env" ]; then
    echo "[dev-backend] ERROR: backend/.env not found." >&2
    echo "  Copy backend/.env.example to backend/.env and fill in values." >&2
    exit 1
fi

PYTHON_BIN="${PYTHON:-python3}"
if ! command -v "${PYTHON_BIN}" >/dev/null 2>&1; then
    PYTHON_BIN="python"
fi
if ! command -v "${PYTHON_BIN}" >/dev/null 2>&1; then
    echo "[dev-backend] ERROR: Python not found in PATH." >&2
    exit 1
fi

if ! "${PYTHON_BIN}" -c "import uvicorn" >/dev/null 2>&1; then
    echo "[dev-backend] ERROR: uvicorn not installed." >&2
    echo "  Run: pip install -r requirements.txt" >&2
    exit 1
fi

echo "[dev-backend] Starting uvicorn (hot-reload) on http://localhost:8000"
echo "[dev-backend] Using env: ${BACKEND_DIR}/.env"
echo "[dev-backend] Press Ctrl+C to stop."
echo ""

export PYTHONPATH="${BACKEND_DIR}"
cd "${BACKEND_DIR}"
exec "${PYTHON_BIN}" -m uvicorn app.main:app \
    --reload \
    --host 0.0.0.0 \
    --port 8000 \
    --reload-dir app \
    --reload-dir plugins \
    --reload-dir core_system
