@echo off
setlocal
cd /d "%~dp0"
set "LECTURELENS_PORT=7861"
if not exist "%USERPROFILE%\.lecturelens\gemini.key" (
  echo Gemini key file missing. Use Start-Local.cmd for local inference.
  pause
  exit /b 1
)
docker info >nul 2>&1
if errorlevel 1 (
  echo Start Docker Desktop and wait for the engine, then try again.
  pause
  exit /b 1
)
echo Preparing LectureLens. First launch downloads dependencies and models.
docker compose -p lecturelens-ready -f compose.cloud.yaml up -d --build
if errorlevel 1 goto fail
echo Waiting for the app. The first model download can take several minutes.
for /L %%i in (1,1,180) do (
  curl.exe -fs --max-time 2 http://127.0.0.1:7861/api/health >nul 2>&1 && goto ready
  timeout /t 5 /nobreak >nul
)
:fail
docker compose -p lecturelens-ready -f compose.cloud.yaml logs --tail 25
pause
exit /b 1
:ready
start "" "http://127.0.0.1:7861"
