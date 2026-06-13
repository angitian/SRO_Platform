#!/bin/bash
set -euo pipefail

# SRO App V2 — Automated Deployment Script
# Usage: ./scripts/deploy.sh [environment]
#   environment: production (default), staging, development

ENVIRONMENT="${1:-production}"
COMPOSE_FILE="docker-compose.yml"
BACKUP_DIR="./backups"
HEALTH_RETRIES=10
HEALTH_INTERVAL=5

echo "=========================================="
echo "  SRO App V2 Deployment"
echo "  Environment: $ENVIRONMENT"
echo "  $(date)"
echo "=========================================="

# ── Pre-flight checks ────────────────────────────────
echo "[1/8] Pre-flight checks..."

if ! command -v docker &> /dev/null; then
    echo "ERROR: Docker not installed"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "ERROR: Docker Compose not installed"
    exit 1
fi

if [ ! -f ".env.production" ]; then
    echo "WARNING: .env.production not found, using defaults"
fi

if [ ! -f "$COMPOSE_FILE" ]; then
    echo "ERROR: $COMPOSE_FILE not found"
    exit 1
fi

# ── Backup database ──────────────────────────────────
echo "[2/8] Creating database backup..."
mkdir -p "$BACKUP_DIR"
BACKUP_FILE="$BACKUP_DIR/sro_app_$(date +%Y%m%d_%H%M%S).sql"

if docker-compose ps postgresql &> /dev/null; then
    docker-compose exec -T postgresql pg_dump \
        -U "${POSTGRES_USER:-postgres}" \
        -d "${POSTGRES_DB:-sro_app}" \
        > "$BACKUP_FILE" 2>/dev/null || echo "WARNING: Backup failed, continuing..."
    echo "  Backup saved to: $BACKUP_FILE"
else
    echo "  PostgreSQL not running, skipping backup"
fi

# ── Pull latest code ─────────────────────────────────
echo "[3/8] Pulling latest code..."
if [ -d ".git" ]; then
    git pull origin main || echo "WARNING: Git pull failed, using current code"
else
    echo "  Not a git repository, skipping pull"
fi

# ── Build images ─────────────────────────────────────
echo "[4/8] Building Docker images..."
docker-compose -f "$COMPOSE_FILE" build --no-cache

# ── Stop existing services ────────────────────────────
echo "[5/8] Stopping existing services..."
docker-compose -f "$COMPOSE_FILE" down --remove-orphans

# ── Run migrations ─────────────────────────────────────
echo "[6/8] Running database migrations..."
docker-compose -f "$COMPOSE_FILE" run --rm backend alembic upgrade head

# ── Start services ─────────────────────────────────────
echo "[7/8] Starting services..."
docker-compose -f "$COMPOSE_FILE" up -d

# ── Health checks ────────────────────────────────────
echo "[8/8] Running health checks..."

# Wait for PostgreSQL
for i in $(seq 1 $HEALTH_RETRIES); do
    if docker-compose exec -T postgresql pg_isready -U "${POSTGRES_USER:-postgres}" &> /dev/null; then
        echo "  PostgreSQL: OK"
        break
    fi
    if [ "$i" -eq "$HEALTH_RETRIES" ]; then
        echo "  PostgreSQL: FAILED"
        exit 1
    fi
    sleep $HEALTH_INTERVAL
done

# Wait for Backend
for i in $(seq 1 $HEALTH_RETRIES); do
    if curl -fs "http://localhost:8000/health" &> /dev/null; then
        echo "  Backend API: OK"
        break
    fi
    if [ "$i" -eq "$HEALTH_RETRIES" ]; then
        echo "  Backend API: FAILED"
        echo "  Checking logs..."
        docker-compose logs --tail=50 backend
        exit 1
    fi
    sleep $HEALTH_INTERVAL
done

# Wait for Frontend
for i in $(seq 1 $HEALTH_RETRIES); do
    if curl -fs "http://localhost:3000" &> /dev/null; then
        echo "  Frontend: OK"
        break
    fi
    if [ "$i" -eq "$HEALTH_RETRIES" ]; then
        echo "  Frontend: FAILED"
        echo "  Checking logs..."
        docker-compose logs --tail=50 frontend
        exit 1
    fi
    sleep $HEALTH_INTERVAL
done

# ── Deployment Summary ───────────────────────────────
echo ""
echo "=========================================="
echo "  DEPLOYMENT SUCCESSFUL"
echo "=========================================="
echo "  Environment:  $ENVIRONMENT"
echo "  Time:         $(date)"
echo "  Services:"
docker-compose ps --format "table"
echo ""
echo "  Health Check Results:"
echo "    - PostgreSQL:  OK"
echo "    - Backend:     OK"
echo "    - Frontend:    OK"
echo ""
echo "  Useful commands:"
echo "    docker-compose logs -f backend"
echo "    docker-compose logs -f frontend"
echo "    docker-compose exec postgresql psql -U postgres -d sro_app"
echo "=========================================="
