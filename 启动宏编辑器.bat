@echo off
cd /d "%~dp0"
title Switch Macro Editor

if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
    "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" main.py %*
    goto end
)

if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" (
    "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" main.py %*
    goto end
)

python main.py %*
if %ERRORLEVEL% NEQ 0 (
    py -3 main.py %*
)

:end
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Error: Failed to start Switch Macro Editor.
    pause
)
