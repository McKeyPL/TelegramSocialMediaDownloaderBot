@echo off
setlocal
set "VENV_PYTHON=%~dp0..\.venv\Scripts\python.exe"
if exist "%VENV_PYTHON%" (
    "%VENV_PYTHON%" -c "import sys; sys.exit(sys.version_info < (3, 12))" && goto sync
)
py -3.12 -V >nul 2>&1 && goto prepare
python "%~dp0sync_requirements.py" --prepare
exit /b %ERRORLEVEL%
:prepare
py -3.12 "%~dp0sync_requirements.py" --prepare
exit /b %ERRORLEVEL%
:sync
"%VENV_PYTHON%" "%~dp0sync_requirements.py"
exit /b %ERRORLEVEL%
