# JARVIS PowerShell Launcher
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir

$VenvPython = Join-Path $ScriptDir ".venv\Scripts\python.exe"

if (-not (Test-Path $VenvPython)) {
    Write-Host "[JARVIS] Initializing virtual environment..." -ForegroundColor Cyan
    python -m venv .venv
    Write-Host "[JARVIS] Installing dependencies..." -ForegroundColor Cyan
    & $VenvPython -m pip install --upgrade pip
    & $VenvPython -m pip install -r requirements.txt
}

Write-Host "[JARVIS] Starting JARVIS 2.0 Autonomous Agent..." -ForegroundColor Green
& $VenvPython -m app.main $args
