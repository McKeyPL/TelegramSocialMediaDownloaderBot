@echo off
setlocal
set "BOT_DIR=%~dp0."
set "BOT_PYTHON=%BOT_DIR%\.venv\Scripts\python.exe"
call "%BOT_DIR%\scripts\ensure_venv.bat" || exit /b 1
"%BOT_PYTHON%" "%BOT_DIR%\scripts\install_local.py" %*
exit /b %ERRORLEVEL%
