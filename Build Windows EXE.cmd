@echo off
setlocal
cd /d "%~dp0"
if not exist ".build-venv\Scripts\python.exe" (
  py -3 -m venv .build-venv
  if errorlevel 1 goto :failed
)
".build-venv\Scripts\python.exe" -m pip install -r requirements-build.txt
if errorlevel 1 goto :failed
".build-venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onefile --windowed --collect-submodules truststore --copy-metadata truststore --name "VODKA Profile Manager" --icon "icons\app.ico" --version-file version_info.txt --add-data "icons;icons" --add-data "starter_saves;starter_saves" app.pyw
if errorlevel 1 goto :failed
if not exist "dist\VODKA Profile Manager.exe" goto :failed
echo.
echo Build complete: dist\VODKA Profile Manager.exe
echo Test the executable before public distribution.
pause
exit /b 0
:failed
echo Build failed. Install 64-bit Windows Python 3.10 or newer with Tk, and check the error above.
pause
exit /b 1

