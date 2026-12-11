# Uruchamia API na http://localhost:8000 (dokumentacja: /docs). Nie wymaga aktywacji .venv.
# Zatrzymanie: Ctrl+C
param(
    [int]$Port = 8000
)

$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"
Set-Location $root
& $python -m uvicorn app.api:app --port $Port
