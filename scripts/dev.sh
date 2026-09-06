#!/usr/bin/env bash
# ============================================================
# SRO App V2 — Start full dev stack (bash)
# ============================================================
# Starts in order:
#   1. PostgreSQL dev container (port 5432)
#   2. Backend uvicorn (port 8000) — background
#   3. Frontend Next.js dev (port 3000) — foreground
#
# Usage:  bash scripts/dev.sh
# Stop:   Ctrl+C (stops frontend), then kill backend, then:
#         docker stop sro-postgresql-dev
# ============================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "========================================"
echo " SRO App V2 — Development Stack"
echo "========================================"
echo ""

# 1. Start PostgreSQL dev container
echo "[dev] Step 1/3: PostgreSQL dev container"
bash "${SCRIPT_DIR}/dev-db.sh"
echo ""

# 2. Start backend in background
echo "[dev] Step 2/3: Backend (uvicorn :8000) — background"
bash "${SCRIPT_DIR}/dev-backend.sh" &
BACKEND_PID=$!
echo "[dev] Backend PID: ${BACKEND_PID}"
sleep 3
echo ""

# 3. Start frontend in foreground
echo "[dev] Step 3/3: Frontend (Next.js :3000) — foreground"
echo "========================================"
echo " Dev stack started:"
echo "   PostgreSQL : localhost:5432"
echo "   Backend    : http://localhost:8000 (PID ${BACKEND_PID})"
echo "   Frontend   : http://localhost:3000"
echo "========================================"
echo "To stop: Ctrl+C (frontend), then kill ${BACKEND_PID}, then docker stop sro-postgresql-dev"
echo ""

# Trap Ctrl+C to also kill backend
cleanup() {
    echo ""
    echo "[dev] Stopping backend (PID ${BACKEND_PID})..."
    kill "${BACKEND_PID}" 2>/dev/null || true
    echo "[dev] Tip: docker stop sro-postgresql-dev to stop the database."
}
trap cleanup EXIT INT TERM

bash "${SCRIPT_DIR}/dev-frontend.sh"
