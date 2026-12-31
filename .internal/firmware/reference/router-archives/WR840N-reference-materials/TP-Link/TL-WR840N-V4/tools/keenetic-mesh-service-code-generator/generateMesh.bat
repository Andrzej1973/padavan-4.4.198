@echo off
setlocal
set "SCRIPT_DIR=%~dp0"
set "PYTHON=%SCRIPT_DIR%python-runtime\python.exe"

if "%~1"=="" (
  echo Drag and drop a firmware .bin file onto this batch file.
  pause
  exit /b 2
)

if not exist "%PYTHON%" (
  echo Portable Python runtime was not found: "%PYTHON%"
  pause
  exit /b 3
)

"%PYTHON%" "%SCRIPT_DIR%generator.py" "%~1"
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" echo Generator failed with exit code %RESULT%.
pause
exit /b %RESULT%
