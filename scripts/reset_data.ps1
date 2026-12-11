# Czyści wyniki przed prezentacją: historię zadań (tasks.db), output\ i uploads\.
# Zatrzymuje workery. API trzeba zatrzymać samemu (Ctrl+C), bo trzyma połączenie z bazą.
$root = Split-Path -Parent $PSScriptRoot

if (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) {
    Write-Host "API nadal działa na porcie 8000 - zatrzymaj je (Ctrl+C) i uruchom skrypt ponownie." -ForegroundColor Red
    exit 1
}

& (Join-Path $PSScriptRoot "stop_workers.ps1")
Start-Sleep -Seconds 1

Remove-Item (Join-Path $root "tasks.db*") -ErrorAction Stop
foreach ($dir in "output", "uploads") {
    Get-ChildItem (Join-Path $root $dir) -File -ErrorAction SilentlyContinue | Remove-Item
}
Write-Host "Wyczyszczono tasks.db, output\ i uploads\" -ForegroundColor Green
