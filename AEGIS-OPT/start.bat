@echo off
cd /d "%~dp0"
start "CRISISIQ API" cmd /k ".venv\Scripts\python -m uvicorn main:app --app-dir backend --port 8000"
start "CRISISIQ Web" cmd /k "cd frontend && npm run dev"
echo App: http://localhost:3000   API docs: http://localhost:8000/docs
pause
