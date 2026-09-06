# ============================================================
# SRO App V2 — Start frontend dev server (Windows)
# ============================================================
# Runs Next.js dev server on http://localhost:3000 with hot-reload.
# Reads config from frontend/.env.local (NEXT_PUBLIC_API_URL empty
# → relative /api/v1 → Next.js rewrites → http://localhost:8000)
#
# Prerequisites:
#   1. Node.js 18+ and npm
#   2. frontend/node_modules installed (npm install in frontend/)
#   3. scripts/dev-backend.ps1 running (backend on :8000)
#
# Usage:  pwsh scripts/dev-frontend.ps1
# Stop:   Ctrl+C
# ============================================================

$ErrorActionPreference = "Stop"

$projectRoot  = Split-Path -Parent $PSScriptRoot
$frontendDir  = Join-Path $projectRoot "frontend"

# Verify frontend dir
if (-not (Test-Path $frontendDir)) {
    Write-Host "[dev-frontend] ERROR: frontend/ directory not found." -ForegroundColor Red
    exit 1
}

# Verify node_modules
$nodeModules = Join-Path $frontendDir "node_modules"
if (-not (Test-Path $nodeModules)) {
    Write-Host "[dev-frontend] node_modules not found. Running npm install..." -ForegroundColor Yellow
    Set-Location $frontendDir
    npm install
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[dev-frontend] ERROR: npm install failed." -ForegroundColor Red
        exit 1
    }
}

# Verify .env.local
$envLocal = Join-Path $frontendDir ".env.local"
if (-not (Test-Path $envLocal)) {
    Write-Host "[dev-frontend] WARNING: frontend/.env.local not found." -ForegroundColor Yellow
    Write-Host "  Copy frontend/.env.local.example to frontend/.env.local" -ForegroundColor Yellow
}

Write-Host "[dev-frontend] Starting Next.js dev server on http://localhost:3000" -ForegroundColor Cyan
Write-Host "[dev-frontend] API proxy: /api/* → http://localhost:8000 (Next.js rewrites)" -ForegroundColor DarkGray
Write-Host "[dev-frontend] Press Ctrl+C to stop." -ForegroundColor DarkGray
Write-Host ""

Set-Location $frontendDir
npm run dev
