@echo off
rem Builds the website, opens the API and the website in two windows, then the browser.
cd /d "%~dp0"
start "SkillVerity API" /D backend cmd /k ".venv\Scripts\python -m uvicorn app.main:app --port 8000"
start "SkillVerity website" /D frontend cmd /k "npm run build && npm start"
echo Building the website. This takes about a minute, then the browser opens by itself.
:wait
timeout /t 3 /nobreak >nul
curl -s -o nul http://localhost:3000 || goto wait
start http://localhost:3000
