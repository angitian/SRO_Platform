# ============================================================
# create-env-production.ps1 - Generate .env.production for SRO App V2
#
# Usage (from repo root):
#   powershell -ExecutionPolicy Bypass -File scripts\create-env-production.ps1
#   powershell -ExecutionPolicy Bypass -File scripts\create-env-production.ps1 -Domain e2e.local
#
# Creates .env.production from .env.production.example, fills in randomly
# generated secrets, and prompts for the beta domain (or uses -Domain).
# NEVER commit the generated file (it is gitignored).
#
# NOTE: ASCII-only on purpose - Windows PowerShell 5.1 parses .ps1 without
# BOM as ANSI, and UTF-8 em-dashes (0x94) become smart quotes that break
# the parser.
# ============================================================
param(
    [string]$Domain = ""
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$example = Join-Path $root ".env.production.example"
$target = Join-Path $root ".env.production"

if (-not (Test-Path $example)) {
    Write-Error ".env.production.example not found at $example"
    exit 1
}

if (Test-Path $target) {
    Write-Host ".env.production already exists at $target - leaving it untouched." -ForegroundColor Yellow
    Write-Host "If you need to regenerate, delete it first."
    exit 0
}

function New-Secret([int]$bytes = 32) {
    # RandomNumberGenerator.Fill is .NET Core+ only - use GetBytes for PS 5.1
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    $buf = New-Object byte[] $bytes
    $rng.GetBytes($buf)
    $rng.Dispose()
    return [Convert]::ToBase64String($buf).TrimEnd('=').Replace('+', '-').Replace('/', '_')
}

$content = Get-Content $example -Raw

# Generate secrets
$postgresPassword = New-Secret 24
$adminPassword    = New-Secret 18   # must be >= 12 chars
$secretKey        = New-Secret 32
$masterSalt       = New-Secret 16
$csrfSecret       = New-Secret 32
$redisPassword    = New-Secret 24

$domain = $Domain
if ([string]::IsNullOrWhiteSpace($domain)) {
    $domain = Read-Host "Beta domain (e.g. beta.kru-platform.com)"
}
if ([string]::IsNullOrWhiteSpace($domain)) {
    Write-Error "BETA_DOMAIN is required."
    exit 1
}

# Replace placeholders
$content = $content -replace "POSTGRES_PASSWORD=.*", "POSTGRES_PASSWORD=$postgresPassword"
$content = $content -replace "POSTGRES_ADMIN_PASSWORD=.*", "POSTGRES_ADMIN_PASSWORD=$adminPassword"
$content = $content -replace "BETA_DOMAIN=.*", "BETA_DOMAIN=$domain"
$content = $content -replace "SECRET_KEY=.*", "SECRET_KEY=$secretKey"
$content = $content -replace "PLATFORM_MASTER_SALT=.*", "PLATFORM_MASTER_SALT=$masterSalt"
$content = $content -replace "CSRF_SECRET=.*", "CSRF_SECRET=$csrfSecret"
$content = $content -replace "REDIS_PASSWORD=.*", "REDIS_PASSWORD=$redisPassword"
$content = $content -replace "REDIS_URL=.*", "REDIS_URL=redis://:$redisPassword@redis:6379/0"

# Docker compose env_file entries must be simple KEY=VALUE lines - strip any
# inline comments and surrounding quotes from the generated file.
$lines = $content -split "`n" | ForEach-Object {
    $line = $_
    if ($line -match '^\s*#') { return $line }  # keep comments
    $line = $line -replace '\s*#.*$', ''        # strip inline comments
    $line.Trim()
}
$lines | Set-Content $target -Encoding utf8

Write-Host ""
Write-Host ".env.production generated at $target" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "  1. Place your TLS certs at frontend/ssl/fullchain.pem and frontend/ssl/privkey.pem"
Write-Host "  2. Edit .env.production to set GOOGLE_CLIENT_ID/GOOGLE_CLIENT_SECRET (Google login)"
Write-Host "  3. Optionally set SENTRY_DSN / NEXT_PUBLIC_SENTRY_DSN for error tracking"
Write-Host "  4. Build & start (must pass --env-file so compose interpolates .env.production):"
Write-Host "       docker compose --env-file .env.production up -d --build"
Write-Host ""
Write-Host "Admin login on a fresh volume: admin@sro.app (password is your POSTGRES_ADMIN_PASSWORD)" -ForegroundColor Yellow
Write-Host "  -> keep it secret; change it after first login via the UI if desired."
