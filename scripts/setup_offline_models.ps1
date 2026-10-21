param([string]$ChatModel='qwen2.5:7b',[string]$VisionModel='qwen2.5vl:3b',[switch]$SkipVision)
$ErrorActionPreference='Stop'
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {throw 'Install Ollama from https://ollama.com/download/windows and reopen PowerShell.'}
try {$null=Invoke-RestMethod 'http://127.0.0.1:11434/api/tags'} catch {throw 'Start Ollama first (Ollama desktop app, or ollama serve in another terminal).'}
& ollama pull $ChatModel
if ($LASTEXITCODE -ne 0) {throw 'Text-model download failed. Check the model tag and available disk space.'}
if (-not $SkipVision) {& ollama pull $VisionModel; if ($LASTEXITCODE -ne 0) {throw 'Vision-model download failed.'}}
$names=(Invoke-RestMethod 'http://127.0.0.1:11434/api/tags').models.name
$names | ForEach-Object {Write-Host $_}
if ($names -notcontains $ChatModel) {throw "The exact tag $ChatModel is missing."}
Write-Host 'Model installed. Set the matching OLLAMA_CHAT_MODEL in your real .env, restart the API, select Offline Only, then run python scripts/test_offline_stack.py.'
