@echo off
setlocal
cd /d "%~dp0"

set "LOCAL_PY=%LocalAppData%\Programs\Python\Python314\python.exe"

if exist "%LOCAL_PY%" (
    "%LOCAL_PY%" -c "import tkinter; root=tkinter.Tk(); root.destroy()" >nul 2>nul
    if not errorlevel 1 (
        "%LOCAL_PY%" "%~dp0personal_assistant.py"
        exit /b %errorlevel%
    )
)

where python >nul 2>nul
if not errorlevel 1 (
    python -c "import tkinter; root=tkinter.Tk(); root.destroy()" >nul 2>nul
    if not errorlevel 1 (
        python "%~dp0personal_assistant.py"
        exit /b %errorlevel%
    )
)

py -3 -c "import tkinter; root=tkinter.Tk(); root.destroy()" >nul 2>nul
if not errorlevel 1 (
    py -3 "%~dp0personal_assistant.py"
    exit /b %errorlevel%
)

echo No usable Python Tkinter environment was found.
echo Please install Python 3.10 or newer and include "tcl/tk and IDLE".
echo https://www.python.org/downloads/windows/
pause
exit /b 1
