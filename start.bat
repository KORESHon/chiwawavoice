@echo off
chcp 65001 >nul
title ChiwawaVoice - Discord Voice Bot
cd /d "%~dp0"

echo ╔═══════════════════════════════════════╗
echo ║                                       ║
echo ║       CHIWAWAVOICE BOT LAUNCHER     ║
echo ║                                       ║
echo ╚═══════════════════════════════════════╝
echo.

REM Check virtual environment
if not exist "venv\" (
    echo [!] Virtual environment not found!
    echo [*] Creating venv...
    python -m venv venv
    
    if errorlevel 1 (
        echo [X] Error creating venv!
        pause
        exit /b 1
    )
    
    echo [*] Activating venv...
    call venv\Scripts\activate.bat
    
    echo [*] Installing dependencies...
    echo [?] Run full installation with GPU? (y/n)
    set /p INSTALL_GPU=
    
    if /i "%INSTALL_GPU%"=="y" (
        python setup.py
    ) else (
        echo [*] Installing base dependencies only...
        pip install -r requirements.txt
    )
) else (
    echo [*] Activating virtual environment...
    call venv\Scripts\activate.bat
)

echo.

REM Check .env file
if not exist ".env" (
    echo [!] .env file not found!
    
    if exist ".env.example" (
        echo [*] Copying .env.example -^> .env
        copy .env.example .env
        echo.
        echo [!] IMPORTANT: Edit .env and add DISCORD_TOKEN!
        echo [*] Open .env in notepad and paste your Discord bot token
        echo.
        echo [?] Press Enter when you have edited .env...
        pause
    ) else (
        echo [X] .env.example not found either!
        pause
        exit /b 1
    )
)

echo.
echo [*] Starting Chiwawa bot...
echo.
echo ╔═══════════════════════════════════════╗
echo ║   Press Ctrl+C to stop                ║
echo ╚═══════════════════════════════════════╝
echo.

python main.py

echo.
echo [*] Bot stopped.
pause
