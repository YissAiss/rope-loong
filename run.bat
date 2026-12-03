@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

set "PYW=env\pythonw.exe"
set "PY=env\python.exe"

if not exist "%PY%" (
    echo.
    echo  [ERROR] Python environment not found: env\python.exe
    echo          Run setup.bat first to create it.
    echo.
    pause
    exit /b 1
)

if not exist "Rope.py" (
    echo.
    echo  [ERROR] Rope.py not found next to this script.
    echo          Keep run.bat in the same folder as Rope.py.
    echo.
    pause
    exit /b 1
)

if /i "%~1"=="debug" goto debug

if exist "%PYW%" (
    start "" "%PYW%" launcher.py
) else (
    start "" "%PY%" launcher.py
)
exit /b 0

:debug
echo Starting Rope-loong in debug mode, console stays open.
echo Output is also written to run.log
echo.
"%PY%" Rope.py
echo.
echo ---- Rope exited with code %errorlevel% ----
pause
exit /b %errorlevel%
