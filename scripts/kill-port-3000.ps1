$conns = Get-NetTCPConnection -LocalPort 3000 -State Listen -ErrorAction SilentlyContinue
if ($conns) {
    $conns | ForEach-Object {
        try {
            Stop-Process -Id $_.OwningProcess -Force -ErrorAction Stop
            Write-Host ("Killed PID " + $_.OwningProcess)
        } catch {
            Write-Host ("Failed to kill PID " + $_.OwningProcess + ": " + $_.Exception.Message)
        }
    }
    Start-Sleep -Seconds 2
}
$count = (Get-NetTCPConnection -LocalPort 3000 -State Listen -ErrorAction SilentlyContinue | Measure-Object).Count
Write-Host ("Remaining listeners on 3000: " + $count)
