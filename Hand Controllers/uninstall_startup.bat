@echo off
:: Bio-Lock Startup Uninstaller
:: Run this to remove Bio-Lock from Windows Startup

echo ==========================================
echo   Bio-Lock Startup Uninstaller
echo ==========================================
echo.

set "STARTUP_FOLDER=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "SHORTCUT_NAME=Bio-Lock.lnk"

if exist "%STARTUP_FOLDER%\%SHORTCUT_NAME%" (
    del "%STARTUP_FOLDER%\%SHORTCUT_NAME%"
    echo Bio-Lock removed from startup successfully!
) else (
    echo Bio-Lock was not found in startup folder.
)

echo.
pause
