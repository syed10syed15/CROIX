$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

if (!(Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Missing .venv. Run: python -m venv .venv" -ForegroundColor Yellow
    exit 1
}
if (!(Test-Path "apps\web\node_modules")) {
    Write-Host "Missing frontend dependencies. Run: npm --prefix apps/web ci --ignore-scripts" -ForegroundColor Yellow
    exit 1
}
if (!(Test-Path ".env")) {
    Write-Host "Missing .env. Copy .env.example to .env and add your keys/settings." -ForegroundColor Yellow
    exit 1
}

Write-Host "Starting Croix backend on http://127.0.0.1:8000" -ForegroundColor Green
Start-Process powershell -ArgumentList '-NoExit','-Command',"Set-Location '$root'; .\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir apps/api --reload --host 127.0.0.1 --port 8000"
Start-Sleep -Seconds 2
Write-Host "Starting Croix frontend on http://127.0.0.1:5173" -ForegroundColor Green
Start-Process powershell -ArgumentList '-NoExit','-Command',"Set-Location '$root'; npm --prefix apps/web run dev -- --host 127.0.0.1 --port 5173"
Start-Sleep -Seconds 2
Start-Process "http://127.0.0.1:5173"
