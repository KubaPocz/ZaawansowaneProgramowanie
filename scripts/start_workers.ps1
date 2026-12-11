# Uruchamia N workerów (konsumerów) w tle. Logi: logs\worker_<n>.log
# Użycie: .\scripts\start_workers.ps1 -Count 10
param(
    [int]$Count = 8
)

$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"
$logs = Join-Path $root "logs"
$pidFile = Join-Path $logs "workers.pid"
New-Item -ItemType Directory -Force $logs | Out-Null

for ($i = 1; $i -le $Count; $i++) {
    $process = Start-Process $python -ArgumentList "-m", "app.worker" -WorkingDirectory $root `
        -RedirectStandardOutput (Join-Path $logs "worker_$i.log") `
        -RedirectStandardError (Join-Path $logs "worker_$i.err") `
        -WindowStyle Hidden -PassThru
    Add-Content $pidFile $process.Id
    Write-Host "Worker $i uruchomiony (PID $($process.Id))"
}
Write-Host "Zatrzymanie: .\scripts\stop_workers.ps1"
