@echo off
:: Bio-Lock Launcher
:: Double-click this to start Bio-Lock

cd /d "%~dp0"
call venv\Scripts\activate
start "" pythonw main.py
