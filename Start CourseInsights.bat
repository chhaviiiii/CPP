@echo off
REM CourseInsights for Windows: double-click to start. Needs Docker Desktop.
cd /d "%~dp0"
set URL=http://127.0.0.1:8765
echo Starting CourseInsights...

where docker >nul 2>&1
if errorlevel 1 (
  echo Docker Desktop is not installed. Get it from https://www.docker.com/products/docker-desktop/
  pause & exit /b 1
)
docker info >nul 2>&1
if errorlevel 1 (
  echo Opening Docker Desktop...
  start "" "C:\Program Files\Docker\Docker\Docker Desktop.exe"
  for /l %%i in (1,1,60) do (
    docker info >nul 2>&1 && goto running
    timeout /t 2 /nobreak >nul
  )
  echo Docker Desktop did not start. Open it, wait for "Engine running", then try again.
  pause & exit /b 1
)
:running
echo Building and starting (the first time takes a few minutes)...
docker compose up -d --build
if errorlevel 1 ( echo Something went wrong. & pause & exit /b 1 )
for /l %%i in (1,1,60) do (
  curl -fs %URL%/health >nul 2>&1 && goto ready
  timeout /t 2 /nobreak >nul
)
:ready
start "" %URL%
echo CourseInsights is running at %URL%
echo Stop it any time from Docker Desktop (Containers - courseinsights - Stop).
pause
