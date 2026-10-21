$ErrorActionPreference = "Stop"
Write-Host "Croix offline Ollama setup" -ForegroundColor Cyan
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
    Write-Host "Ollama is not installed. Install it from the official Ollama Windows installer, then reopen PowerShell." -ForegroundColor Yellow
    exit 1
}
Write-Host "Pulling Qwen2.5 7B for offline text..." -ForegroundColor Green
ollama pull qwen2.5:7b
Write-Host "Pulling Qwen2.5-VL 3B for offline image understanding..." -ForegroundColor Green
ollama pull qwen2.5vl:3b
Write-Host "Installed models:" -ForegroundColor Green
ollama list
Write-Host "Testing local server..." -ForegroundColor Green
try {
  $r = Invoke-RestMethod -Method Get -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 5
  Write-Host "Ollama API is reachable." -ForegroundColor Green
} catch {
  Write-Host "Ollama API is not reachable yet. Start the Ollama app/service and retry." -ForegroundColor Yellow
}
Write-Host "Set these values in .env:" -ForegroundColor Cyan
Write-Host "CROIX_OFFLINE_MODE=auto"
Write-Host "OLLAMA_ENABLED=true"
Write-Host "OLLAMA_BASE_URL=http://127.0.0.1:11434"
Write-Host "OLLAMA_CHAT_MODEL=qwen2.5:7b"
Write-Host "OLLAMA_VISION_MODEL=qwen2.5vl:3b"
