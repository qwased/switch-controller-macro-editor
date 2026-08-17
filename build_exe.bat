@echo off
cd /d "%~dp0"
echo ===================================================
echo   Building Switch Macro Editor Standalone EXE...
echo ===================================================
echo.

python -m PyInstaller --noconsole --onefile --clean --name "SwitchMacroEditor" --add-data "samples;samples" main.py

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ===================================================
    echo   Build Success!
    echo   Output: dist\SwitchMacroEditor.exe
    echo ===================================================
) else (
    echo.
    echo Error: Build failed. Please make sure pyinstaller is installed.
)
pause
