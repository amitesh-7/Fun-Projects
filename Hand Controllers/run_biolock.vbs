' Bio-Lock Silent Launcher
' This runs Bio-Lock with the camera window visible but no console window

Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

' Get the directory where this script is located
scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)

' Path to Python and main.py
pythonPath = scriptDir & "\venv\Scripts\python.exe"
mainScript = scriptDir & "\main.py"

' Run Python with hidden console window (0 = hidden, but OpenCV window will show)
WshShell.Run """" & pythonPath & """ """ & mainScript & """", 0, False
