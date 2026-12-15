@echo off
rem ==============================================================
rem  coco-ww-GB seed rotator launcher: one launch = one identity.
rem  Chain: this bat -> seed_rotator.py -> stealth mode bat.
rem  Elevation matches the stealth launcher (game needs admin).
rem  Comments are ASCII-only; all UI text lives in seed_rotator.py.
rem ==============================================================
chcp 65001 >nul
cd /d "%~dp0"
set "PY=%~dp0python\python.exe"
set "SCRIPT=%~dp0seed_rotator.py"
if not exist "%PY%" (
    echo [ERROR] bundled python not found:
    echo   %PY%
    pause
    exit /b 1
)
if not exist "%SCRIPT%" (
    echo [ERROR] seed_rotator.py not found next to this bat.
    pause
    exit /b 1
)
net session >nul 2>&1
if errorlevel 1 (
    set "COCO_SEEDSELF=%~f0"
    set "COCO_SEEDARGS=%*"
    powershell -NoProfile -WindowStyle Hidden -Command "$a=$env:COCO_SEEDARGS; if ($a) { Start-Process -FilePath $env:COCO_SEEDSELF -Verb RunAs -ArgumentList $a } else { Start-Process -FilePath $env:COCO_SEEDSELF -Verb RunAs }"
    exit /b
)
"%PY%" "%SCRIPT%" %*
exit /b %ERRORLEVEL%
