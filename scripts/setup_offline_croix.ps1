param(
  [string]$ChatModel = "qwen2.5:7b",
  [string]$VisionModel = "qwen2.5vl:3b"
)
$ErrorActionPreference = "Stop"
Write-Host "Croix offline setup" -ForegroundColor Cyan
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
  Write-Host "Ollama is not installed or not on PATH." -ForegroundColor Yellow
  Write-Host "Install Ollama for Windows, reopen PowerShell, then run this script again."
  exit 1
}
Write-Host "Ollama version:"; ollama --version
Write-Host "Pulling chat model $ChatModel ..." -ForegroundColor Cyan
ollama pull $ChatModel
Write-Host "Pulling vision model $VisionModel ..." -ForegroundColor Cyan
ollama pull $VisionModel
Write-Host "Installed models:" -ForegroundColor Cyan
ollama list
Write-Host "`nCroix .env should contain:" -ForegroundColor Green
Write-Host "CROIX_OFFLINE_MODE=auto"
Write-Host "OLLAMA_ENABLED=true"
Write-Host "OLLAMA_BASE_URL=http://127.0.0.1:11434"
Write-Host "OLLAMA_CHAT_MODEL=$ChatModel"
Write-Host "OLLAMA_VISION_MODEL=$VisionModel"
Write-Host "`nNext: start Croix and run: python .\scripts\offline_smoke.py --chat" -ForegroundColor Green
