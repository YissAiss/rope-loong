@echo off
chcp 65001 >nul
cd /d "%~dp0.."

set "PY="
if exist "env\python.exe" set "PY=env\python.exe"
if not defined PY (
    py -3 -c "import sys" >nul 2>nul && set "PY=py -3"
)
if not defined PY (
    python -c "import sys" >nul 2>nul && set "PY=python"
)
if not defined PY (
    echo.
    echo [ERROR] Python 3.10 not found.
    echo         Run setup.bat first, or install Python 3.10 and add it to PATH.
    echo.
    pause
    exit /b 1
)

%PY% "scripts\download_models.py" %*
echo.
pause
