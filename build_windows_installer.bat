@echo off
title Build Windows Installer (.EXE) — AI Spectacle Advisor
color 0a

echo ===================================================================
echo       Building Windows Installer (EXE) for AI Spectacle Advisor
echo ===================================================================
echo.

set ROOT_DIR=%~dp0
cd /d "%ROOT_DIR%"

:: Build frontend first
echo [1/3] Building frontend production bundle...
cd /d "%ROOT_DIR%frontend"
call npm run build
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Frontend build failed.
    pause
    exit /b 1
)

cd /d "%ROOT_DIR%"

:: Ensure electron-builder is installed
echo [2/3] Checking build tools...
if not exist "%ROOT_DIR%node_modules\electron-builder" (
    echo Installing electron-builder...
    call npm install --save-dev electron electron-builder
)

:: Package executable
echo [3/3] Packaging Windows NSIS Installer and Portable EXE...
npx electron-builder --win --config electron-builder.yml

echo.
echo ===================================================================
echo  Build Complete! Installers generated in:
echo  %ROOT_DIR%dist\
echo ===================================================================
pause
