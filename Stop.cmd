@echo off
cd /d "%~dp0"
docker compose -p lecturelens-ready -f compose.yaml stop
if errorlevel 1 pause
