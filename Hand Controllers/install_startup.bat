@echo off
:: Bio-Lock Startup Installer
:: Run this to add Bio-Lock to Windows Startup

echo ==========================================
echo   Bio-Lock Startup Installer
echo ==========================================
echo.

set "STARTUP_FOLDER=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "SCRIPT_DIR=%~dp0"
set "SHORTCUT_NAME=Bio-Lock.lnk"

:: Delete old shortcut if exists
if exist "%STARTUP_FOLDER%\%SHORTCUT_NAME%" del "%STARTUP_FOLDER%\%SHORTCUT_NAME%"

:: Create VBS script to make shortcut - use run_biolock.vbs
echo Creating startup shortcut...

echo Set oWS = WScript.CreateObject("WScript.Shell") > "%TEMP%\CreateShortcut.vbs"
echo sLinkFile = "%STARTUP_FOLDER%\%SHORTCUT_NAME%" >> "%TEMP%\CreateShortcut.vbs"
echo Set oLink = oWS.CreateShortcut(sLinkFile) >> "%TEMP%\CreateShortcut.vbs"
echo oLink.TargetPath = "wscript.exe" >> "%TEMP%\CreateShortcut.vbs"
echo oLink.Arguments = """%SCRIPT_DIR%run_biolock.vbs""" >> "%TEMP%\CreateShortcut.vbs"
echo oLink.WorkingDirectory = "%SCRIPT_DIR%" >> "%TEMP%\CreateShortcut.vbs"
echo oLink.Description = "Bio-Lock Hand Gesture Controller" >> "%TEMP%\CreateShortcut.vbs"
echo oLink.WindowStyle = 7 >> "%TEMP%\CreateShortcut.vbs"
echo oLink.Save >> "%TEMP%\CreateShortcut.vbs"

cscript //nologo "%TEMP%\CreateShortcut.vbs"
del "%TEMP%\CreateShortcut.vbs"

echo.
echo ==========================================
echo   SUCCESS! Bio-Lock added to Startup
echo ==========================================
echo.
echo Bio-Lock will now start automatically when Windows boots.
echo.
echo To remove from startup, run: uninstall_startup.bat
echo.
pause
