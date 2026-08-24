# Convert selected lesson-plan DOCX files to PDF using Word COM automation.
# Creates paired .docx + .pdf files for the lesson-plan benchmark.
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File scripts\convert_docx_to_pdf.ps1 -DataDir "PATH"
#
# Output: PDFs are written next to the DOCX files.

param(
    [string]$DataDir = "",
    [int]$MaxFiles = 5
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot

if ($DataDir -eq "") {
    # Auto-detect: find the lesson-plan directory under test data
    $candidates = Get-ChildItem -LiteralPath (Join-Path $root "data") -Directory -ErrorAction SilentlyContinue
    if (-not $candidates) {
        $candidates = Get-ChildItem -LiteralPath $root -Directory -ErrorAction SilentlyContinue
    }
    # Find directory containing files matching the lesson-plan pattern
    $found = $null
    foreach ($d in (Get-ChildItem -LiteralPath $root -Directory -Recurse -Depth 2 -ErrorAction SilentlyContinue)) {
        $plans = Get-ChildItem -LiteralPath $d.FullName -Filter "*.docx" -ErrorAction SilentlyContinue
        if ($plans.Count -ge 5) {
            $found = $d.FullName
            break
        }
    }
    if ($found) { $DataDir = $found } else { Write-Error "No DataDir provided and auto-detect failed."; exit 1 }
}

if (-not (Test-Path $DataDir)) {
    Write-Error "Directory not found: $DataDir"
    exit 1
}

# Select .docx files, smallest first for speed.
$files = Get-ChildItem -LiteralPath $DataDir -Filter "*.docx" |
    Sort-Object Length |
    Select-Object -First $MaxFiles

if ($files.Count -eq 0) {
    Write-Error "No .docx files found in $DataDir"
    exit 1
}

Write-Host "Converting $($files.Count) DOCX files to PDF..."
Write-Host "Output directory: $DataDir"
Write-Host ""

$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0  # wdAlertsNone

try {
    foreach ($file in $files) {
        $pdfPath = [System.IO.Path]::ChangeExtension($file.FullName, ".pdf")
        if (Test-Path $pdfPath) {
            Write-Host "SKIP (already exists): $($file.Name)"
            continue
        }
        Write-Host "Converting: $($file.Name) ($([math]::Round($file.Length / 1MB, 1)) MB)..."
        try {
            $doc = $word.Documents.Open($file.FullName, $false, $true)  # ReadOnly
            # 17 = wdFormatPDF
            $doc.SaveAs([ref]$pdfPath, [ref]17)
            $doc.Close($false)
            Write-Host "  OK -> $([System.IO.Path]::GetFileName($pdfPath))"
        } catch {
            Write-Host "  FAIL: $_"
        }
    }
} finally {
    $word.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
}

Write-Host ""
Write-Host "Done. PDF files created in: $DataDir"
