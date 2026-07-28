@echo off
setlocal enabledelayedexpansion
title SR Marble — Development Startup
color 0F

:: ============================================================
::  SR Marble Visualization Platform — Development Launcher
:: ============================================================

set "ROOT=%~dp0"
set "BACKEND_DIR=%ROOT%backend"
set "FRONTEND_DIR=%ROOT%frontend"
set "LOGS_DIR=%ROOT%logs"
set "BACKEND_PORT=8000"
set "FRONTEND_PORT=3000"
set "HEALTH_URL=http://127.0.0.1:%BACKEND_PORT%/api/v1/health"
set "FRONTEND_URL=http://127.0.0.1:%FRONTEND_PORT%"

:: ============================================================
::  Banner
:: ============================================================
echo.
echo ========================================================
echo    SR Marble Visualization Platform
echo    Development Startup
echo ========================================================
echo.

:: ============================================================
::  Create logs directory
:: ============================================================
if not exist "%LOGS_DIR%" mkdir "%LOGS_DIR%"
echo [%date% %time%] Startup initiated >> "%LOGS_DIR%\startup.log"

:: ============================================================
::  Step 1 — Environment Checks
:: ============================================================
echo  Checking Environment...
echo.

:: Python
python --version >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo  [X]  Python is NOT installed or not on PATH.
    echo       Install Python 3.10+ from https://www.python.org/downloads/
    echo.
    echo [%date% %time%] FAIL: Python not found >> "%LOGS_DIR%\startup.log"
    goto :fail
)
for /f "tokens=2 delims= " %%v in ('python --version 2^>^&1') do set "PY_VER=%%v"
echo  [OK]  Python %PY_VER%

:: Node.js
node --version >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo  [X]  Node.js is NOT installed or not on PATH.
    echo       Install Node.js 18+ from https://nodejs.org/
    echo.
    echo [%date% %time%] FAIL: Node.js not found >> "%LOGS_DIR%\startup.log"
    goto :fail
)
for /f "tokens=*" %%v in ('node --version 2^>^&1') do set "NODE_VER=%%v"
echo  [OK]  Node.js %NODE_VER%

:: npm
call npm.cmd --version >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo  [X]  npm is NOT installed or not on PATH.
    echo.
    echo [%date% %time%] FAIL: npm not found >> "%LOGS_DIR%\startup.log"
    goto :fail
)
for /f "tokens=*" %%v in ('npm.cmd --version 2^>^&1') do set "NPM_VER=%%v"
echo  [OK]  npm %NPM_VER%

:: Backend virtual environment
if not exist "%BACKEND_DIR%\.venv\Scripts\activate.bat" (
    echo  [X]  Backend virtual environment not found.
    echo       Run: cd backend ^&^& python -m venv .venv
    echo.
    echo [%date% %time%] FAIL: .venv not found >> "%LOGS_DIR%\startup.log"
    goto :fail
)
echo  [OK]  Backend virtual environment

:: Frontend node_modules
if not exist "%FRONTEND_DIR%\node_modules" (
    echo  [!]  Frontend node_modules missing. Installing...
    echo.
    pushd "%FRONTEND_DIR%"
    call npm.cmd install
    popd
    if not exist "%FRONTEND_DIR%\node_modules" (
        echo  [X]  npm install failed.
        echo [%date% %time%] FAIL: npm install failed >> "%LOGS_DIR%\startup.log"
        goto :fail
    )
)
echo  [OK]  Frontend dependencies

:: Storage directory
if not exist "%ROOT%tmp\storage" mkdir "%ROOT%tmp\storage"
echo  [OK]  Storage directory

echo.
echo  All checks passed.
echo.
echo [%date% %time%] Environment checks passed >> "%LOGS_DIR%\startup.log"

:: ============================================================
::  Step 2 — Check ports
:: ============================================================
netstat -ano | findstr ":%BACKEND_PORT% " | findstr "LISTENING" >nul 2>&1
if %ERRORLEVEL% equ 0 (
    echo  [!]  Port %BACKEND_PORT% is already in use.
    echo       Another process may be running. Kill it or change the port.
    echo.
    echo [%date% %time%] WARN: Port %BACKEND_PORT% in use >> "%LOGS_DIR%\startup.log"
    goto :fail
)
netstat -ano | findstr ":%FRONTEND_PORT% " | findstr "LISTENING" >nul 2>&1
if %ERRORLEVEL% equ 0 (
    echo  [!]  Port %FRONTEND_PORT% is already in use.
    echo       Another process may be running. Kill it or change the port.
    echo.
    echo [%date% %time%] WARN: Port %FRONTEND_PORT% in use >> "%LOGS_DIR%\startup.log"
    goto :fail
)

:: ============================================================
::  Step 3 — Start Backend
:: ============================================================
echo --------------------------------------------------------
echo  Starting Backend (FastAPI on port %BACKEND_PORT%)...
echo --------------------------------------------------------
echo.

start "SR Marble — Backend" powershell -NoProfile -Command "cmd /c 'set PYTHONPATH=%BACKEND_DIR% && \"%BACKEND_DIR%\.venv\Scripts\python.exe\" -m uvicorn app.main:app --host 0.0.0.0 --port %BACKEND_PORT% --timeout-keep-alive 30 2>&1' | Tee-Object -FilePath '%LOGS_DIR%\backend.log'"

:: Wait for backend to be ready (poll health endpoint)
echo  Waiting for backend to start...
set "BACKEND_READY=0"
for /L %%i in (1,1,30) do (
    if !BACKEND_READY! equ 0 (
        ping -n 3 127.0.0.1 >nul
        curl -s -f "%HEALTH_URL%" >nul 2>&1
        if !ERRORLEVEL! equ 0 (
            set "BACKEND_READY=1"
            echo  [OK]  Backend is ready at http://localhost:%BACKEND_PORT%
        ) else (
            echo  ... waiting for backend ...
        )
    )
)

if !BACKEND_READY! equ 0 (
    echo.
    echo  [X]  Backend failed to start within 60 seconds.
    echo       Displaying backend exception:
    echo --------------------------------------------------------
    type "%LOGS_DIR%\backend.log"
    echo --------------------------------------------------------
    echo.
    echo [%date% %time%] FAIL: Backend startup timeout >> "%LOGS_DIR%\startup.log"
    goto :fail
)

echo [%date% %time%] Backend started successfully >> "%LOGS_DIR%\startup.log"
echo.

:: ============================================================
::  Step 4 — Start Frontend
:: ============================================================
echo --------------------------------------------------------
echo  Starting Frontend (Next.js on port %FRONTEND_PORT%)...
echo --------------------------------------------------------
echo.

start "SR Marble — Frontend" powershell -NoProfile -Command "cmd /c 'cd /d \"%FRONTEND_DIR%\" && npm.cmd run dev 2>&1' | Tee-Object -FilePath '%LOGS_DIR%\frontend.log'"

:: Wait for frontend to be ready
echo  Waiting for frontend to start...
set "FRONTEND_READY=0"
for /L %%i in (1,1,30) do (
    if !FRONTEND_READY! equ 0 (
        ping -n 3 127.0.0.1 >nul
        curl -s -f "%FRONTEND_URL%" >nul 2>&1
        if !ERRORLEVEL! equ 0 (
            set "FRONTEND_READY=1"
            echo  [OK]  Frontend is ready at %FRONTEND_URL%
        ) else (
            echo  ... waiting for frontend ...
        )
    )
)

if !FRONTEND_READY! equ 0 (
    echo.
    echo  [X]  Frontend failed to start within 60 seconds.
    echo       Displaying frontend logs:
    echo --------------------------------------------------------
    type "%LOGS_DIR%\frontend.log"
    echo --------------------------------------------------------
    echo.
    echo [%date% %time%] FAIL: Frontend startup timeout >> "%LOGS_DIR%\startup.log"
    goto :fail
)

echo [%date% %time%] Frontend started successfully >> "%LOGS_DIR%\startup.log"
echo.

:: ============================================================
::  Step 5 — Open Browser
:: ============================================================
echo --------------------------------------------------------
echo  Launching Browser...
echo --------------------------------------------------------
echo.
start "" "%FRONTEND_URL%"
echo  [OK]  Browser opened to %FRONTEND_URL%
echo.

:: ============================================================
::  Success
:: ============================================================
echo ========================================================
echo.
echo    Application Started Successfully!
echo.
echo    Backend:   http://localhost:%BACKEND_PORT%
echo    Frontend:  %FRONTEND_URL%
echo    Health:    %HEALTH_URL%
echo.
echo    Logs:      %LOGS_DIR%\
echo.
echo    Press Ctrl+C or close this window to continue.
echo    Use stop.bat to shut down all services.
echo.
echo ========================================================
echo.
echo [%date% %time%] Startup completed successfully >> "%LOGS_DIR%\startup.log"
pause
goto :eof

:: ============================================================
::  Failure Handler
:: ============================================================
:fail
echo.
echo ========================================================
echo  Startup Failed. See messages above for details.
echo  Logs: %LOGS_DIR%\startup.log
echo ========================================================
echo.
echo [%date% %time%] Startup FAILED >> "%LOGS_DIR%\startup.log"
pause
exit /b 1
