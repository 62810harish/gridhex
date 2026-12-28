@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "GXENV=%LOCALAPPDATA%\GridHex Desk\venv-3"
if not exist "%GXENV%\Scripts\python.exe" (
  echo Creating the GridHex Desk Python environment...
  python -m venv "%GXENV%" || goto failed
)
"%GXENV%\Scripts\python.exe" -c "import PySide6.QtSvg,PySide6.QtWidgets" 2>nul
if errorlevel 1 (
  echo Installing the desktop interface in the GridHex environment...
  "%GXENV%\Scripts\python.exe" -m pip install --only-binary=:all: -r requirements-desktop.txt || goto failed
)
start "" "%GXENV%\Scripts\pythonw.exe" "%CD%\GridHex Desk.pyw"
popd
exit /b 0
:failed
echo Setup failed. Check that Python 3.11 to 3.14 is on PATH and try again.
popd
pause
exit /b 1
