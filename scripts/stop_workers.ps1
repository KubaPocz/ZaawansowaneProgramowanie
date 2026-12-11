# Zatrzymuje workery uruchomione przez start_workers.ps1
$pidFile = Join-Path (Split-Path -Parent $PSScriptRoot) "logs\workers.pid"
if (-not (Test-Path $pidFile)) {
    Write-Host "Brak uruchomionych workerów"
    exit 0
}
foreach ($workerPid in Get-Content $pidFile) {
    try {
        Stop-Process -Id $workerPid -ErrorAction Stop
        Write-Host "Zatrzymano worker PID $workerPid"
    } catch {}
}
Remove-Item $pidFile
