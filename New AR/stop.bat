@echo off
title SR Marble — Stop Services
color 0C

echo.
echo ========================================================
echo    SR Marble — Stopping Services
echo ========================================================
echo.

:: Kill any uvicorn processes (backend)
echo  Stopping backend (uvicorn)...
taskkill /F /FI "WINDOWTITLE eq SR Marble*Backend*" >nul 2>&1
for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":8000 " ^| findstr "LISTENING"') do (
    taskkill /F /PID %%p >nul 2>&1
)
echo  [OK]  Backend stopped.

:: Kill any next dev processes (frontend)
echo  Stopping frontend (next dev)...
taskkill /F /FI "WINDOWTITLE eq SR Marble*Frontend*" >nul 2>&1
for /f "tokens=5" %%p in ('netstat -ano ^| findstr ":3000 " ^| findstr "LISTENING"') do (
    taskkill /F /PID %%p >nul 2>&1
)
echo  [OK]  Frontend stopped.

echo.
echo ========================================================
echo    All services stopped.
echo ========================================================
echo.
pause
