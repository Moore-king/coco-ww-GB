@echo off
rem coco-ww stealth mode: the game runs elevated, so this must too.
net session >nul 2>&1
if errorlevel 1 (
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0stealth_run.ps1" %*
set RC=%ERRORLEVEL%
if not "%RC%"=="0" pause
timeout /t 6 >nul 2>&1
