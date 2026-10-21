$ErrorActionPreference = 'Stop'
Write-Host "Xeno frontend clean install" -ForegroundColor Yellow
if (Test-Path node_modules) { Remove-Item -Recurse -Force node_modules }
if (Test-Path package-lock.json) { Remove-Item -Force package-lock.json }
if (Test-Path node_modules\.vite) { Remove-Item -Recurse -Force node_modules\.vite }
npm cache verify
npm install
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
npm run build
Write-Host "Build passed. Starting Vite..." -ForegroundColor Green
npm run dev
