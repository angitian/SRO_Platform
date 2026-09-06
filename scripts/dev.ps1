# ============================================================
# SRO App V2 — Start full dev stack (Windows)
# ============================================================
# Starts in order:
#   1. PostgreSQL dev container (port 5432)
#   2. Backend uvicorn (port 8000) — new window
#   3. Frontend Next.js dev (port 3000) — new window
#
# Usage:  pwsh scripts/dev.ps1
# Stop:   Close the backend/frontend windows, then:
#         docker stop sro-postgresql-dev
# ============================================================

$ErrorActionPreference = "Stop"

$scriptDir = $PSScriptRoot

Write-Host "========================================" -ForegroundColor Cyan
Write-Host " SRO App V2 — Development Stack" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 1. Start PostgreSQL dev container
Write-Host "[dev] Step 1/3: PostgreSQL dev container" -ForegroundColor Yellow
& (Join-Path $scriptDir "dev-db.ps1")
if ($LASTEXITCODE -ne 0) {
    Write-Host "[dev] ERROR: PostgreSQL dev failed to start." -ForegroundColor Red
    exit 1
}
Write-Host ""

# 2. Start backend in a new window
Write-Host "[dev] Step 2/3: Backend (uvicorn :8000) — new window" -ForegroundColor Yellow
Start-Process pwsh -ArgumentList "-NoExit", "-Command", "& '$scriptDir\dev-backend.ps1'"
Start-Sleep -Seconds 3
Write-Host ""

# 3. Start frontend in a new window
Write-Host "[dev] Step 3/3: Frontend (Next.js :3000) — new window" -ForegroundColor Yellow
Start-Process pwsh -ArgumentList "-NoExit", "-Command", "& '$scriptDir\dev-frontend.ps1'"
Start-Sleep -Seconds 2
Write-Host ""

Write-Host "========================================" -ForegroundColor Green
Write-Host " Dev stack started:" -ForegroundColor Green
Write-Host "   PostgreSQL : localhost:5432" -ForegroundColor Green
Write-Host "   Backend    : http://localhost:8000" -ForegroundColor Green
Write-Host "   Frontend   : http://localhost:3000" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "To stop:" -ForegroundColor DarkGray
Write-Host "  1. Close the backend & frontend PowerShell windows" -ForegroundColor DarkGray
Write-Host "  2. docker stop sro-postgresql-dev" -ForegroundColor DarkGray
Write-Host ""
Write-Host "Open http://localhost:3000 in your browser." -ForegroundColor Cyan
