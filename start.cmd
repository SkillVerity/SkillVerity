@echo off
rem Opens the API and the website in two windows, then the browser.
cd /d "%~dp0"
start "SkillVerity API" /D backend cmd /k ".venv\Scripts\python -m uvicorn app.main:app --port 8000 --reload"
start "SkillVerity website" /D frontend cmd /k "npm run dev"
timeout /t 8 /nobreak >nul
start http://localhost:3000
