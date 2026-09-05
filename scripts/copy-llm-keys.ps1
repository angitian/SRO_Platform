# ============================================================
# copy-llm-keys.ps1 - Copy LLM API keys from .env to .env.production
# (values are never printed to the console)
# ============================================================
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$src = Join-Path $root ".env"
$dst = Join-Path $root ".env.production"

if (-not (Test-Path $src)) { Write-Error ".env not found"; exit 1 }
if (-not (Test-Path $dst)) { Write-Error ".env.production not found - run create-env-production.ps1 first"; exit 1 }

$envMap = @{}
Get-Content $src | ForEach-Object {
    if ($_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)\s*$') {
        $envMap[$matches[1]] = $matches[2]
    }
}

$target = Get-Content $dst -Raw
$copied = @()
foreach ($key in @('GEMINI_API_KEY', 'OPENAI_API_KEY', 'ANTHROPIC_API_KEY')) {
    if ($envMap.ContainsKey($key) -and -not [string]::IsNullOrWhiteSpace($envMap[$key])) {
        $pat = '(?m)^#?\s*' + [regex]::Escape($key) + '=.*'
        if ($target -match '(?m)^#?\s*' + [regex]::Escape($key) + '=') {
            $target = $target -replace $pat, ($key + '=' + $envMap[$key])
            Write-Host ("replaced existing line for " + $key)
        } else {
            $target += "`n" + $key + '=' + $envMap[$key]
            Write-Host ("appended new line for " + $key)
        }
        $copied += $key
    } else {
        Write-Host ("SKIPPED " + $key + " (missing/empty in .env)")
    }
}
Set-Content $dst -Value $target -Encoding ascii

Write-Host "Copied LLM keys into .env.production (values hidden): $($copied -join ', ')"
