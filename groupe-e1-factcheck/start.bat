@echo off
rem Demarre le site hors ligne (cache seul). Arret : Ctrl+C.
rem Options transmises au serveur, par exemple : start.bat --port 8001
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv || python -m venv .venv
)
if not exist ".venv\Scripts\python.exe" (
    echo Python 3.12 est introuvable.
    exit /b 1
)
".venv\Scripts\python.exe" -c "import requests" 2>nul || ".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
set PYTHONPATH=src
echo Site : http://127.0.0.1:8000 par defaut (Ctrl+C pour arreter)
".venv\Scripts\python.exe" -m factcheck.server %*
