@echo off
title SR Marble — Restart
echo.
echo ========================================================
echo    SR Marble — Restarting Services
echo ========================================================
echo.

:: Stop everything
call "%~dp0stop.bat"

:: Small delay to release ports
ping -n 4 127.0.0.1 >nul

:: Start everything
call "%~dp0run.bat"
