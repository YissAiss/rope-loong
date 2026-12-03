@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

echo ==========================================================
echo   Rope-loong / Rope-龙   environment setup
echo ==========================================================
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python not found in PATH.
    echo         Install Python 3.10 x64 from https://www.python.org/downloads/
    echo         Remember to check "Add python.exe to PATH" during install.
    echo.
    pause
    exit /b 1
)

python -c "import sys; sys.exit(0 if sys.version_info[:2]==(3,10) else 1)" >nul 2>nul
if errorlevel 1 (
    echo [WARN] Python 3.10 is the tested version. Detected:
    python -V
    echo.
    choice /c YN /m "Continue anyway"
    if errorlevel 2 exit /b 1
)

if not exist "env\python.exe" (
    echo [1/3] Creating virtual environment in env\ ...
    python -m venv env
    if errorlevel 1 goto fail
) else (
    echo [1/3] Virtual environment already exists, skipping.
)

echo [2/3] Installing dependencies (several GB, this takes a while) ...
env\python.exe -m pip install --upgrade pip
env\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto fail

echo.
echo [3/3] Checking environment ...
echo.
env\python.exe scripts\check_env.py

echo.
echo ----------------------------------------------------------
echo  Next steps
echo ----------------------------------------------------------
echo  1. Put model weights into models\  (see MODELS.md)
echo  2. Run: rope-loong.exe   or   run.bat   or   env\pythonw.exe Rope.py
echo.
pause
exit /b 0

:fail
echo.
echo [ERROR] Setup failed. Check the messages above.
echo         If pip failed on torch, make sure you have CUDA 12 drivers
echo         and a working internet connection to download.pytorch.org
echo.
pause
exit /b 1
