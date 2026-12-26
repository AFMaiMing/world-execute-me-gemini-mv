@echo off
chcp 65001 >nul
setlocal
set "APP_DIR=%~dp0"
if "%APP_DIR:~-1%"=="\" set "APP_DIR=%APP_DIR:~0,-1%"
cd /d "%APP_DIR%"
if defined WT_SESSION goto :run_direct
where wt.exe >nul 2>nul
if %errorlevel%==0 (
    start "" wt.exe -F -d "%APP_DIR%" python "%APP_DIR%\main.py" --wt-fullscreen %*
    exit /b 0
)
:run_direct
title Mili - world.execute(me); // GEMINI-CRT TERMINAL MV
python "%APP_DIR%\main.py" %*
endlocal
