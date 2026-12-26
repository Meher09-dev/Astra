@echo off
cd /d "%~dp0"
where node >nul 2>nul || (echo Install Node.js 20 or newer & pause & exit /b 1)
where python >nul 2>nul || (echo Install Python 3.11+ and add it to PATH & pause & exit /b 1)
python -m venv .venv || goto fail
.venv\Scripts\python -m pip install -r requirements.txt || goto fail
cd frontend
call npm install || goto fail
if not exist .env.local copy .env.example .env.local
echo Done. Run start.bat
pause
exit /b 0
:fail
echo Install failed
pause
exit /b 1
