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

if (-not (Test-Path $python)) {
    Write-Host "Brak .venv - najpierw: python -m venv .venv; .\.venv\Scripts\python.exe -m pip install -r requirements.txt" -ForegroundColor Red
    exit 1
}
if (-not (Test-NetConnection localhost -Port 5672 -InformationLevel Quiet -WarningAction SilentlyContinue)) {
    Write-Host "RabbitMQ nie odpowiada na porcie 5672. Workery będą czekać, aż wstanie." -ForegroundColor Yellow
    Write-Host "Uruchom go: docker compose up -d" -ForegroundColor Yellow
}

$env:PYTHONIOENCODING = "utf-8"  # logi zawsze w UTF-8 (czytaj: Get-Content -Encoding utf8)
$started = @()
for ($i = 1; $i -le $Count; $i++) {
    $process = Start-Process $python -ArgumentList "-m", "app.worker" -WorkingDirectory $root `
        -RedirectStandardOutput (Join-Path $logs "worker_$i.log") `
        -RedirectStandardError (Join-Path $logs "worker_$i.err") `
        -WindowStyle Hidden -PassThru
    Add-Content $pidFile $process.Id
    $started += [pscustomobject]@{ Number = $i; Process = $process }
}

# Sprawdzenie, czy workery nie padły od razu przy starcie (np. błąd w kodzie albo brak modelu)
Start-Sleep -Seconds 3
foreach ($worker in $started) {
    if ($worker.Process.HasExited) {
        Write-Host "Worker $($worker.Number) PADŁ przy starcie - zobacz logs\worker_$($worker.Number).err" -ForegroundColor Red
    } else {
        Write-Host "Worker $($worker.Number) działa (PID $($worker.Process.Id))"
    }
}
Write-Host "Zatrzymanie: .\scripts\stop_workers.ps1"
