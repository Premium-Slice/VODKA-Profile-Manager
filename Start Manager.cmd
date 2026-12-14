@echo off
setlocal
cd /d "%~dp0"
where pyw.exe >nul 2>nul
if not errorlevel 1 (
  start "" pyw.exe -3 "%~dp0app.pyw"
  exit /b 0
)
where pythonw.exe >nul 2>nul
if not errorlevel 1 (
  start "" pythonw.exe "%~dp0app.pyw"
  exit /b 0
)
echo Python 3.10 or newer with Tcl/Tk is required.
echo Install the Windows version from https://www.python.org/downloads/windows/
echo Then run this file again.
pause
