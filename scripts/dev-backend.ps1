# ============================================================
# SRO App V2 — Start backend dev server (Windows)
# ============================================================
# Runs uvicorn with hot-reload on http://localhost:8000
# Reads config from backend/.env (PostgreSQL dev + COOKIE_SECURE=false)
#
# Prerequisites:
#   1. scripts/dev-db.ps1  (PostgreSQL dev container running)
#   2. Python 3.11+ with requirements installed
#      (pip install -r requirements.txt from project root)
#
# Usage:  pwsh scripts/dev-backend.ps1
# Stop:   Ctrl+C
# ============================================================

$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$backendDir  = Join-Path $projectRoot "backend"

# Verify backend/.env exists
$envFile = Join-Path $backendDir ".env"
if (-not (Test-Path $envFile)) {
    Write-Host "[dev-backend] ERROR: backend/.env not found." -ForegroundColor Red
    Write-Host "  Copy backend/.env.example to backend/.env and fill in values." -ForegroundColor Yellow
    exit 1
}

# Verify requirements are installed
$python = (Get-Command python -ErrorAction SilentlyContinue) ?? (Get-Command python3 -ErrorAction SilentlyContinue)
if (-not $python) {
    Write-Host "[dev-backend] ERROR: Python not found in PATH." -ForegroundColor Red
    exit 1
}

# Check that uvicorn is importable
& $python.Source -c "import uvicorn" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "[dev-backend] ERROR: uvicorn not installed." -ForegroundColor Red
    Write-Host "  Run: pip install -r requirements.txt" -ForegroundColor Yellow
    exit 1
}

Write-Host "[dev-backend] Starting uvicorn (hot-reload) on http://localhost:8000" -ForegroundColor Cyan
Write-Host "[dev-backend] Using env: $envFile" -ForegroundColor DarkGray
Write-Host "[dev-backend] Press Ctrl+C to stop." -ForegroundColor DarkGray
Write-Host ""

# PYTHONPATH must include the backend dir so `app` is importable
$env:PYTHONPATH = $backendDir
Set-Location $backendDir
& $python.Source -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 --reload-dir app --reload-dir plugins --reload-dir core_system
