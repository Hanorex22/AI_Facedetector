@echo off
title AI Spectacle Advisor — Desktop Application
color 0b

echo ===================================================================
echo             AI Spectacle Advisor — Desktop App
echo ===================================================================
echo.

set ROOT_DIR=%~dp0
cd /d "%ROOT_DIR%"

:: Check Node.js
where node >nul 2>nul
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Node.js is not installed or not in PATH.
    echo Please install Node.js from https://nodejs.org/
    pause
    exit /b 1
)

:: Check Python
where python >nul 2>nul
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Python is not installed or not in PATH.
    echo Please install Python 3.10+ from https://python.org/
    pause
    exit /b 1
)

:: Install root dependencies if electron is missing
if not exist "%ROOT_DIR%node_modules\electron" (
    echo [INFO] Installing desktop dependencies...
    call npm install --save-dev electron concurrently wait-on
)

echo [INFO] Launching AI Spectacle Advisor Desktop...
npx electron electron/main.js

echo.
echo Application closed.
pause
