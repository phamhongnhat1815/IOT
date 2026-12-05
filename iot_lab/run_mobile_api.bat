@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" -X utf8 -m uvicorn mobile_api:app --host 0.0.0.0 --port 8000 --no-access-log
