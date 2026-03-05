"""
Bio-Lock Launcher (Silent)
==========================
This file runs Bio-Lock without showing a command prompt window.
Use this for startup/background operation.
"""

import subprocess
import sys
import os

# Get the directory where this script is located
script_dir = os.path.dirname(os.path.abspath(__file__))
venv_python = os.path.join(script_dir, "venv", "Scripts", "pythonw.exe")
main_script = os.path.join(script_dir, "main.py")

# Run main.py with the virtual environment's Python
subprocess.Popen([venv_python, main_script], cwd=script_dir)
