@echo off
setlocal enabledelayedexpansion

REM IOI Calculator launcher for Windows.
REM Double-click to install (first run) and start backend + frontend, then open browser.

set "DIR=%~dp0"
set "APP=%DIR%app"

if not exist "%APP%" (
  echo ERROR: 'app' folder not found next to this launcher.
  echo Expected: %APP%
  pause
  exit /b 1
)

cd /d "%APP%"

echo ===============================================
echo   IOI Calculator - starting local servers
echo   Folder: %APP%
echo ===============================================
echo.

REM ---------- Required tool check ----------
set "MISSING="
where node >nul 2>&1 || set "MISSING=!MISSING! node"
where npm  >nul 2>&1 || set "MISSING=!MISSING! npm"

REM Find a working Python (prefer "py -3", fallback to "python")
set "PYBIN="
where py >nul 2>&1 && (
  py -3 -c "import sys; raise SystemExit(0 if sys.version_info[:2] >= (3,10) else 1)" >nul 2>&1 && set "PYBIN=py -3"
)
if "!PYBIN!"=="" (
  where python >nul 2>&1 && (
    python -c "import sys; raise SystemExit(0 if sys.version_info[:2] >= (3,10) else 1)" >nul 2>&1 && set "PYBIN=python"
  )
)
if "!PYBIN!"=="" set "MISSING=!MISSING! python(>=3.10)"

if not "!MISSING!"=="" (
  echo ERROR: missing required tools:!MISSING!
  echo.
  echo Please install:
  echo   - Node.js  ^(^>= 20^):    https://nodejs.org/
  echo   - Python   ^(^>= 3.10^):  https://www.python.org/downloads/
  echo     ^(check "Add Python to PATH" during install^)
  echo   - Ollama:               https://ollama.com/download
  echo     after install, run in any terminal:  ollama pull llama3.2:3b
  echo.
  pause
  exit /b 1
)

REM ---------- Install step (idempotent) ----------

REM 1) Root npm deps
if not exist "node_modules" (
  echo ^>^> Installing root npm dependencies...
  call npm install
  if errorlevel 1 goto :err
)

REM 2) Frontend npm deps
if not exist "frontend\node_modules" (
  echo ^>^> Installing frontend npm dependencies...
  pushd frontend
  call npm install
  if errorlevel 1 (popd & goto :err)
  popd
)

REM 3) Backend Python venv
set "VENV=backend\.venv"
set "PIPEXE=%VENV%\Scripts\pip.exe"
set "PYEXE=%VENV%\Scripts\python.exe"
set "UVI=%VENV%\Scripts\uvicorn.exe"

if not exist "%UVI%" (
  if not exist "%PYEXE%" (
    echo ^>^> Creating Python virtual environment...
    !PYBIN! -m venv "%VENV%"
    if errorlevel 1 goto :err
  )
  if not exist "%PIPEXE%" (
    echo ^>^> Bootstrapping pip inside venv...
    "%PYEXE%" -m ensurepip --upgrade
    if errorlevel 1 goto :err
  )
  echo ^>^> Installing backend Python dependencies...
  "%PYEXE%" -m pip install --upgrade pip setuptools wheel >nul
  "%PIPEXE%" install -r backend\requirements.txt pypdf
  if errorlevel 1 goto :err
)

REM ---------- Run ----------
echo.
echo ^>^> Launching backend ^(port 8000^) and frontend ^(port 3000^)...
echo ^>^> Two console windows will open. Browser will open automatically.
echo ^>^> Close both new windows to stop the servers.
echo.

REM Start backend in its own window (cd into backend dir, run uvicorn)
start "IOI Backend"  cmd /k "cd /d "%APP%\backend" && "%APP%\%VENV%\Scripts\uvicorn.exe" server:app --reload --port 8000"

REM Start frontend in its own window
start "IOI Frontend" cmd /k "cd /d "%APP%\frontend" && npm run dev"

REM Wait for boot, then open browser
timeout /t 8 /nobreak >nul
start "" http://localhost:3000

echo.
echo Servers are starting in their own windows.
echo You can close this launcher window now.
echo.
pause
exit /b 0

:err
echo.
echo ERROR during install. See messages above.
pause
exit /b 1
