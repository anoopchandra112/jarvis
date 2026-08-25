@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [JARVIS] Creating Python virtual environment...
    python -m venv .venv
    echo [JARVIS] Installing dependencies...
    .\.venv\Scripts\python.exe -m pip install --upgrade pip
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
)

echo [JARVIS] Starting JARVIS 2.0 Autonomous Agent...
.\.venv\Scripts\python.exe -m app.main %*
endlocal
