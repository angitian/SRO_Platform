#!/usr/bin/env bash
# ============================================================
# SRO App V2 — Start PostgreSQL dev container (bash/macOS/Linux)
# ============================================================
# Creates a local PostgreSQL 15 container on port 5432 with a
# fresh `sro_app_dev` database. Idempotent — if the container
# already exists it is started instead of recreated.
#
# Usage:  bash scripts/dev-db.sh
# Stop:   docker stop sro-postgresql-dev
# Remove: docker rm -f sro-postgresql-dev
# ============================================================
set -euo pipefail

CONTAINER="sro-postgresql-dev"
DB_NAME="sro_app_dev"
DB_USER="sro_user"
DB_PASS="sro_dev_password"
PORT="5432"

if docker ps -a --filter "name=^/${CONTAINER}$" --format "{{.Names}}" | grep -qx "${CONTAINER}"; then
    STATUS=$(docker inspect --format "{{.State.Status}}" "${CONTAINER}" 2>/dev/null || echo "")
    if [ "${STATUS}" = "running" ]; then
        echo "[dev-db] Container '${CONTAINER}' is already running."
    else
        echo "[dev-db] Starting existing container '${CONTAINER}'..."
        docker start "${CONTAINER}" >/dev/null
        echo "[dev-db] Started."
    fi
else
    echo "[dev-db] Creating PostgreSQL dev container '${CONTAINER}'..."
    docker run -d \
        --name "${CONTAINER}" \
        -e "POSTGRES_DB=${DB_NAME}" \
        -e "POSTGRES_USER=${DB_USER}" \
        -e "POSTGRES_PASSWORD=${DB_PASS}" \
        -p "${PORT}:5432" \
        -v "${CONTAINER}-data:/var/lib/postgresql/data" \
        postgres:15-alpine >/dev/null
    echo "[dev-db] Created and started."
fi

echo "[dev-db] Waiting for PostgreSQL to accept connections..."
READY=false
for i in $(seq 1 30); do
    if docker exec "${CONTAINER}" pg_isready -U "${DB_USER}" -d "${DB_NAME}" >/dev/null 2>&1; then
        READY=true
        break
    fi
    sleep 1
done
if [ "${READY}" != "true" ]; then
    echo "[dev-db] ERROR: PostgreSQL did not become ready in 30s." >&2
    exit 1
fi

echo ""
echo "[dev-db] PostgreSQL dev is ready:"
echo "  Host: localhost"
echo "  Port: ${PORT}"
echo "  DB:   ${DB_NAME}"
echo "  User: ${DB_USER}"
echo "  URL:  postgresql+asyncpg://${DB_USER}:${DB_PASS}@localhost:${PORT}/${DB_NAME}"
echo ""
echo "[dev-db] Schema will be auto-created by the backend on first startup."
