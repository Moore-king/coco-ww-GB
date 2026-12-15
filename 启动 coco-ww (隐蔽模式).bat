@echo off
rem coco-ww stealth mode: the game runs elevated, so this must too.
rem Every launch rotates identity first (close old host, sweep old shadows,
rem new seed), then stealth_run.ps1 rebuilds the shadow and starts the app.
net session >nul 2>&1
if errorlevel 1 (
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)
cd /d "%~dp0"

rem -Restore removes the framework: do not rotate the identity in that case.
set "DO_ROTATE=1"
for %%A in (%*) do (
    if /I "%%~A"=="-Restore" set "DO_ROTATE=0"
)
if "%DO_ROTATE%"=="1" (
    echo.
    echo [identity] rotating seed before launch...
    "%~dp0python\python.exe" -c "import sys; sys.path.insert(0, r'%CD%'); import seed_rotator; seed_rotator.rotate()"
)

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0stealth_run.ps1" %*
set RC=%ERRORLEVEL%
if not "%RC%"=="0" pause
timeout /t 6 >nul 2>&1
