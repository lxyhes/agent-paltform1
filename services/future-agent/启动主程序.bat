@echo off
chcp 65001 >nul
title FutureAgent - Main Launcher

echo ========================================
echo   FutureAgent Main Launcher
echo ========================================
echo.

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Error: Python not detected, please install Python 3.9+
    pause
    exit /b 1
)

if exist "venv\Scripts\activate.bat" (
    echo Activating virtual environment...
    call venv\Scripts\activate.bat
    echo Virtual environment activated
)

echo Starting main program...
echo.
python jamin_main.py

if %errorlevel% neq 0 (
    echo.
    echo Program startup failed!
    echo.
    pause
)