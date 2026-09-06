# ============================================================
# SRO App V2 — Start PostgreSQL dev container (Windows)
# ============================================================
# Creates a local PostgreSQL 15 container on port 5432 with a
# fresh `sro_app_dev` database. Idempotent — if the container
# already exists it is started instead of recreated.
#
# Usage:  pwsh scripts/dev-db.ps1
# Stop:   docker stop sro-postgresql-dev
# Remove: docker rm -f sro-postgresql-dev
# ============================================================

$ErrorActionPreference = "Stop"

$container = "sro-postgresql-dev"
$dbName    = "sro_app_dev"
$dbUser    = "sro_user"
$dbPass    = "sro_dev_password"
$port      = "5432"

# Check if container already exists (running or stopped)
$exists = docker ps -a --filter "name=^/${container}$" --format "{{.Names}}" 2>$null
if ($exists -eq $container) {
    $status = docker inspect --format "{{.State.Status}}" $container 2>$null
    if ($status -eq "running") {
        Write-Host "[dev-db] Container '$container' is already running." -ForegroundColor Green
    } else {
        Write-Host "[dev-db] Starting existing container '$container'..." -ForegroundColor Yellow
        docker start $container | Out-Null
        Write-Host "[dev-db] Started." -ForegroundColor Green
    }
} else {
    Write-Host "[dev-db] Creating PostgreSQL dev container '$container'..." -ForegroundColor Cyan
    docker run -d `
        --name $container `
        -e "POSTGRES_DB=$dbName" `
        -e "POSTGRES_USER=$dbUser" `
        -e "POSTGRES_PASSWORD=$dbPass" `
        -p "${port}:5432" `
        -v "${container}-data:/var/lib/postgresql/data" `
        postgres:15-alpine | Out-Null
    Write-Host "[dev-db] Created and started." -ForegroundColor Green
}

# Wait for PostgreSQL to be ready
Write-Host "[dev-db] Waiting for PostgreSQL to accept connections..." -ForegroundColor Yellow
$ready = $false
for ($i = 0; $i -lt 30; $i++) {
    $out = docker exec $container pg_isready -U $dbUser -d $dbName 2>$null
    if ($LASTEXITCODE -eq 0) { $ready = $true; break }
    Start-Sleep -Seconds 1
}
if (-not $ready) {
    Write-Host "[dev-db] ERROR: PostgreSQL did not become ready in 30s." -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "[dev-db] PostgreSQL dev is ready:" -ForegroundColor Green
Write-Host "  Host: localhost"
Write-Host "  Port: $port"
Write-Host "  DB:   $dbName"
Write-Host "  User: $dbUser"
Write-Host "  URL:  postgresql+asyncpg://${dbUser}:${dbPass}@localhost:${port}/${dbName}"
Write-Host ""
Write-Host "[dev-db] Schema will be auto-created by the backend on first startup."
Write-Host "[dev-db] To seed OBEC curriculum, run:"
Write-Host "  docker cp obec/obec_curriculum.db sro-backend:/app/obec/ (prod only)"
Write-Host "  python backend/app/migrations/seed_obec_curriculum.py (dev, with venv)"
