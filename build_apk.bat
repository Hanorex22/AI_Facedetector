@echo off
title Build Android APK — AI Spectacle Advisor
color 0a

echo ===================================================================
echo             Build Android APK (AI Spectacle Advisor)
echo ===================================================================
echo.

set ROOT_DIR=%~dp0
cd /d "%ROOT_DIR%"

:: Check Java
where java >nul 2>nul
if %ERRORLEVEL% neq 0 (
    echo [WARNING] Java JDK is not found in PATH.
    echo Please install OpenJDK 17 or higher from https://adoptium.net/
    echo If Android Studio is installed, set JAVA_HOME to Android Studio's jbr directory.
)

:: Build Next.js frontend
echo [1/3] Building frontend production bundle...
cd /d "%ROOT_DIR%frontend"
call npm run build

cd /d "%ROOT_DIR%"

:: Sync Capacitor if CLI is present
if exist "%ROOT_DIR%node_modules\@capacitor\cli" (
    echo [2/3] Syncing Capacitor Android assets...
    call npx cap sync android
)

:: Assemble APK via Gradle
echo [3/3] Compiling Android APK via Gradle...
cd /d "%ROOT_DIR%android"

if exist "gradlew.bat" (
    call gradlew.bat assembleDebug
    if %ERRORLEVEL% equ 0 (
        echo.
        echo ===================================================================
        echo  SUCCESS: Android Debug APK generated!
        echo  Location: %ROOT_DIR%android\app\build\outputs\apk\debug\app-debug.apk
        echo.
        echo  To install on connected phone:
        echo  adb install -r app\build\outputs\apk\debug\app-debug.apk
        echo ===================================================================
    ) else (
        echo.
        echo [NOTICE] Gradle build encountered an issue or Android SDK is not in ANDROID_HOME.
        echo You can also open the "%ROOT_DIR%android" folder directly in Android Studio
        echo and click: Build -^> Build Bundle(s) / APK(s) -^> Build APK(s).
    )
) else (
    echo [INFO] You can open the "%ROOT_DIR%android" folder in Android Studio
    echo to build the APK and Android App Bundle (AAB).
)

cd /d "%ROOT_DIR%"
pause
