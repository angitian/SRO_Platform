#!/usr/bin/env bash
# ============================================================
# SRO App V2 — Start frontend dev server (bash)
# ============================================================
# Runs Next.js dev server on http://localhost:3000 with hot-reload.
# Reads config from frontend/.env.local (NEXT_PUBLIC_API_URL empty
# → relative /api/v1 → Next.js rewrites → http://localhost:8000)
#
# Prerequisites:
#   1. Node.js 18+ and npm
#   2. frontend/node_modules installed (npm install in frontend/)
#   3. bash scripts/dev-backend.sh running (backend on :8000)
#
# Usage:  bash scripts/dev-frontend.sh
# Stop:   Ctrl+C
# ============================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
FRONTEND_DIR="${PROJECT_ROOT}/frontend"

if [ ! -d "${FRONTEND_DIR}" ]; then
    echo "[dev-frontend] ERROR: frontend/ directory not found." >&2
    exit 1
fi

if [ ! -d "${FRONTEND_DIR}/node_modules" ]; then
    echo "[dev-frontend] node_modules not found. Running npm install..."
    cd "${FRONTEND_DIR}"
    npm install
fi

if [ ! -f "${FRONTEND_DIR}/.env.local" ]; then
    echo "[dev-frontend] WARNING: frontend/.env.local not found."
    echo "  Copy frontend/.env.local.example to frontend/.env.local"
fi

echo "[dev-frontend] Starting Next.js dev server on http://localhost:3000"
echo "[dev-frontend] API proxy: /api/* → http://localhost:8000 (Next.js rewrites)"
echo "[dev-frontend] Press Ctrl+C to stop."
echo ""

cd "${FRONTEND_DIR}"
exec npm run dev
